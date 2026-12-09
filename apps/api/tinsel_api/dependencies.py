"""Shared API dependencies for Tinsel."""

import os
from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from tinsel_edu.assessment_service import AssessmentService
from tinsel_edu.database import Database
from tinsel_edu.learning_service import LearningService
from tinsel_edu.repositories import (
    AcademicFieldRepository,
    ConceptRepository,
    ContentCompletionRepository,
    InteractionRepository,
    LearningContentRepository,
    QuestionRepository,
    ResponseRepository,
    SubjectRepository,
    TopicRepository,
)


def get_institution_id() -> str:
    """Resolve the configured development institution.

    This is temporary. In the authenticated version, this dependency
    will resolve the institution from the current user's membership.
    """

    institution_id = os.getenv("TINSEL_INSTITUTION_ID", "tinsel_demo")

    if not institution_id.strip():
        raise ValueError("TINSEL_INSTITUTION_ID cannot be empty")

    return institution_id


@lru_cache(maxsize=16)
def get_database(institution_id: str) -> Database:
    """Return an initialized database for an institution."""

    database = Database(institution_id)
    database.initialize()

    return database


def get_repositories(institution_id: str | None = None) -> dict:
    """Construct repositories for a specified institution."""

    resolved_institution_id = (
        institution_id if institution_id is not None else get_institution_id()
    )

    database = get_database(resolved_institution_id)

    return {
        "database": database,
        "fields": AcademicFieldRepository(database),
        "subjects": SubjectRepository(database),
        "topics": TopicRepository(database),
        "concepts": ConceptRepository(database),
        "questions": QuestionRepository(database),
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
    )


def get_request_repositories(
    institution_id: Annotated[str, Depends(get_institution_id)],
) -> dict:
    """Provide repositories scoped to the institution for this request."""

    return get_repositories(institution_id)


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
