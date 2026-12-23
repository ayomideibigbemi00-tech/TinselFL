"""Validated request and response schemas for the Tinsel API."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ClassLevel = Literal["jss1", "jss2", "jss3", "ss1", "ss2", "ss3"]
ClassLevelOrNone = Literal["", "jss1", "jss2", "jss3", "ss1", "ss2", "ss3"]


class APIModel(BaseModel):
    """Base model that rejects undeclared fields."""

    model_config = ConfigDict(extra="forbid")


class AnswerSubmission(APIModel):
    """Validate an answer submitted by a learner."""

    question_id: str = Field(min_length=1, max_length=128)
    submitted_answer: str = Field(min_length=1, max_length=10_000)

    @field_validator("question_id", "submitted_answer")
    @classmethod
    def reject_whitespace_only_values(cls, value: str) -> str:
        """Reject values that contain no non-whitespace characters."""

        if not value.strip():
            raise ValueError("Value cannot contain only whitespace")

        return value


class HealthResponse(APIModel):
    """Liveness response."""

    status: Literal["ok"]
    service: str


class ReadinessResponse(APIModel):
    """Readiness response."""

    status: Literal["ready"]
    service: str


class AcademicFieldResponse(APIModel):
    """Public academic-field representation."""

    field_id: str
    name: str
    description: str


class SubjectResponse(APIModel):
    """Public subject representation."""

    subject_id: str
    name: str
    field_id: str
    description: str
    class_level: str


class TopicResponse(APIModel):
    """Public topic representation."""

    topic_id: str
    name: str
    subject_id: str
    parent_topic_id: str | None
    description: str
    # Teaching order in the curriculum; lists already come in this order.
    position: int = 0


class ConceptResponse(APIModel):
    """Public concept representation."""

    concept_id: str
    name: str
    subject_id: str
    topic_id: str
    description: str
    prerequisites: tuple[str, ...]
    # Teaching order in the curriculum; lists already come in this order.
    position: int = 0


class LearningContentResponse(APIModel):
    """A lesson or worked example for a concept."""

    content_id: str
    concept_id: str
    kind: Literal["lesson", "worked_example"]
    title: str
    body: str
    position: int
    # The shorter Regular explanation; empty means Regular shows ``body``.
    regular_body: str = ""


class ConceptProgressResponse(APIModel):
    """Progress statistics for one concept."""

    attempts: int
    correct: int
    incorrect: int
    accuracy: float
    mastery: float


class ResponseHistoryItem(APIModel):
    """One public learner response in the progress history."""

    response_id: str
    question_id: str
    concept_id: str | None
    submitted_answer: str
    is_correct: bool
    timestamp: int


class ProgressResponse(APIModel):
    """Learner progress report."""

    learner_id: str
    total_attempts: int
    correct_answers: int
    incorrect_answers: int
    accuracy: float
    concepts: dict[str, ConceptProgressResponse]
    history: list[ResponseHistoryItem]


class MasteryPointResponse(APIModel):
    """Mastery bands, by concept ID, at one moment. Unstarted ones are absent."""

    at: int
    bands: dict[str, Literal["needs_work", "developing", "mastered"]]


class MasteryHistoryResponse(APIModel):
    """A learner's mastery bands at weekly points, oldest first."""

    learner_id: str
    points: list[MasteryPointResponse]


class PerformanceTrendResponse(APIModel):
    """Learner performance trend."""

    learner_id: str
    trend: Literal["improving", "declining", "stable", "insufficient_data"]
    previous_accuracy: float | None
    recent_accuracy: float | None
    change: float | None
    previous_attempts: int
    recent_attempts: int


class RecommendationResponse(APIModel):
    """Recommended concept and supporting explanation."""

    learner_id: str
    recommended_concept: str
    estimated_mastery: float
    attempts: int
    recommended_difficulty: float
    reason: str
    concept_name: str | None = None
    prerequisites: tuple[str, ...] | None = None


class PublicQuestion(APIModel):
    """Question data that is safe to expose to a learner."""

    question_id: str
    concept_id: str
    prompt: str
    difficulty: float = Field(ge=0.0, le=1.0)
    question_type: Literal["multiple_choice", "short_answer", "true_false"]
    options: tuple[str, ...]


class NextQuestionResponse(APIModel):
    """Recommended concept and its next question."""

    learner_id: str
    recommendation: RecommendationResponse
    question: PublicQuestion


class AnswerSubmissionResponse(APIModel):
    """Public result of a submitted answer."""

    response_id: str
    learner_id: str
    question_id: str
    submitted_answer: str
    is_correct: bool
    timestamp: int
    # Set only after a wrong answer, so the learner can see what was expected.
    correct_answer: str | None = None
    # How to work it out, step by step, after any answer ("" if not written
    # yet). ``working_regular`` is the Regular-level text, "" if the same.
    working: str = ""
    working_regular: str = ""


class ContentCompletionResponse(APIModel):
    """A recorded completion of a lesson or worked example."""

    completion_id: str
    learner_id: str
    content_id: str
    timestamp: int


class ConceptMasteryResponse(APIModel):
    """One concept on the learner's mastery map. Bands, not numbers."""

    concept_id: str
    name: str
    subject_id: str
    topic_id: str
    description: str
    prerequisites: tuple[str, ...]
    band: Literal["not_started", "needs_work", "developing", "mastered"]
    attempts: int
    # The class the concept is taught in ("" when its subject has none).
    class_level: str
    # True for an earlier-class concept the learner has not tried, which
    # Tinsel assumes they already know because of the class they chose.
    presumed: bool


class PrerequisiteWarning(APIModel):
    """A direct prerequisite the learner has not yet mastered."""

    prerequisite_id: str
    name: str
    mastery: float | None


class EvaluationItem(APIModel):
    """One evaluation answer, for the results screen. Never the answer key."""

    question_id: str
    prompt: str
    difficulty: float
    is_correct: bool


class EvaluationProgress(APIModel):
    """How far the learner is through a concept's evaluation (its first
    ``total`` answers), on the evaluation-first path."""

    total: int
    answered: int
    correct: int
    items: list[EvaluationItem] = []


class NextActivityResponse(APIModel):
    """The learner's next lesson, worked example or question on a concept."""

    learner_id: str
    path: Literal["lessons_first", "evaluation_first"]
    concept_id: str
    concept_name: str
    source: Literal["learner_choice", "recommendation", "prerequisite_review"]
    activity_type: Literal[
        "lesson",
        "worked_example",
        "question",
        "review_worked_example",
        "none",
    ]
    content: LearningContentResponse | None
    question: PublicQuestion | None
    prerequisite_warning: list[PrerequisiteWarning]
    evaluation: EvaluationProgress | None = None


# Accounts and institutions


def _reject_blank(value: str) -> str:
    if not value.strip():
        raise ValueError("Value cannot contain only whitespace")

    return value.strip()


class InstitutionResponse(APIModel):
    """A school, or the built-in Tinsel Independent institution."""

    institution_id: str
    name: str
    kind: Literal["school", "independent"]
    status: Literal["pending", "active", "suspended"]


class MembershipResponse(APIModel):
    """One role an account holds (or has requested) in one institution."""

    membership_id: str
    account_id: str
    institution_id: str
    role: Literal["student", "teacher", "school_admin"]
    status: Literal["pending", "active", "rejected", "suspended"]
    class_level: ClassLevelOrNone
    requested_class_level: ClassLevelOrNone


class AccountResponse(APIModel):
    """The signed-in account. Identity details come from the login provider."""

    account_id: str
    display_name: str
    email: str
    is_platform_admin: bool


class ProfileUpdate(APIModel):
    """What a learner can change about themselves."""

    display_name: str = Field(min_length=1, max_length=80)

    @field_validator("display_name")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        return _reject_blank(value)


class MeResponse(APIModel):
    """Who the caller is, and every institution they belong to."""

    account: AccountResponse
    memberships: list[MembershipResponse]


class SchoolApplication(APIModel):
    """Ask Tinsel to onboard a school; the applicant becomes its admin."""

    institution_id: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=200)

    @field_validator("institution_id", "name")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        return _reject_blank(value)


class InviteCodeRequest(APIModel):
    """Issue an invite code for the caller's current school."""

    role: Literal["student", "teacher"] = "student"
    valid_days: int = Field(default=30, ge=1, le=365)
    max_uses: int | None = Field(default=None, ge=1, le=10_000)


class InviteCodeResponse(APIModel):
    code: str
    institution_id: str
    role: Literal["student", "teacher"]
    expires_at: int
    max_uses: int | None
    uses: int


class InviteCodeRedemption(APIModel):
    code: str = Field(min_length=1, max_length=32)

    @field_validator("code")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        return _reject_blank(value)


class JoinDecision(APIModel):
    approve: bool


class ClassChoice(APIModel):
    """The class a student says they are in."""

    class_level: ClassLevel


class JoinRequest(APIModel):
    """Optional details sent with a request to join a school."""

    class_level: ClassLevelOrNone = ""


class StudentResponse(APIModel):
    """A school's view of one student. Names, never account IDs."""

    membership_id: str
    display_name: str
    status: Literal["pending", "active", "suspended"]
    class_level: ClassLevelOrNone
    requested_class_level: ClassLevelOrNone
    # Only while suspended: when (Unix seconds), by whom, in which role.
    suspended_at: int = 0
    suspended_by_name: str = ""
    suspended_by_role: Literal["", "teacher", "school_admin"] = ""


# Teacher, school admin and Tinsel admin portals. Mastery appears only as
# bands; learners appear by name and membership ID, never account ID.

Band = Literal["not_started", "needs_work", "developing", "mastered"]


class BandCounts(APIModel):
    mastered: int
    developing: int
    needs_work: int
    not_started: int


class ClassSummaryResponse(APIModel):
    """One class on the teacher's home screen."""

    class_level: ClassLevel
    students: int
    awaiting_confirmation: int
    needs_attention: int
    active_this_week: int
    band_totals: BandCounts


class ClassConceptResponse(APIModel):
    concept_id: str
    name: str
    topic_id: str
    topic_name: str
    class_level: ClassLevelOrNone
    prerequisites: list[str]


class ClassStudentResponse(APIModel):
    membership_id: str
    display_name: str
    class_level: ClassLevel
    awaiting_confirmation: bool
    needs_attention: bool
    # Names of concepts in "needs work" after several answers (any class).
    struggling_with: list[str]
    band_counts: BandCounts
    bands: dict[str, Band]
    last_answer_at: int | None
    answers: int


class ConceptGapResponse(APIModel):
    concept_id: str
    name: str
    students: list[str]


class ClassReportResponse(APIModel):
    class_level: ClassLevel
    concepts: list[ClassConceptResponse]
    students: list[ClassStudentResponse]
    band_totals: BandCounts
    weak_concepts: list[ConceptGapResponse]
    missing_prerequisites: list[ConceptGapResponse]
    active_this_week: int


class StudentConceptResponse(APIModel):
    concept_id: str
    name: str
    topic_name: str
    class_level: ClassLevelOrNone
    band: Band


class RecentAnswerResponse(APIModel):
    concept_id: str
    concept_name: str
    correct: bool
    timestamp: int


class NextStepResponse(APIModel):
    concept_id: str
    concept_name: str
    reason: str


class StudentDetailResponse(APIModel):
    membership_id: str
    display_name: str
    class_level: ClassLevel
    awaiting_confirmation: bool
    band_counts: BandCounts
    concepts: list[StudentConceptResponse]
    earlier_concepts: list[StudentConceptResponse]
    struggling_with: list[str]
    next_step: NextStepResponse | None
    recent_answers: list[RecentAnswerResponse]
    last_answer_at: int | None


class TeachingScopeResponse(APIModel):
    """What the caller may see in the current school."""

    role: Literal["teacher", "school_admin"]
    classes: list[ClassLevel]


class StaffResponse(APIModel):
    membership_id: str
    display_name: str
    email: str
    role: Literal["teacher", "school_admin"]
    classes: list[ClassLevel]


class TeacherClasses(APIModel):
    class_levels: list[ClassLevel] = Field(max_length=6)


class SchoolOverviewResponse(APIModel):
    institution_id: str
    name: str
    students: int
    teachers: int
    school_admins: int
    pending_requests: int
    class_changes: int
    students_by_class: dict[str, int]
    unassigned_students: int
    suspended_students: int = 0


class ApiErrorResponse(APIModel):
    error_id: str
    occurred_at: int
    method: str
    route: str
    error_type: str
    location: str


class InstitutionSummaryResponse(APIModel):
    institution_id: str
    name: str
    kind: Literal["school", "independent"]
    status: Literal["pending", "active", "suspended"]
    students: int
    teachers: int
    school_admins: int
    pending_requests: int


class InstitutionStatusChange(APIModel):
    status: Literal["active", "suspended"]
