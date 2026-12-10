import type {
  AcademicField,
  Account,
  AnswerResult,
  ClassLevel,
  ConceptMastery,
  Institution,
  LearningPath,
  Me,
  Membership,
  NextActivity,
  Recommendation,
  Student,
  Subject,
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

export function createApi(
  authHeaders: AuthHeaders,
  institutionId: () => string | null,
  baseUrl: string = import.meta.env.VITE_API_URL ?? "",
) {
  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      ...(await authHeaders()),
      ...(init.body ? { "Content-Type": "application/json" } : {}),
    };
    const institution = institutionId();

    if (institution) {
      headers["X-Tinsel-Institution"] = institution;
    }

    const response = await fetch(`${baseUrl}${path}`, { ...init, headers });

    if (!response.ok) {
      let detail = response.statusText;

      try {
        const body = await response.json();
        detail = typeof body.detail === "string" ? body.detail : detail;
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

    subjects: () => request<Subject[]>("/api/v1/subjects"),
    topics: (subjectId: string) =>
      request<Topic[]>(`/api/v1/subjects/${enc(subjectId)}/topics`),

    masteryMap: (learnerId: string) =>
      request<ConceptMastery[]>(`/api/v1/learners/${enc(learnerId)}/mastery-map`),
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
    completeContent: (learnerId: string, contentId: string) =>
      post<unknown>(
        `/api/v1/learners/${enc(learnerId)}/content/${enc(contentId)}/complete`,
      ),
    submitAnswer: (learnerId: string, questionId: string, answer: string) =>
      post<AnswerResult>(`/api/v1/learners/${enc(learnerId)}/answers`, {
        question_id: questionId,
        submitted_answer: answer,
      }),
  };
}

export type Api = ReturnType<typeof createApi>;
