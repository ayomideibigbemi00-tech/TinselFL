"""Learning paths: the order of lessons, worked examples and questions.

A learner chooses a path for a concept. Paths are plain data, so the order of
stages can change, or new paths can be added, without changing the selection
logic in ``next_step``.
"""

from dataclasses import dataclass

LESSONS_FIRST = "lessons_first"
EVALUATION_FIRST = "evaluation_first"

# Stage names.
EVALUATION = "evaluation"
LESSON_STAGE = "lesson"
EXAMPLES_STAGE = "worked_examples"
QUESTIONS_STAGE = "questions"

LEARNING_PATHS: dict[str, tuple[str, ...]] = {
    LESSONS_FIRST: (LESSON_STAGE, EXAMPLES_STAGE, QUESTIONS_STAGE),
    EVALUATION_FIRST: (EVALUATION, LESSON_STAGE, EXAMPLES_STAGE, QUESTIONS_STAGE),
}

# Questions in the evaluation that opens the evaluation-first path: a learner's
# first answers on a concept, whenever they were given. They run from the
# concept's easiest question to its hardest.
EVALUATION_QUESTION_COUNT = 10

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
    question_available: bool
    evaluation_answered: int = 0
    evaluation_missed: bool = False


def next_step(path: str, state: ConceptState) -> str:
    """Return the next activity type for a concept on a learning path.

    Stages run in the path's order; a stage is skipped once it is done or when
    it has nothing to offer. When every stage is done and no question is open,
    the learner reviews the concept's worked examples, which reopens its
    questions.

    On the evaluation-first path the learner first answers
    ``EVALUATION_QUESTION_COUNT`` questions (fewer if the concept runs out).
    The lesson and worked examples follow only if they missed one; a learner
    who got every evaluation question right goes on practising questions.
    """

    if path not in LEARNING_PATHS:
        raise ValueError(f"Unknown learning path: {path}")

    evaluating = path == EVALUATION_FIRST
    in_evaluation = (
        evaluating
        and state.evaluation_answered < EVALUATION_QUESTION_COUNT
        and state.question_available
    )
    # After an evaluation with no mistakes there is nothing to learn first.
    teach = not (
        evaluating and state.evaluation_answered > 0 and not state.evaluation_missed
    )
    stage_activity = {
        EVALUATION: ACTIVITY_QUESTION if in_evaluation else None,
        LESSON_STAGE: (
            ACTIVITY_LESSON if teach and state.lessons_remaining > 0 else None
        ),
        EXAMPLES_STAGE: (
            ACTIVITY_WORKED_EXAMPLE if teach and state.examples_remaining > 0 else None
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
