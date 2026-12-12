"""Shared API dependencies for Tinsel."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Header, HTTPException

from tinsel_api.auth import (
    DEVELOPMENT,
    AuthenticationError,
    DevelopmentVerifier,
    auth_mode,
    clerk_verifier,
)
from tinsel_edu.assessment_service import AssessmentService
from tinsel_edu.database import Database
from tinsel_edu.directory import (
    INDEPENDENT_INSTITUTION_ID,
    Account,
    Directory,
    Membership,
)
from tinsel_edu.learning_service import LearningService
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    ContentCompletionRepository,
    InteractionRepository,
    LearningContentRepository,
    QuestionRepository,
    QuestionTemplateRepository,
    ResponseRepository,
    SubjectRepository,
    TopicRepository,
)
from tinsel_edu.teaching import TeachingService


@lru_cache(maxsize=16)
def get_database(institution_id: str) -> Database:
    """Return an initialized database for an institution."""

    database = Database(institution_id)
    database.initialize()

    return database


def get_repositories(institution_id: str) -> dict:
    """Construct repositories for a specified institution."""

    database = get_database(institution_id)

    return {
        "database": database,
        "fields": AcademicFieldRepository(database),
        "subjects": SubjectRepository(database),
        "topics": TopicRepository(database),
        "concepts": ConceptRepository(database),
        "questions": QuestionRepository(database),
        "templates": QuestionTemplateRepository(database),
        "responses": ResponseRepository(database),
        "interactions": InteractionRepository(database),
        "content": LearningContentRepository(database),
        "completions": ContentCompletionRepository(database),
    }


def create_assessment_service(repositories: dict) -> AssessmentService:
    """Construct an assessment service for an institution."""

    database = repositories["database"]

    return AssessmentService(
        questions=repositories["questions"],
        responses=repositories["responses"],
        school_id=database.institution_id,
        interactions=repositories["interactions"],
        content=repositories["content"],
        completions=repositories["completions"],
        templates=repositories["templates"],
    )


@lru_cache(maxsize=1)
def get_directory() -> Directory:
    """Return the initialized platform directory."""

    directory = Directory()
    directory.initialize()

    return directory


def clear_caches() -> None:
    """Forget cached databases and the directory (tests, configuration changes)."""

    get_database.cache_clear()
    get_directory.cache_clear()


def get_current_account(
    authorization: Annotated[str | None, Header()] = None,
    x_tinsel_dev_user: Annotated[str | None, Header()] = None,
) -> Account:
    """Identify the caller and return their Tinsel account (401 if unknown)."""

    try:
        development = auth_mode() == DEVELOPMENT

        if development:
            identity = DevelopmentVerifier().verify(x_tinsel_dev_user)
        else:
            identity = clerk_verifier().verify(authorization)

    except AuthenticationError as exc:
        raise HTTPException(
            status_code=401,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    return get_directory().sign_in(
        provider=identity.provider,
        subject=identity.subject,
        display_name=identity.display_name,
        email=identity.email,
        # In development mode the account ID is the name in the header, so
        # local tools and tests can predict learner IDs.
        account_id=identity.subject if development else None,
    )


@dataclass(frozen=True)
class RequestContext:
    """Who is calling, and which institution and role they act as."""

    account: Account
    membership: Membership

    @property
    def institution_id(self) -> str:
        return self.membership.institution_id


def get_request_context(
    account: Annotated[Account, Depends(get_current_account)],
    x_tinsel_institution: Annotated[str | None, Header()] = None,
) -> RequestContext:
    """Resolve the institution from the caller's own active membership.

    The client may say which of its institutions it is acting for
    (``X-Tinsel-Institution``, default Tinsel Independent), but the choice only
    counts if the directory holds an active membership for it. A client can
    never reach an institution by naming it.
    """

    institution_id = (x_tinsel_institution or INDEPENDENT_INSTITUTION_ID).strip()
    membership = get_directory().active_membership(account.account_id, institution_id)

    if membership is None:
        raise HTTPException(
            status_code=403,
            detail="You are not an active member of this institution",
        )

    return RequestContext(account=account, membership=membership)


CurrentAccount = Annotated[Account, Depends(get_current_account)]
CurrentContext = Annotated[RequestContext, Depends(get_request_context)]


def get_request_repositories(
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> dict:
    """Provide repositories scoped to the caller's institution."""

    return get_repositories(context.institution_id)


def get_request_assessment_service(
    repositories: Annotated[dict, Depends(get_request_repositories)],
) -> AssessmentService:
    """Provide an institution-scoped assessment service."""

    return create_assessment_service(repositories)


def get_request_learning_service(
    repositories: Annotated[dict, Depends(get_request_repositories)],
    assessment: Annotated[
        AssessmentService,
        Depends(get_request_assessment_service),
    ],
) -> LearningService:
    """Provide an institution-scoped learning service."""

    return LearningService(
        assessment=assessment,
        concepts=repositories["concepts"],
        content=repositories["content"],
        completions=repositories["completions"],
    )


def get_request_teaching_service(
    repositories: Annotated[dict, Depends(get_request_repositories)],
    assessment: Annotated[
        AssessmentService,
        Depends(get_request_assessment_service),
    ],
) -> TeachingService:
    """Provide class and student summaries for the caller's institution."""

    return TeachingService(
        assessment=assessment,
        concepts=repositories["concepts"],
        subjects=repositories["subjects"],
        topics=repositories["topics"],
    )
