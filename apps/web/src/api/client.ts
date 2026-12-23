import type {
  ActivityEntry,
  ActivityKind,
  ApiErrorSummary,
  ContentJobsOverview,
  DeletedStudent,
  AcademicField,
  Account,
  AnswerResult,
  ClassLevel,
  ClassReport,
  ClassSummary,
  ConceptMastery,
  Institution,
  InstitutionSummary,
  InviteCode,
  LearningContent,
  LearningPath,
  Me,
  Membership,
  NextActivity,
  MasteryHistory,
  PerformanceTrend,
  QuestionReport,
  QuestionReportReason,
  QuestionReportReceipt,
  Recommendation,
  CurriculumTopic,
  LessonNote,
  LessonNoteRequest,
  LessonNoteSummary,
  SchemeUpload,
  SchemeUploadRequest,
  SchemeUploadSummary,
  SchoolOverview,
  SectionEdit,
  StaffMember,
  Student,
  StudentDetail,
  Subject,
  TeachingScope,
  Topic,
} from "./types";

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

/** Returns the headers that prove who is calling (Clerk token or dev name). */
export type AuthHeaders = () => Promise<Record<string, string>>;

const enc = encodeURIComponent;

/** Audit log entries per page. A shorter page is the last one. */
export const ACTIVITY_PAGE = 50;

export function createApi(
  authHeaders: AuthHeaders,
  institutionId: () => string | null,
  baseUrl: string = import.meta.env.VITE_API_URL ?? "",
) {
  const normalizedBaseUrl = baseUrl.replace(/\/+$/, "");

  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      ...(await authHeaders()),
      ...(init.body ? { "Content-Type": "application/json" } : {}),
    };
    const institution = institutionId();

    if (institution) {
      headers["X-Tinsel-Institution"] = institution;
    }

    const response = await fetch(`${normalizedBaseUrl}${path}`, { ...init, headers });

    if (!response.ok) {
      let detail = response.statusText || `Request failed (${response.status})`;

      try {
        const body = await response.json();
        if (typeof body.detail === "string" && body.detail.trim()) {
          detail = body.detail;
        } else if (Array.isArray(body.detail)) {
          const messages = body.detail
            .map((item: { msg?: unknown }) =>
              typeof item?.msg === "string" ? item.msg : "",
            )
            .filter(Boolean);
          if (messages.length > 0) {
            detail = messages.join("; ");
          }
        }
      } catch {
        // Keep the status text.
      }

      throw new ApiError(response.status, detail);
    }

    return (await response.json()) as T;
  }

  const post = <T>(path: string, body?: unknown) =>
    request<T>(path, {
      method: "POST",
      body: body === undefined ? undefined : JSON.stringify(body),
    });

  return {
    me: () => request<Me>("/api/v1/me"),
    updateProfile: (displayName: string) =>
      post<Account>("/api/v1/me/profile", { display_name: displayName }),
    schools: () => request<Institution[]>("/api/v1/schools"),
    requestToJoin: (schoolId: string, classLevel: ClassLevel | "" = "") =>
      post<Membership>(
        `/api/v1/schools/${enc(schoolId)}/join-requests`,
        classLevel ? { class_level: classLevel } : undefined,
      ),
    chooseClass: (membershipId: string, classLevel: ClassLevel) =>
      post<Membership>(`/api/v1/me/memberships/${enc(membershipId)}/class`, {
        class_level: classLevel,
      }),
    redeemInviteCode: (code: string) =>
      post<Membership>("/api/v1/me/invite-codes/redeem", { code }),

    // Teachers and school admins.
    students: (schoolId: string) =>
      request<Student[]>(`/api/v1/schools/${enc(schoolId)}/students`),
    decideJoinRequest: (schoolId: string, membershipId: string, approve: boolean) =>
      post<Membership>(
        `/api/v1/schools/${enc(schoolId)}/join-requests/${enc(membershipId)}`,
        { approve },
      ),
    decideClassRequest: (schoolId: string, membershipId: string, approve: boolean) =>
      post<Membership>(
        `/api/v1/schools/${enc(schoolId)}/students/${enc(membershipId)}/class-request`,
        { approve },
      ),
    assignClass: (schoolId: string, membershipId: string, classLevel: ClassLevel) =>
      post<Membership>(
        `/api/v1/schools/${enc(schoolId)}/students/${enc(membershipId)}/class`,
        { class_level: classLevel },
      ),

    // Suspend or reinstate a student of the current school. School admins:
    // anyone; teachers: students in the classes they teach.
    suspendStudent: (membershipId: string) =>
      post<Membership>(`/api/v1/school/students/${enc(membershipId)}/suspend`),
    reinstateStudent: (membershipId: string) =>
      post<Membership>(`/api/v1/school/students/${enc(membershipId)}/reinstate`),
    /** Delete a student's data from the current school for good (admins). */
    deleteStudentData: (membershipId: string) =>
      post<DeletedStudent>(`/api/v1/school/students/${enc(membershipId)}/delete-data`),

    // Teacher portal (the current school, from the caller's membership).
    teachingScope: () => request<TeachingScope>("/api/v1/teaching/scope"),
    teachingClasses: () => request<ClassSummary[]>("/api/v1/teaching/classes"),
    classReport: (classLevel: ClassLevel) =>
      request<ClassReport>(`/api/v1/teaching/classes/${enc(classLevel)}`),
    studentDetail: (membershipId: string) =>
      request<StudentDetail>(`/api/v1/teaching/students/${enc(membershipId)}`),

    // School admin portal.
    schoolOverview: () => request<SchoolOverview>("/api/v1/school/overview"),
    staff: () => request<StaffMember[]>("/api/v1/school/staff"),
    setTeacherClasses: (membershipId: string, classLevels: ClassLevel[]) =>
      post<StaffMember>(`/api/v1/school/staff/${enc(membershipId)}/classes`, {
        class_levels: classLevels,
      }),
    inviteCodes: () => request<InviteCode[]>("/api/v1/school/invite-codes"),
    createInviteCode: (role: InviteCode["role"], validDays: number) =>
      post<InviteCode>("/api/v1/invite-codes", { role, valid_days: validDays }),
    revokeInviteCode: (code: string) =>
      post<InviteCode>(`/api/v1/school/invite-codes/${enc(code)}/revoke`),

    // Who viewed or changed students' records, newest first (school admins).
    activity: (kind: ActivityKind, student = "", before?: number) =>
      request<ActivityEntry[]>(
        `/api/v1/school/activity?kind=${kind}&limit=${ACTIVITY_PAGE}` +
          (student ? `&student=${enc(student)}` : "") +
          (before === undefined ? "" : `&before=${before}`),
      ),

    // Reported questions in the current school (teachers: their classes).
    questionReports: (status: "open" | "closed" = "open") =>
      request<QuestionReport[]>(`/api/v1/school/question-reports?status=${status}`),
    closeQuestionReport: (reportId: string, outcome: "fixed" | "dismissed") =>
      post<QuestionReport>(`/api/v1/school/question-reports/${enc(reportId)}/close`, {
        outcome,
      }),

    // Curriculum upload (school admins): upload a scheme of work, correct
    // how it was split into classes, then confirm it.
    schemeUploads: () =>
      request<SchemeUploadSummary[]>("/api/v1/school/curriculum/uploads"),
    schemeUpload: (uploadId: string) =>
      request<SchemeUpload>(`/api/v1/school/curriculum/uploads/${enc(uploadId)}`),
    uploadScheme: (upload: SchemeUploadRequest) =>
      post<SchemeUpload>("/api/v1/school/curriculum/uploads", upload),
    editSchemeUpload: (uploadId: string, edits: SectionEdit[]) =>
      post<SchemeUpload>(`/api/v1/school/curriculum/uploads/${enc(uploadId)}/edits`, {
        edits,
      }),
    confirmSchemeUpload: (uploadId: string) =>
      post<SchemeUpload>(`/api/v1/school/curriculum/uploads/${enc(uploadId)}/confirm`),

    // Teachers' lesson notes: upload a note, then use it for a topic.
    lessonNotes: () => request<LessonNoteSummary[]>("/api/v1/school/lesson-notes"),
    lessonNote: (noteId: string) =>
      request<LessonNote>(`/api/v1/school/lesson-notes/${enc(noteId)}`),
    lessonNoteTopics: () =>
      request<CurriculumTopic[]>("/api/v1/school/lesson-notes/topics"),
    uploadLessonNote: (note: LessonNoteRequest) =>
      post<LessonNote>("/api/v1/school/lesson-notes", note),
    useLessonNote: (noteId: string, jobId: string) =>
      post<LessonNote>(`/api/v1/school/lesson-notes/${enc(noteId)}/use`, {
        job_id: jobId,
      }),
    withdrawLessonNote: (noteId: string) =>
      post<LessonNote>(`/api/v1/school/lesson-notes/${enc(noteId)}/withdraw`),

    // Tinsel admin portal.
    contentJobs: () => request<ContentJobsOverview>("/api/v1/platform/content-jobs"),
    runContentWorker: () =>
      post<{ started: boolean; message: string }>("/api/v1/platform/content-jobs/run"),
    requeueFailedContent: () =>
      post<{ requeued: number }>("/api/v1/platform/content-jobs/requeue-failed"),
    institutions: () => request<InstitutionSummary[]>("/api/v1/platform/institutions"),
    independentQuestionReports: (status: "open" | "closed" = "open") =>
      request<QuestionReport[]>(`/api/v1/platform/question-reports?status=${status}`),
    closeIndependentQuestionReport: (reportId: string, outcome: "fixed" | "dismissed") =>
      post<QuestionReport>(`/api/v1/platform/question-reports/${enc(reportId)}/close`, {
        outcome,
      }),
    apiErrors: () => request<ApiErrorSummary[]>("/api/v1/platform/errors"),
    setInstitutionStatus: (institutionId: string, status: "active" | "suspended") =>
      post<Institution>(`/api/v1/platform/institutions/${enc(institutionId)}/status`, {
        status,
      }),

    subjects: () => request<Subject[]>("/api/v1/subjects"),
    topics: (subjectId: string) =>
      request<Topic[]>(`/api/v1/subjects/${enc(subjectId)}/topics`),

    masteryMap: (learnerId: string) =>
      request<ConceptMastery[]>(`/api/v1/learners/${enc(learnerId)}/mastery-map`),
    masteryHistory: (learnerId: string) =>
      request<MasteryHistory>(
        `/api/v1/learners/${enc(learnerId)}/mastery-history`,
      ),
    performanceTrend: (learnerId: string) =>
      request<PerformanceTrend>(
        `/api/v1/learners/${enc(learnerId)}/performance-trend`,
      ),
    fields: () => request<AcademicField[]>("/api/v1/fields"),
    recommendation: (learnerId: string, subjectId = "") =>
      request<Recommendation>(
        `/api/v1/learners/${enc(learnerId)}/recommendations` +
          (subjectId ? `?field_id=${enc(subjectId)}` : ""),
      ),
    nextActivity: (learnerId: string, conceptId: string, path: LearningPath) =>
      request<NextActivity>(
        `/api/v1/learners/${enc(learnerId)}/next-activity?path=${path}&concept_id=${enc(conceptId)}`,
      ),
    /** A concept's lessons, then its worked examples, in teaching order. */
    conceptContent: (conceptId: string) =>
      request<LearningContent[]>(`/api/v1/concepts/${enc(conceptId)}/content`),
    completeContent: (learnerId: string, contentId: string) =>
      post<unknown>(
        `/api/v1/learners/${enc(learnerId)}/content/${enc(contentId)}/complete`,
      ),
    // `context` says whether the answer belongs to the concept's evaluation;
    // only evaluation answers count towards it. A query parameter, so an API
    // that predates it ignores it rather than rejecting the body.
    submitAnswer: (
      learnerId: string,
      questionId: string,
      answer: string,
      context: "evaluation" | "practice",
    ) =>
      post<AnswerResult>(`/api/v1/learners/${enc(learnerId)}/answers?context=${context}`, {
        question_id: questionId,
        submitted_answer: answer,
      }),
    /** Flag a question as wrong or unclear (before or after answering it). */
    reportQuestion: (
      learnerId: string,
      questionId: string,
      reason: QuestionReportReason,
      note: string,
    ) =>
      post<QuestionReportReceipt>(`/api/v1/learners/${enc(learnerId)}/question-reports`, {
        question_id: questionId,
        reason,
        note,
      }),
  };
}

export type Api = ReturnType<typeof createApi>;
