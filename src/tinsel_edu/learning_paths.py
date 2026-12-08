"""Learning paths: the order of lessons, worked examples and questions.

A learner chooses a path for a concept. Paths are plain data, so the order of
stages can change, or new paths can be added, without changing the selection
logic in ``next_step``.
"""

from dataclasses import dataclass

LESSONS_FIRST = "lessons_first"
EVALUATION_FIRST = "evaluation_first"

# Stage names.
DIAGNOSTIC = "diagnostic"
LESSON_STAGE = "lesson"
EXAMPLES_STAGE = "worked_examples"
QUESTIONS_STAGE = "questions"

LEARNING_PATHS: dict[str, tuple[str, ...]] = {
    LESSONS_FIRST: (LESSON_STAGE, EXAMPLES_STAGE, QUESTIONS_STAGE),
    EVALUATION_FIRST: (DIAGNOSTIC, LESSON_STAGE, EXAMPLES_STAGE, QUESTIONS_STAGE),
}

# Questions answered on a concept before its lesson, on the evaluation-first path.
DIAGNOSTIC_QUESTION_COUNT = 2

# Activity types returned by ``next_step``.
ACTIVITY_LESSON = "lesson"
ACTIVITY_WORKED_EXAMPLE = "worked_example"
ACTIVITY_QUESTION = "question"
ACTIVITY_REVIEW_EXAMPLE = "review_worked_example"
ACTIVITY_NONE = "none"


@dataclass(frozen=True)
class ConceptState:
    """What a learner has done on one concept, as ``next_step`` needs it."""

    lessons_remaining: int
    examples_remaining: int
    examples_total: int
    diagnostic_answered: int
    question_available: bool


def next_step(path: str, state: ConceptState) -> str:
    """Return the next activity type for a concept on a learning path.

    Stages run in the path's order; a stage is skipped once it is done or when
    it has nothing to offer. When every stage is done and no question is open,
    the learner reviews the concept's worked examples, which reopens its
    questions.
    """

    if path not in LEARNING_PATHS:
        raise ValueError(f"Unknown learning path: {path}")

    stage_activity = {
        DIAGNOSTIC: (
            ACTIVITY_QUESTION
            if state.lessons_remaining > 0
            and state.diagnostic_answered < DIAGNOSTIC_QUESTION_COUNT
            and state.question_available
            else None
        ),
        LESSON_STAGE: ACTIVITY_LESSON if state.lessons_remaining > 0 else None,
        EXAMPLES_STAGE: (
            ACTIVITY_WORKED_EXAMPLE if state.examples_remaining > 0 else None
        ),
        QUESTIONS_STAGE: ACTIVITY_QUESTION if state.question_available else None,
    }

    for stage in LEARNING_PATHS[path]:
        activity = stage_activity[stage]

        if activity is not None:
            return activity

    if state.examples_total > 0:
        return ACTIVITY_REVIEW_EXAMPLE

    return ACTIVITY_NONE
