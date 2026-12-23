// Shapes returned by the Tinsel API (apps/api/tinsel_api/schemas.py).

export type Band = "not_started" | "needs_work" | "developing" | "mastered";
export type LearningPath = "lessons_first" | "evaluation_first";
export type ClassLevel = "jss1" | "jss2" | "jss3" | "ss1" | "ss2" | "ss3";

export interface Account {
  account_id: string;
  display_name: string;
  email: string;
  is_platform_admin: boolean;
}

export interface Membership {
  membership_id: string;
  account_id: string;
  institution_id: string;
  role: "student" | "teacher" | "school_admin";
  /** "suspended": the school has paused it; the learner keeps Independent. */
  status: "pending" | "active" | "rejected" | "suspended";
  /** Confirmed class ("" if none). */
  class_level: ClassLevel | "";
  /** A class the student asked for, waiting for a teacher ("" if none). */
  requested_class_level: ClassLevel | "";
}

export interface Me {
  account: Account;
  memberships: Membership[];
}

export interface Institution {
  institution_id: string;
  name: string;
  kind: "school" | "independent";
  status: "pending" | "active" | "suspended";
}

/** A broad subject such as Mathematics, spanning every class. */
export interface AcademicField {
  field_id: string;
  name: string;
  description: string;
}

export interface Subject {
  subject_id: string;
  name: string;
  field_id: string;
  description: string;
  class_level: ClassLevel | "";
}

export interface Topic {
  topic_id: string;
  name: string;
  subject_id: string;
  parent_topic_id: string | null;
  description: string;
}

export interface ConceptMastery {
  concept_id: string;
  name: string;
  subject_id: string;
  topic_id: string;
  description: string;
  prerequisites: string[];
  band: Band;
  attempts: number;
  class_level: ClassLevel | "";
  /** An earlier-class concept, not yet tried, assumed known from the learner's class. */
  presumed: boolean;
}

/** A school's view of one student. */
export interface Student {
  membership_id: string;
  display_name: string;
  status: "pending" | "active" | "suspended";
  class_level: ClassLevel | "";
  requested_class_level: ClassLevel | "";
  /** While suspended: when (Unix seconds), by whom, in which role. */
  suspended_at: number;
  suspended_by_name: string;
  suspended_by_role: "" | "teacher" | "school_admin";
}

export interface Recommendation {
  learner_id: string;
  recommended_concept: string;
  reason: string;
  concept_name: string | null;
}

/** The band of every concept started by `at` (Unix seconds), by concept ID. */
export interface MasteryPoint {
  at: number;
  bands: Record<string, Exclude<Band, "not_started">>;
}

/** Weekly points, oldest first; the last is now. */
export interface MasteryHistory {
  learner_id: string;
  points: MasteryPoint[];
}

export interface PerformanceTrend {
  learner_id: string;
  trend: "improving" | "declining" | "stable" | "insufficient_data";
  previous_accuracy: number | null;
  recent_accuracy: number | null;
  change: number | null;
  previous_attempts: number;
  recent_attempts: number;
}

export interface LearningContent {
  content_id: string;
  concept_id: string;
  kind: "lesson" | "worked_example";
  title: string;
  /** The Simplified explanation. */
  body: string;
  position: number;
  /** The shorter Regular explanation; "" when Regular shows `body`. */
  regular_body?: string;
}

export interface PublicQuestion {
  question_id: string;
  concept_id: string;
  prompt: string;
  difficulty: number;
  question_type: "multiple_choice" | "short_answer" | "true_false";
  options: string[];
}

export interface PrerequisiteWarning {
  prerequisite_id: string;
  name: string;
}

export interface NextActivity {
  learner_id: string;
  path: LearningPath;
  concept_id: string;
  concept_name: string;
  source: "learner_choice" | "recommendation" | "prerequisite_review";
  activity_type:
    | "lesson"
    | "worked_example"
    | "question"
    | "review_worked_example"
    | "none";
  content: LearningContent | null;
  question: PublicQuestion | null;
  prerequisite_warning: PrerequisiteWarning[];
  /** Evaluation-first only: the learner's first answers on the concept. */
  evaluation?: EvaluationProgress | null;
}

export interface EvaluationProgress {
  total: number;
  answered: number;
  correct: number;
  /** The evaluation's answers so far, in order. Never the answer key. */
  items?: EvaluationItem[];
}

export interface EvaluationItem {
  question_id: string;
  prompt: string;
  difficulty: number;
  is_correct: boolean;
}

export interface AnswerResult {
  response_id: string;
  question_id: string;
  submitted_answer: string;
  is_correct: boolean;
  /** Only after a wrong answer. */
  correct_answer?: string | null;
  /** How to work it out, step by step ("" until written). */
  working?: string;
  working_regular?: string;
}

// Teacher, school admin and Tinsel admin portals (apps/api schemas).

export type BandCounts = Record<Band, number>;

export interface TeachingScope {
  role: "teacher" | "school_admin";
  classes: ClassLevel[];
}

export interface ClassSummary {
  class_level: ClassLevel;
  students: number;
  awaiting_confirmation: number;
  needs_attention: number;
  active_this_week: number;
  band_totals: BandCounts;
}

export interface ClassConcept {
  concept_id: string;
  name: string;
  topic_id: string;
  topic_name: string;
  class_level: ClassLevel | "";
  prerequisites: string[];
}

export interface ClassStudent {
  membership_id: string;
  display_name: string;
  class_level: ClassLevel;
  awaiting_confirmation: boolean;
  needs_attention: boolean;
  /** Names of concepts they are stuck on (any class). */
  struggling_with: string[];
  band_counts: BandCounts;
  bands: Record<string, Band>;
  last_answer_at: number | null;
  answers: number;
}

export interface ConceptGap {
  concept_id: string;
  name: string;
  students: string[];
}

export interface ClassReport {
  class_level: ClassLevel;
  concepts: ClassConcept[];
  students: ClassStudent[];
  band_totals: BandCounts;
  weak_concepts: ConceptGap[];
  missing_prerequisites: ConceptGap[];
  active_this_week: number;
}

export interface StudentConcept {
  concept_id: string;
  name: string;
  topic_name: string;
  class_level: ClassLevel | "";
  band: Band;
}

export interface StudentDetail {
  membership_id: string;
  display_name: string;
  class_level: ClassLevel;
  awaiting_confirmation: boolean;
  band_counts: BandCounts;
  concepts: StudentConcept[];
  earlier_concepts: StudentConcept[];
  struggling_with: string[];
  next_step: { concept_id: string; concept_name: string; reason: string } | null;
  recent_answers: {
    concept_id: string;
    concept_name: string;
    correct: boolean;
    timestamp: number;
  }[];
  last_answer_at: number | null;
}

export interface SchoolOverview {
  institution_id: string;
  name: string;
  students: number;
  teachers: number;
  school_admins: number;
  pending_requests: number;
  class_changes: number;
  students_by_class: Record<ClassLevel, number>;
  unassigned_students: number;
  suspended_students: number;
}

export interface StaffMember {
  membership_id: string;
  display_name: string;
  email: string;
  role: "teacher" | "school_admin";
  classes: ClassLevel[];
}

export interface InviteCode {
  code: string;
  institution_id: string;
  role: "student" | "teacher";
  expires_at: number;
  max_uses: number | null;
  uses: number;
}

/** One unexpected API error (Tinsel admins). Never a message or learner data. */
/** Why a learner flags a question. The wording is in lib/questionReports.ts. */
export type QuestionReportReason = "answer" | "unclear" | "display" | "other";

export interface QuestionReportReceipt {
  report_id: string;
  status: QuestionReportStatus;
  /** The learner had already reported this question (not added again). */
  already_reported: boolean;
}

export type QuestionReportStatus = "open" | "fixed" | "dismissed";

/** A learner's report as staff see it: the class, never the learner. */
export interface QuestionReport {
  report_id: string;
  question_id: string;
  from_template: boolean;
  concept_id: string;
  concept_name: string;
  prompt: string;
  options: string[];
  correct_answer: string;
  submitted_answer: string;
  class_level: ClassLevel | "";
  reason: QuestionReportReason;
  note: string;
  status: QuestionReportStatus;
  created_at: number;
  closed_at: number;
}

export interface ApiErrorSummary {
  error_id: string;
  occurred_at: number;
  method: string;
  route: string;
  error_type: string;
  location: string;
}

export interface InstitutionSummary {
  institution_id: string;
  name: string;
  kind: "school" | "independent";
  status: "pending" | "active" | "suspended";
  students: number;
  teachers: number;
  school_admins: number;
  pending_requests: number;
}

// Curriculum upload (school admins). See docs/curriculum-upload.md.

export type IssueLevel = "must_fix" | "check" | "note";

export interface SchemeTopic {
  title: string;
  details: string[];
  weeks: number[];
  line: number;
  /** Tinsel already has content for this topic ("" if not). */
  reuse_topic_id: string;
  reuse_topic_name: string;
  // After confirming: what happens to the topic's lessons and questions.
  content_status: ContentStatus | "";
}

export interface SchemeSection {
  index: number;
  label: string;
  class_level: ClassLevel | "";
  class_label: string;
  class_source: "label" | "guessed" | "missing" | "chosen";
  class_note: string;
  subject: string;
  subject_known: boolean;
  term: number;
  line: number;
  topics: SchemeTopic[];
  breaks: { text: string; weeks: number[] }[];
}

export interface SchemeIssue {
  level: IssueLevel;
  code: string;
  message: string;
  section: number | null;
  line: number | null;
}

export interface SchemeUploadSummary {
  upload_id: string;
  filename: string;
  file_kind: "docx" | "pdf" | "text";
  status: "draft" | "confirmed";
  uploaded_at: number;
  classes: ClassLevel[];
  sections: number;
  topics: number;
  must_fix: number;
}

export interface SchemeUpload extends SchemeUploadSummary {
  training_allowed: boolean;
  can_confirm: boolean;
  confirmed_at: number;
  section_list: SchemeSection[];
  issues: SchemeIssue[];
  skipped: { line: number; text: string }[];
}

export interface SchemeUploadRequest {
  filename?: string;
  content_base64?: string;
  text?: string;
  training_allowed: boolean;
}

export interface SectionEdit {
  section: number;
  class_level?: ClassLevel;
  subject?: string;
  term?: number;
  drop?: boolean;
  drop_topics?: number[];
  rename_topics?: Record<number, string>;
}

export type ContentStatus =
  | "reused"
  | "queued"
  | "running"
  | "done"
  | "failed"
  | "unsupported"
  | "superseded";

export interface SchoolContentCounts {
  institution_id: string;
  name: string;
  counts: Record<ContentStatus, number>;
}

export interface ContentJobsOverview {
  schools: SchoolContentCounts[];
  run_now_available: boolean;
}

// Teachers' lesson notes. See docs/lesson-notes.md.

export type LessonNoteStatus = "draft" | "waiting" | "in_use" | "withdrawn";

export interface CurriculumTopic {
  job_id: string;
  class_level: ClassLevel | "";
  class_label: string;
  subject: string;
  term: number;
  title: string;
  content_status: ContentStatus;
  /** How well a note matches the topic (suggestions only). */
  score: number | null;
}

export interface LessonNoteSummary {
  note_id: string;
  title: string;
  filename: string;
  status: LessonNoteStatus;
  class_level: ClassLevel | "";
  subject: string;
  week: number;
  uploaded_at: number;
  updated_at: number;
  topic: CurriculumTopic | null;
}

export interface LessonNote extends LessonNoteSummary {
  paragraphs: string[];
  training_allowed: boolean;
  suggestions: CurriculumTopic[];
  /** The topic's concepts, and how many lesson cards of the note each shows. */
  concepts: { concept_id: string; name: string; note_lessons: number }[];
}

export interface LessonNoteRequest {
  filename?: string;
  content_base64?: string;
  text?: string;
  training_allowed: boolean;
}

/** What the audit log records (tinsel_edu.audit_log). */
export type ActivityAction =
  | "viewed_student"
  | "viewed_class"
  | "viewed_student_list"
  | "approved_join"
  | "declined_join"
  | "confirmed_class"
  | "declined_class"
  | "set_class"
  | "suspended_student"
  | "reinstated_student"
  | "deleted_student";

export type ActivityKind = "all" | "changes" | "views";

export interface ActivityEntry {
  entry_id: number;
  occurred_at: number;
  actor_name: string;
  actor_role: "teacher" | "school_admin" | "platform_admin" | "command_line";
  action: ActivityAction;
  student_membership_id: string;
  /** "" once the student's data has been deleted. */
  student_name: string;
  class_level: ClassLevel | "";
}

export interface DeletedStudent {
  membership_id: string;
  copies_cleaned: boolean;
}
