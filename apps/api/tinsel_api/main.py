"""Tinsel API application."""

import os
import sqlite3
import time
import uuid
from contextlib import asynccontextmanager, closing
from dataclasses import asdict
from pathlib import Path as FilePath
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from tinsel_api import (
    backups,
    content_worker,
    curriculum_uploads,
    lesson_notes,
    question_reports,
    student_records,
)
from tinsel_api.dependencies import (
    CurrentAccount,
    CurrentContext,
    get_directory,
    get_request_assessment_service,
    get_request_learning_service,
    get_request_repositories,
    get_request_teaching_service,
)
from tinsel_api.error_log import FILE_NAME as ERROR_LOG_FILE
from tinsel_api.error_log import ErrorLog
from tinsel_api.rate_limit import (
    SlidingWindowRateLimiter,
    caller_key,
    configured_rate_limit,
)
from tinsel_api.schemas import (
    AcademicFieldResponse,
    AccountResponse,
    AnswerSubmission,
    AnswerSubmissionResponse,
    ApiErrorResponse,
    ClassChoice,
    ClassReportResponse,
    ClassSummaryResponse,
    ConceptMasteryResponse,
    ConceptResponse,
    ContentCompletionResponse,
    HealthResponse,
    InstitutionResponse,
    InstitutionStatusChange,
    InstitutionSummaryResponse,
    InviteCodeRedemption,
    InviteCodeRequest,
    InviteCodeResponse,
    JoinDecision,
    JoinRequest,
    LearningContentResponse,
    MasteryHistoryResponse,
    MasteryPointResponse,
    MembershipResponse,
    MeResponse,
    NextActivityResponse,
    NextQuestionResponse,
    PerformanceTrendResponse,
    ProfileUpdate,
    ProgressResponse,
    PublicQuestion,
    ReadinessResponse,
    RecommendationResponse,
    SchoolApplication,
    SchoolOverviewResponse,
    StaffResponse,
    StudentDetailResponse,
    StudentResponse,
    SubjectResponse,
    TeacherClasses,
    TeachingScopeResponse,
    TopicResponse,
)
from tinsel_edu import audit_log
from tinsel_edu.assessment_service import (
    AssessmentService,
    QuestionAlreadyAnsweredError,
)
from tinsel_edu.class_levels import CLASS_LEVELS
from tinsel_edu.directory import (
    ACTIVE,
    PENDING,
    SCHOOL,
    SCHOOL_ADMIN,
    STUDENT,
    SUSPENDED,
    TEACHER,
    DirectoryError,
)
from tinsel_edu.learning_service import LearningService
from tinsel_edu.mastery_bands import mastery_band
from tinsel_edu.recommender import NoEligibleConceptError
from tinsel_edu.teaching import Learner, TeachingService

Repositories = Annotated[dict, Depends(get_request_repositories)]
Assessment = Annotated[
    AssessmentService,
    Depends(get_request_assessment_service),
]
Learning = Annotated[LearningService, Depends(get_request_learning_service)]
Teaching = Annotated[TeachingService, Depends(get_request_teaching_service)]
ClassLevelPath = Annotated[
    Literal["jss1", "jss2", "jss3", "ss1", "ss2", "ss3"],
    Path(),
]
LearnerId = Annotated[str, Path(min_length=1, max_length=128)]
# The subject a learner chose to study (an academic field such as
# "mathematics", which spans every class). Empty or absent means all subjects.
SubjectChoice = Annotated[str, Query(max_length=128)]
ResourceId = Annotated[str, Path(min_length=1, max_length=128)]


def _validate_path_identifier(value: str, field_name: str) -> None:
    """Reject path identifiers that contain only whitespace."""

    if not value.strip():
        raise HTTPException(
            status_code=422,
            detail=f"{field_name} cannot be empty",
        )


def _cors_origins() -> list[str]:
    """Web origins allowed to call the API from a browser.

    Set ``TINSEL_CORS_ORIGINS`` to a comma-separated list, for example the
    deployed web app. Unset means no cross-origin access; local development
    uses the web app's proxy instead.
    """

    return [
        origin.strip()
        for origin in os.getenv("TINSEL_CORS_ORIGINS", "").split(",")
        if origin.strip()
    ]


def _require_self(learner_id: str, context) -> None:
    """Learners may only read and write their own learning record.

    Teacher and school admin views of other learners come with the portal.
    """

    _validate_path_identifier(learner_id, "learner_id")

    if learner_id != context.account.account_id:
        raise HTTPException(
            status_code=403,
            detail="You can only access your own learning record",
        )


def _directory_call(action):
    """Run a directory action and translate its errors to HTTP responses."""

    try:
        return action()
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Not found") from exc
    except DirectoryError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


def _class_level(context) -> str:
    """The class the caller learns at in this institution ("" if none)."""

    return context.membership.effective_class_level


def _teaching_classes(context) -> tuple[str, ...]:
    """Classes whose learning records the caller may see in this school.

    Only teachers and school admins of the school they are acting for. Tinsel
    admins do not read schools' learner data, so they get nothing here unless
    they also hold a staff role in that school.
    """

    if context.membership.role not in (TEACHER, SCHOOL_ADMIN):
        raise HTTPException(
            status_code=403,
            detail="Only teachers and school admins of this school can see this",
        )

    return get_directory().visible_classes(
        context.account.account_id, context.institution_id
    )


def _require_school_admin(context) -> None:
    if context.membership.role != SCHOOL_ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Only a school admin of this school can do this",
        )


def _learners(context, class_levels) -> list[Learner]:
    """Active students of the caller's school in the given classes."""

    return [
        Learner(
            membership_id=entry.membership_id,
            learner_id=entry.account_id,
            display_name=entry.display_name or "Unnamed student",
            class_level=entry.class_level,
            awaiting_confirmation=entry.awaiting_confirmation,
        )
        for entry in get_directory().roster(context.institution_id)
        if entry.class_level in class_levels
    ]


def _get_recommendation(
    learner_id: str,
    learning: LearningService,
    class_level: str,
    field_id: str = "",
) -> RecommendationResponse:
    """Build a validated recommendation and translate expected domain errors."""

    try:
        recommendation = learning.recommend(learner_id, class_level, field_id.strip())

    except NoEligibleConceptError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

    except KeyError as exc:
        raise HTTPException(
            status_code=404,
            detail="Concept not found",
        ) from exc

    return RecommendationResponse.model_validate(recommendation)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the platform directory and Tinsel Independent."""

    get_directory()
    yield


def create_app() -> FastAPI:
    """Create the Tinsel API application."""

    application = FastAPI(
        title="Tinsel API",
        description="API for the Tinsel personalised learning platform.",
        version="0.1.0",
        lifespan=lifespan,
    )

    # The mastery map lists every concept (about 80 KB for all of Maths);
    # compressed it is a fraction of that on a slow phone connection.
    application.add_middleware(GZipMiddleware, minimum_size=1024)

    # Unplanned errors: the learner gets a reference code, Tinsel admins see a
    # summary on their page, and the full traceback goes to the server log.
    # Added before CORS, so the browser can read this answer too.
    @application.middleware("http")
    async def record_unexpected_errors(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as error:  # noqa: BLE001 - logged in full by record()
            route = getattr(request.scope.get("route"), "path", None) or "(no route)"
            error_id = get_error_log().record(error, method=request.method, route=route)
            return JSONResponse(
                status_code=500,
                content={
                    "detail": (
                        f"Something went wrong on Tinsel's side. Reference: {error_id}."
                    ),
                    "error_id": error_id,
                },
            )

    limiter = SlidingWindowRateLimiter(max_requests=configured_rate_limit())

    @application.middleware("http")
    async def rate_limit_posts(request: Request, call_next):
        if request.method == "POST" and limiter.max_requests > 0:
            # Verifying a token can fetch Clerk's keys once, so keep it off
            # the event loop.
            caller = await run_in_threadpool(
                caller_key,
                request.headers.get("authorization"),
                request.headers.get("x-tinsel-dev-user"),
                request.client.host if request.client else None,
            )
            retry_after = limiter.check(caller, request.url.path)
            if retry_after is not None:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please try again shortly."},
                    headers={"Retry-After": str(retry_after)},
                )
        return await call_next(request)

    origins = _cors_origins()

    if origins:
        application.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_methods=["GET", "POST"],
            allow_headers=[
                "Authorization",
                "Content-Type",
                "X-Tinsel-Institution",
                "X-Tinsel-Dev-User",
            ],
        )

    @application.get("/health", response_model=HealthResponse)
    def health():
        """Return process liveness without checking external dependencies."""

        return {
            "status": "ok",
            "service": "tinsel-api",
        }

    @application.get("/ready", response_model=ReadinessResponse)
    def readiness():
        """Check whether the platform directory is reachable."""

        try:
            directory = get_directory()

            with closing(directory.connect()) as connection:
                connection.execute("SELECT 1").fetchone()

        except (OSError, sqlite3.Error, ValueError) as exc:
            raise HTTPException(
                status_code=503,
                detail="The platform directory is unavailable",
            ) from exc

        return {
            "status": "ready",
            "service": "tinsel-api",
        }

    @application.get(
        "/api/v1/fields",
        response_model=list[AcademicFieldResponse],
    )
    def list_fields(repositories: Repositories):
        return [vars_safe(item) for item in repositories["fields"].get_all()]

    @application.get(
        "/api/v1/subjects",
        response_model=list[SubjectResponse],
    )
    def list_subjects(repositories: Repositories):
        return [vars_safe(item) for item in repositories["subjects"].get_all()]

    @application.get(
        "/api/v1/subjects/{subject_id}/topics",
        response_model=list[TopicResponse],
    )
    def list_topics(subject_id: ResourceId, repositories: Repositories):
        _validate_path_identifier(subject_id, "subject_id")

        try:
            repositories["subjects"].get(subject_id)
            topics = repositories["topics"].get_by_subject(subject_id)

            return [vars_safe(item) for item in topics]

        except KeyError as exc:
            raise HTTPException(
                status_code=404,
                detail="Subject not found",
            ) from exc

    @application.get(
        "/api/v1/topics/{topic_id}/concepts",
        response_model=list[ConceptResponse],
    )
    def list_concepts(topic_id: ResourceId, repositories: Repositories):
        _validate_path_identifier(topic_id, "topic_id")

        try:
            repositories["topics"].get(topic_id)
            concepts = repositories["concepts"].get_by_topic(topic_id)

            return [vars_safe(item) for item in concepts]

        except KeyError as exc:
            raise HTTPException(
                status_code=404,
                detail="Topic not found",
            ) from exc

    @application.get(
        "/api/v1/concepts/{concept_id}/content",
        response_model=list[LearningContentResponse],
    )
    def list_concept_content(concept_id: ResourceId, repositories: Repositories):
        """Return a concept's lessons, then its worked examples."""

        _validate_path_identifier(concept_id, "concept_id")

        try:
            repositories["concepts"].get(concept_id)
        except KeyError as exc:
            raise HTTPException(
                status_code=404,
                detail="Concept not found",
            ) from exc

        content = repositories["content"].get_by_concept(concept_id)

        return [vars_safe(item) for item in content]

    @application.get(
        "/api/v1/learners/{learner_id}/progress",
        response_model=ProgressResponse,
    )
    def get_learner_progress(
        learner_id: LearnerId,
        context: CurrentContext,
        assessment: Assessment,
    ):
        """Return a learner's progress report."""

        _require_self(learner_id, context)
        return assessment.get_progress(learner_id)

    @application.get(
        "/api/v1/learners/{learner_id}/mastery-map",
        response_model=list[ConceptMasteryResponse],
    )
    def get_learner_mastery_map(
        learner_id: LearnerId,
        context: CurrentContext,
        repositories: Repositories,
        assessment: Assessment,
        learning: Learning,
    ):
        """Every concept in the curriculum with the learner's mastery band."""

        _require_self(learner_id, context)
        progress = assessment.get_progress(learner_id)["concepts"]
        concepts = repositories["concepts"].get_all()
        subject_levels = {
            subject.subject_id: subject.class_level
            for subject in repositories["subjects"].get_all()
        }
        scope = learning.class_scope(learner_id, _class_level(context))
        presumed = scope.presumed if scope is not None else frozenset()

        return [
            ConceptMasteryResponse(
                concept_id=concept.concept_id,
                name=concept.name,
                subject_id=concept.subject_id,
                topic_id=concept.topic_id,
                description=concept.description,
                prerequisites=concept.prerequisites,
                band=mastery_band(
                    progress.get(concept.concept_id, {}).get("mastery"),
                    progress.get(concept.concept_id, {}).get("attempts", 0),
                ),
                attempts=progress.get(concept.concept_id, {}).get("attempts", 0),
                class_level=subject_levels.get(concept.subject_id, ""),
                presumed=(
                    concept.concept_id in presumed
                    and progress.get(concept.concept_id, {}).get("attempts", 0) == 0
                ),
            )
            for concept in concepts
        ]

    @application.get(
        "/api/v1/learners/{learner_id}/mastery-history",
        response_model=MasteryHistoryResponse,
    )
    def get_learner_mastery_history(
        learner_id: LearnerId,
        context: CurrentContext,
        assessment: Assessment,
    ):
        """Return the learner's mastery bands, week by week. Bands, no numbers."""

        _require_self(learner_id, context)
        points = assessment.get_mastery_history(learner_id, now=int(time.time()))

        return MasteryHistoryResponse(
            learner_id=learner_id,
            points=[
                MasteryPointResponse(at=point.at, bands=point.bands) for point in points
            ],
        )

    @application.get(
        "/api/v1/learners/{learner_id}/performance-trend",
        response_model=PerformanceTrendResponse,
    )
    def get_learner_performance_trend(
        learner_id: LearnerId,
        context: CurrentContext,
        assessment: Assessment,
    ):
        """Return the learner's recent performance trend."""

        _require_self(learner_id, context)
        return assessment.get_performance_trend(learner_id)

    @application.get(
        "/api/v1/learners/{learner_id}/recommendations",
        response_model=RecommendationResponse,
    )
    def get_learner_recommendations(
        learner_id: LearnerId,
        context: CurrentContext,
        learning: Learning,
        field_id: SubjectChoice = "",
    ):
        """Return the learner's next recommended concept, from their class.

        ``field_id`` keeps it to the subject the learner chose to study.
        """

        _require_self(learner_id, context)

        return _get_recommendation(
            learner_id=learner_id,
            learning=learning,
            class_level=_class_level(context),
            field_id=field_id,
        )

    @application.get(
        "/api/v1/learners/{learner_id}/next-question",
        response_model=NextQuestionResponse,
    )
    def get_next_question(
        learner_id: LearnerId,
        context: CurrentContext,
        assessment: Assessment,
        learning: Learning,
        field_id: SubjectChoice = "",
    ):
        """Select the next question using the learner's recommendation."""

        _require_self(learner_id, context)

        recommendation = _get_recommendation(
            learner_id=learner_id,
            learning=learning,
            class_level=_class_level(context),
            field_id=field_id,
        )

        question = assessment.get_next_question(
            learner_id=learner_id,
            concept_id=recommendation.recommended_concept,
            starting_difficulty=recommendation.recommended_difficulty,
        )

        if question is None:
            raise HTTPException(
                status_code=409,
                detail=(
                    "No unanswered question is currently available "
                    "for the recommended concept"
                ),
            )

        # Explicitly construct the public representation. Never serialize the
        # full Question object, because it contains the correct answer.
        public_question = PublicQuestion(
            question_id=question.question_id,
            concept_id=question.concept_id,
            prompt=question.prompt,
            difficulty=question.difficulty,
            question_type=question.question_type,
            options=question.options,
        )

        return NextQuestionResponse(
            learner_id=learner_id,
            recommendation=recommendation,
            question=public_question,
        )

    @application.get(
        "/api/v1/learners/{learner_id}/next-activity",
        response_model=NextActivityResponse,
    )
    def get_next_activity(
        learner_id: LearnerId,
        context: CurrentContext,
        learning: Learning,
        path: Literal["lessons_first", "evaluation_first"] = "lessons_first",
        concept_id: Annotated[
            str | None,
            Query(min_length=1, max_length=128),
        ] = None,
        field_id: SubjectChoice = "",
    ):
        """Return the next lesson, worked example or question.

        ``concept_id`` is the learner's own choice; without it the recommender
        chooses. A chosen concept with unmastered prerequisites is still served,
        with a warning.
        """

        _require_self(learner_id, context)

        if concept_id is not None:
            _validate_path_identifier(concept_id, "concept_id")

        try:
            result = learning.next_activity(
                learner_id=learner_id,
                path=path,
                concept_id=concept_id,
                class_level=_class_level(context),
                field_id=field_id.strip(),
            )

        except KeyError as exc:
            raise HTTPException(
                status_code=404,
                detail="Concept not found",
            ) from exc

        except NoEligibleConceptError as exc:
            raise HTTPException(
                status_code=409,
                detail=str(exc),
            ) from exc

        question = result["question"]
        content = result["content"]

        return NextActivityResponse(
            learner_id=learner_id,
            path=path,
            concept_id=result["concept_id"],
            concept_name=result["concept_name"],
            source=result["source"],
            activity_type=result["activity_type"],
            content=vars_safe(content) if content is not None else None,
            question=(
                PublicQuestion(
                    question_id=question.question_id,
                    concept_id=question.concept_id,
                    prompt=question.prompt,
                    difficulty=question.difficulty,
                    question_type=question.question_type,
                    options=question.options,
                )
                if question is not None
                else None
            ),
            prerequisite_warning=result["prerequisite_warning"],
            evaluation=result["evaluation"],
        )

    @application.post(
        "/api/v1/learners/{learner_id}/content/{content_id}/complete",
        response_model=ContentCompletionResponse,
        status_code=201,
    )
    def complete_content(
        learner_id: LearnerId,
        context: CurrentContext,
        content_id: ResourceId,
        learning: Learning,
    ):
        """Record that the learner finished a lesson or worked example."""

        _require_self(learner_id, context)
        _validate_path_identifier(content_id, "content_id")

        try:
            completion = learning.complete_content(
                learner_id=learner_id,
                content_id=content_id,
                completion_id=uuid.uuid4().hex,
                timestamp=int(time.time()),
            )

        except KeyError as exc:
            raise HTTPException(
                status_code=404,
                detail="Content not found",
            ) from exc

        return vars_safe(completion)

    @application.post(
        "/api/v1/learners/{learner_id}/answers",
        response_model=AnswerSubmissionResponse,
    )
    def submit_learner_answer(
        learner_id: LearnerId,
        context: CurrentContext,
        submission: AnswerSubmission,
        assessment: Assessment,
        answered_in: Literal["evaluation", "practice"] | None = Query(
            default=None, alias="context"
        ),
    ):
        """Grade and persist a learner's answer.

        ``?context=evaluation`` or ``?context=practice`` says where it was
        answered; only evaluation answers count towards the concept's
        evaluation. It is a query parameter, not a body field, so a web app
        that sends it still works with an API that predates it (the body
        rejects unknown fields). Left out, the answer counts as before.
        """

        _require_self(learner_id, context)

        try:
            response = assessment.submit_answer(
                question_id=submission.question_id,
                response_id=uuid.uuid4().hex,
                learner_id=learner_id,
                submitted_answer=submission.submitted_answer,
                timestamp=int(time.time()),
                require_open=True,
                in_evaluation=None
                if answered_in is None
                else answered_in == "evaluation",
            )

        except KeyError as exc:
            raise HTTPException(
                status_code=404,
                detail="Question not found",
            ) from exc

        except QuestionAlreadyAnsweredError as exc:
            raise HTTPException(
                status_code=409,
                detail=str(exc),
            ) from exc

        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            ) from exc

        question = assessment.questions.get(response.question_id)

        return AnswerSubmissionResponse(
            response_id=response.response_id,
            learner_id=response.learner_id,
            question_id=response.question_id,
            submitted_answer=response.submitted_answer,
            is_correct=response.is_correct,
            timestamp=response.timestamp,
            correct_answer=None if response.is_correct else question.correct_answer,
            working=question.working,
            working_regular=question.working_regular,
        )

    # Accounts, schools and memberships

    @application.get("/api/v1/me", response_model=MeResponse)
    def get_me(account: CurrentAccount):
        """Return the signed-in account and all of its memberships."""

        memberships = get_directory().memberships(account.account_id)

        return MeResponse(
            account={
                "account_id": account.account_id,
                "display_name": account.display_name,
                "email": account.email,
                "is_platform_admin": account.is_platform_admin,
            },
            memberships=[vars_safe(item) for item in memberships],
        )

    @application.post("/api/v1/me/profile", response_model=AccountResponse)
    def update_profile(profile: ProfileUpdate, account: CurrentAccount):
        """Set the name Tinsel shows for the signed-in learner."""

        updated = _directory_call(
            lambda: get_directory().set_display_name(
                account.account_id,
                profile.display_name,
            )
        )

        return AccountResponse(
            account_id=updated.account_id,
            display_name=updated.display_name,
            email=updated.email,
            is_platform_admin=updated.is_platform_admin,
        )

    @application.get("/api/v1/schools", response_model=list[InstitutionResponse])
    def list_schools(account: CurrentAccount):
        """List onboarded (active) schools a learner can ask to join."""

        return [
            vars_safe(item)
            for item in get_directory().list_institutions(status=ACTIVE)
            if item.kind == SCHOOL
        ]

    @application.post(
        "/api/v1/schools/apply",
        response_model=InstitutionResponse,
        status_code=201,
    )
    def apply_for_school(application_form: SchoolApplication, account: CurrentAccount):
        """Ask Tinsel to onboard a school. A Tinsel admin approves it."""

        institution = _directory_call(
            lambda: get_directory().apply_for_school(
                account_id=account.account_id,
                institution_id=application_form.institution_id,
                name=application_form.name,
            )
        )

        return vars_safe(institution)

    @application.post(
        "/api/v1/schools/{institution_id}/approve",
        response_model=InstitutionResponse,
    )
    def approve_school(institution_id: ResourceId, account: CurrentAccount):
        """Activate a pending school and its applicant (Tinsel admins only)."""

        institution = _directory_call(
            lambda: get_directory().approve_school(
                institution_id,
                approved_by=account.account_id,
            )
        )

        return vars_safe(institution)

    @application.post(
        "/api/v1/schools/{institution_id}/join-requests",
        response_model=MembershipResponse,
        status_code=201,
    )
    def request_to_join(
        institution_id: ResourceId,
        account: CurrentAccount,
        details: JoinRequest | None = None,
    ):
        """Ask to join an onboarded school as a student, optionally with a class.

        Until a teacher or school admin approves, the learner keeps learning
        in Tinsel Independent. Approving the request also confirms the class.
        """

        class_level = details.class_level if details is not None else ""

        membership = _directory_call(
            lambda: get_directory().request_to_join(
                account.account_id,
                institution_id,
                class_level,
            )
        )

        return vars_safe(membership)

    @application.get(
        "/api/v1/schools/{institution_id}/join-requests",
        response_model=list[MembershipResponse],
    )
    def list_join_requests(institution_id: ResourceId, account: CurrentAccount):
        """List pending requests (teachers, school admins and Tinsel admins)."""

        directory = get_directory()

        if not _directory_call(
            lambda: directory.can_manage(account.account_id, institution_id)
        ):
            raise HTTPException(
                status_code=403,
                detail="Not allowed to view requests for this school",
            )

        requests = directory.pending_requests(institution_id)

        if requests:
            student_records.record(
                institution_id, account, audit_log.VIEWED_STUDENT_LIST
            )

        return [vars_safe(item) for item in requests]

    @application.post(
        "/api/v1/schools/{institution_id}/join-requests/{membership_id}",
        response_model=MembershipResponse,
    )
    def decide_join_request(
        institution_id: ResourceId,
        membership_id: ResourceId,
        decision: JoinDecision,
        account: CurrentAccount,
    ):
        """Approve or reject a pending join request."""

        directory = get_directory()

        if not _directory_call(
            lambda: directory.can_manage(account.account_id, institution_id)
        ):
            raise HTTPException(
                status_code=403,
                detail="Not allowed to decide requests for this school",
            )

        membership = _directory_call(lambda: directory.get_membership(membership_id))

        if membership.institution_id != institution_id:
            raise HTTPException(status_code=404, detail="Not found")

        decided = _directory_call(
            lambda: directory.decide_request(
                membership_id,
                approve=decision.approve,
                decided_by=account.account_id,
            )
        )

        if decided.role == STUDENT:
            student_records.record(
                institution_id,
                account,
                audit_log.APPROVED_JOIN
                if decision.approve
                else audit_log.DECLINED_JOIN,
                membership_id=membership_id,
                class_level=decided.class_level,
            )

        return vars_safe(decided)

    @application.post(
        "/api/v1/me/memberships/{membership_id}/class",
        response_model=MembershipResponse,
    )
    def choose_class(
        membership_id: ResourceId,
        choice: ClassChoice,
        account: CurrentAccount,
    ):
        """Choose your class for one of your student memberships.

        Applies at once in Tinsel Independent. In a school it waits for a
        teacher or school admin to confirm; until then you are taught at the
        class you chose.
        """

        membership = _directory_call(
            lambda: get_directory().choose_class(
                account.account_id,
                membership_id,
                choice.class_level,
            )
        )

        return vars_safe(membership)

    @application.get(
        "/api/v1/schools/{institution_id}/students",
        response_model=list[StudentResponse],
    )
    def list_students(institution_id: ResourceId, account: CurrentAccount):
        """Students and join requests, with their classes (teachers and admins)."""

        directory = get_directory()

        if not _directory_call(
            lambda: directory.can_manage(account.account_id, institution_id)
        ):
            raise HTTPException(
                status_code=403,
                detail="Not allowed to view students for this school",
            )

        students = _directory_call(lambda: directory.students(institution_id))

        if students:
            student_records.record(
                institution_id, account, audit_log.VIEWED_STUDENT_LIST
            )

        return [vars_safe(item) for item in students]

    def _school_student(
        institution_id: str,
        membership_id: str,
        account_id: str,
    ):
        directory = get_directory()

        if not _directory_call(
            lambda: directory.can_manage(account_id, institution_id)
        ):
            raise HTTPException(
                status_code=403,
                detail="Not allowed to manage classes for this school",
            )

        membership = _directory_call(lambda: directory.get_membership(membership_id))

        if membership.institution_id != institution_id:
            raise HTTPException(status_code=404, detail="Not found")

        return membership

    @application.post(
        "/api/v1/schools/{institution_id}/students/{membership_id}/class-request",
        response_model=MembershipResponse,
    )
    def decide_class_request(
        institution_id: ResourceId,
        membership_id: ResourceId,
        decision: JoinDecision,
        account: CurrentAccount,
    ):
        """Confirm or decline the class a student asked for."""

        before = _school_student(institution_id, membership_id, account.account_id)

        decided = _directory_call(
            lambda: get_directory().decide_class_request(
                membership_id,
                approve=decision.approve,
                decided_by=account.account_id,
            )
        )

        student_records.record(
            institution_id,
            account,
            audit_log.CONFIRMED_CLASS if decision.approve else audit_log.DECLINED_CLASS,
            membership_id=membership_id,
            class_level=before.requested_class_level,
        )

        return vars_safe(decided)

    @application.post(
        "/api/v1/schools/{institution_id}/students/{membership_id}/class",
        response_model=MembershipResponse,
    )
    def assign_class(
        institution_id: ResourceId,
        membership_id: ResourceId,
        choice: ClassChoice,
        account: CurrentAccount,
    ):
        """Set a student's class directly (teachers and school admins)."""

        _school_student(institution_id, membership_id, account.account_id)

        assigned = _directory_call(
            lambda: get_directory().assign_class(
                membership_id,
                choice.class_level,
                assigned_by=account.account_id,
            )
        )

        student_records.record(
            institution_id,
            account,
            audit_log.SET_CLASS,
            membership_id=membership_id,
            class_level=choice.class_level,
        )

        return vars_safe(assigned)

    @application.post(
        "/api/v1/invite-codes",
        response_model=InviteCodeResponse,
        status_code=201,
    )
    def create_invite_code(request: InviteCodeRequest, context: CurrentContext):
        """Issue an invite code for the school the caller is acting for."""

        invite = _directory_call(
            lambda: get_directory().create_invite_code(
                institution_id=context.institution_id,
                role=request.role,
                created_by=context.account.account_id,
                valid_days=request.valid_days,
                max_uses=request.max_uses,
            )
        )

        return vars_safe(invite)

    @application.post(
        "/api/v1/me/invite-codes/redeem",
        response_model=MembershipResponse,
        status_code=201,
    )
    def redeem_invite_code(redemption: InviteCodeRedemption, account: CurrentAccount):
        """Join a school with an invite code from a teacher or school admin."""

        membership = _directory_call(
            lambda: get_directory().redeem_invite_code(
                account.account_id,
                redemption.code,
            )
        )

        return vars_safe(membership)

    # Teacher portal: what each class knows. Reads one school's database, the
    # one the caller's own active membership names.

    @application.get("/api/v1/teaching/scope", response_model=TeachingScopeResponse)
    def get_teaching_scope(context: CurrentContext):
        """The caller's staff role here and the classes they can see."""

        classes = _teaching_classes(context)
        return TeachingScopeResponse(
            role=context.membership.role,
            classes=list(classes),
        )

    @application.get(
        "/api/v1/teaching/classes",
        response_model=list[ClassSummaryResponse],
    )
    def list_teaching_classes(context: CurrentContext, teaching: Teaching):
        """Each class the caller can see, with its size and band totals."""

        classes = _teaching_classes(context)
        learners = _learners(context, classes)
        now = int(time.time())
        summaries = []

        for class_level in classes:
            members = [item for item in learners if item.class_level == class_level]

            if not members and context.membership.role == SCHOOL_ADMIN:
                continue

            report = teaching.class_report(class_level, members, now)
            summaries.append(
                ClassSummaryResponse(
                    class_level=class_level,
                    students=len(members),
                    awaiting_confirmation=sum(
                        1 for item in members if item.awaiting_confirmation
                    ),
                    needs_attention=sum(
                        1 for item in report.students if item.needs_attention
                    ),
                    active_this_week=report.active_this_week,
                    band_totals=report.band_totals,
                )
            )

        return summaries

    @application.get(
        "/api/v1/teaching/classes/{class_level}",
        response_model=ClassReportResponse,
    )
    def get_class_report(
        class_level: ClassLevelPath,
        context: CurrentContext,
        teaching: Teaching,
    ):
        """Every student by concept, as bands, plus the class's gaps."""

        if class_level not in _teaching_classes(context):
            raise HTTPException(
                status_code=403,
                detail="You are not linked to this class",
            )

        learners = _learners(context, (class_level,))
        report = teaching.class_report(class_level, learners, int(time.time()))

        if learners:
            student_records.record(
                context.institution_id,
                context.account,
                audit_log.VIEWED_CLASS,
                class_level=class_level,
            )

        return ClassReportResponse.model_validate(asdict(report))

    @application.get(
        "/api/v1/teaching/students/{membership_id}",
        response_model=StudentDetailResponse,
    )
    def get_student_detail(
        membership_id: ResourceId,
        context: CurrentContext,
        teaching: Teaching,
        learning: Learning,
    ):
        """One student's bands, gaps, next step and recent answers."""

        classes = _teaching_classes(context)
        learner = next(
            (
                item
                for item in _learners(context, classes)
                if item.membership_id == membership_id
            ),
            None,
        )

        if learner is None:
            # Not in this school, not a current student, or not in a class the
            # caller teaches: all look the same.
            raise HTTPException(status_code=404, detail="Student not found")

        catalogue = teaching.concept_catalogue()
        class_ids = [
            concept_id
            for concept_id, info in catalogue.items()
            if info.class_level == learner.class_level
        ]
        summary, all_bands = teaching.summarise_learner(learner, class_ids)

        def concept_view(concept_id: str, band: str) -> dict:
            info = catalogue[concept_id]
            return {
                "concept_id": concept_id,
                "name": info.name,
                "topic_name": info.topic_name,
                "class_level": info.class_level,
                "band": band,
            }

        earlier_levels = CLASS_LEVELS[: CLASS_LEVELS.index(learner.class_level)]
        earlier = [
            concept_view(concept_id, all_bands[concept_id])
            for concept_id, info in catalogue.items()
            if info.class_level in earlier_levels and concept_id in all_bands
        ]

        try:
            recommendation = learning.recommend(learner.learner_id, learner.class_level)
            next_step = {
                "concept_id": recommendation["recommended_concept"],
                "concept_name": recommendation.get("concept_name")
                or recommendation["recommended_concept"],
                "reason": recommendation["reason"],
            }
        except (NoEligibleConceptError, KeyError, ValueError):
            next_step = None

        student_records.record(
            context.institution_id,
            context.account,
            audit_log.VIEWED_STUDENT,
            membership_id=learner.membership_id,
            class_level=learner.class_level,
        )

        return StudentDetailResponse(
            membership_id=learner.membership_id,
            display_name=learner.display_name,
            class_level=learner.class_level,
            awaiting_confirmation=learner.awaiting_confirmation,
            band_counts=summary.band_counts,
            concepts=[
                concept_view(concept_id, summary.bands[concept_id])
                for concept_id in class_ids
            ],
            earlier_concepts=earlier,
            struggling_with=[
                catalogue[concept_id].name
                for concept_id in summary.struggling_with
                if concept_id in catalogue
            ],
            next_step=next_step,
            recent_answers=teaching.recent_answers(learner.learner_id),
            last_answer_at=summary.last_answer_at,
        )

    # School admin portal: people, classes and invite codes of one school.
    # Directory data only; the school is the caller's own active membership.

    @application.get("/api/v1/school/overview", response_model=SchoolOverviewResponse)
    def get_school_overview(context: CurrentContext):
        _require_school_admin(context)
        directory = get_directory()
        institution = directory.get_institution(context.institution_id)
        roster = directory.roster(context.institution_id)
        students = directory.students(context.institution_id)
        staff = directory.staff(context.institution_id)
        by_class = {
            level: sum(1 for entry in roster if entry.class_level == level)
            for level in CLASS_LEVELS
        }

        return SchoolOverviewResponse(
            institution_id=institution.institution_id,
            name=institution.name,
            students=len(roster),
            teachers=sum(1 for item in staff if item.role == TEACHER),
            school_admins=sum(1 for item in staff if item.role == SCHOOL_ADMIN),
            pending_requests=sum(1 for item in students if item.status == PENDING),
            class_changes=sum(
                1
                for item in students
                if item.status == ACTIVE and item.requested_class_level
            ),
            students_by_class=by_class,
            unassigned_students=sum(1 for entry in roster if not entry.class_level),
            suspended_students=sum(1 for item in students if item.status == SUSPENDED),
        )

    @application.get("/api/v1/school/staff", response_model=list[StaffResponse])
    def list_staff(context: CurrentContext):
        _require_school_admin(context)
        return [
            vars_safe(item) for item in get_directory().staff(context.institution_id)
        ]

    @application.post(
        "/api/v1/school/staff/{membership_id}/classes",
        response_model=StaffResponse,
    )
    def set_staff_classes(
        membership_id: ResourceId,
        choice: TeacherClasses,
        context: CurrentContext,
    ):
        """Link a teacher to the classes they teach (school admins)."""

        _require_school_admin(context)
        directory = get_directory()
        membership = _directory_call(lambda: directory.get_membership(membership_id))

        if membership.institution_id != context.institution_id:
            raise HTTPException(status_code=404, detail="Not found")

        _directory_call(
            lambda: directory.set_teacher_classes(
                membership_id,
                choice.class_levels,
                set_by=context.account.account_id,
            )
        )

        return next(
            vars_safe(item)
            for item in directory.staff(context.institution_id)
            if item.membership_id == membership_id
        )

    def _student_of_this_school(context, membership_id: str) -> None:
        membership = _directory_call(
            lambda: get_directory().get_membership(membership_id)
        )

        if membership.institution_id != context.institution_id:
            raise HTTPException(status_code=404, detail="Not found")

    @application.post(
        "/api/v1/school/students/{membership_id}/suspend",
        response_model=MembershipResponse,
    )
    def suspend_student(membership_id: ResourceId, context: CurrentContext):
        """Suspend a student of the caller's school.

        School admins: any student. Teachers: students in classes they teach.
        The student keeps learning independently; nothing is deleted.
        """

        _student_of_this_school(context, membership_id)
        changed = _directory_call(
            lambda: get_directory().suspend_student(
                membership_id, suspended_by=context.account.account_id
            )
        )
        student_records.record(
            context.institution_id,
            context.account,
            audit_log.SUSPENDED_STUDENT,
            membership_id=membership_id,
        )

        return vars_safe(changed)

    @application.post(
        "/api/v1/school/students/{membership_id}/reinstate",
        response_model=MembershipResponse,
    )
    def reinstate_student(membership_id: ResourceId, context: CurrentContext):
        """Lift a suspension (only a school admin can lift an admin's)."""

        _student_of_this_school(context, membership_id)
        changed = _directory_call(
            lambda: get_directory().reinstate_student(
                membership_id, reinstated_by=context.account.account_id
            )
        )
        student_records.record(
            context.institution_id,
            context.account,
            audit_log.REINSTATED_STUDENT,
            membership_id=membership_id,
        )

        return vars_safe(changed)

    @application.get(
        "/api/v1/school/invite-codes",
        response_model=list[InviteCodeResponse],
    )
    def list_invite_codes(context: CurrentContext):
        """Codes that still work (school admins)."""

        _require_school_admin(context)
        return [
            vars_safe(item)
            for item in get_directory().invite_codes(context.institution_id)
        ]

    @application.post(
        "/api/v1/school/invite-codes/{code}/revoke",
        response_model=InviteCodeResponse,
    )
    def revoke_invite_code(code: ResourceId, context: CurrentContext):
        _require_school_admin(context)
        directory = get_directory()
        invite = _directory_call(lambda: directory.get_invite_code(code))

        if invite.institution_id != context.institution_id:
            raise HTTPException(status_code=404, detail="Not found")

        return vars_safe(
            _directory_call(
                lambda: directory.revoke_invite_code(
                    code, revoked_by=context.account.account_id
                )
            )
        )

    # Tinsel admin: every institution, counts only, never learning records.

    def _require_platform_admin(account) -> None:
        if not account.is_platform_admin:
            raise HTTPException(status_code=403, detail="Tinsel admins only")

    @application.get(
        "/api/v1/platform/institutions",
        response_model=list[InstitutionSummaryResponse],
    )
    def list_institution_summaries(account: CurrentAccount):
        _require_platform_admin(account)
        return [vars_safe(item) for item in get_directory().institution_summaries()]

    @application.post(
        "/api/v1/platform/institutions/{institution_id}/status",
        response_model=InstitutionResponse,
    )
    def change_institution_status(
        institution_id: ResourceId,
        change: InstitutionStatusChange,
        account: CurrentAccount,
    ):
        """Approve, suspend or reinstate a school (Tinsel admins)."""

        _require_platform_admin(account)
        directory = get_directory()
        institution = _directory_call(lambda: directory.get_institution(institution_id))

        if change.status == ACTIVE and institution.status == PENDING:
            updated = _directory_call(
                lambda: directory.approve_school(
                    institution_id, approved_by=account.account_id
                )
            )
        else:
            updated = _directory_call(
                lambda: directory.set_institution_status(institution_id, change.status)
            )

        return vars_safe(updated)

    @application.get(
        "/api/v1/platform/errors",
        response_model=list[ApiErrorResponse],
    )
    def recent_errors(
        account: CurrentAccount,
        limit: Annotated[int, Query(ge=1, le=200)] = 50,
    ):
        """Unexpected API errors, newest first (Tinsel admins)."""

        _require_platform_admin(account)
        return [asdict(item) for item in get_error_log().recent(limit)]

    application.include_router(curriculum_uploads.router)
    application.include_router(lesson_notes.router)
    application.include_router(content_worker.router)
    application.include_router(backups.router)
    application.include_router(question_reports.router)
    application.include_router(student_records.router)

    return application


def get_error_log() -> ErrorLog:
    """The error log, next to the platform directory."""

    try:
        folder = get_directory().path.parent
    except Exception:  # noqa: BLE001 - the directory may be what is broken
        # Fall back to the default data folder.
        folder = FilePath("data")

    return ErrorLog(folder / ERROR_LOG_FILE)


def vars_safe(obj):
    """Convert a dataclass instance into a dictionary."""

    return asdict(obj)


app = create_app()
