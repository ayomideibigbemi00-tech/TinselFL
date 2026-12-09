// Shapes returned by the Tinsel API (apps/api/tinsel_api/schemas.py).

export type Band = "not_started" | "needs_work" | "developing" | "mastered";
export type LearningPath = "lessons_first" | "evaluation_first";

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
  status: "pending" | "active" | "rejected";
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

export interface Subject {
  subject_id: string;
  name: string;
  field_id: string;
  description: string;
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
}

export interface Recommendation {
  learner_id: string;
  recommended_concept: string;
  reason: string;
  concept_name: string | null;
}

export interface LearningContent {
  content_id: string;
  concept_id: string;
  kind: "lesson" | "worked_example";
  title: string;
  body: string;
  position: number;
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
}

export interface AnswerResult {
  response_id: string;
  question_id: string;
  submitted_answer: string;
  is_correct: boolean;
}
