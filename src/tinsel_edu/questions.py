"""Data structures for educational questions."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Question:
    """Represent a question linked to an educational concept."""

    question_id: str
    concept_id: str
    prompt: str
    difficulty: float
    question_type: str = "multiple_choice"
    options: tuple[str, ...] = ()
    correct_answer: str = ""
    # How to get the answer, step by step, shown only after the learner has
    # answered. ``working_regular`` is the shorter Regular-level text, or ""
    # when it is the same.
    working: str = ""
    working_regular: str = ""
    # Set when the question was made from a question template (see
    # ``question_templates``): its numbers were chosen for one learner.
    template_id: str = ""

    def __post_init__(self) -> None:
        """Validate question information."""

        for field_name in (
            "question_id",
            "concept_id",
            "prompt",
        ):
            value = getattr(self, field_name)

            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        if not 0.0 <= self.difficulty <= 1.0:
            raise ValueError("difficulty must be between 0 and 1")

        if self.question_type not in {
            "multiple_choice",
            "short_answer",
            "true_false",
        }:
            raise ValueError("Unsupported question type")

        if self.question_type == "multiple_choice":
            if len(self.options) < 2:
                raise ValueError("Multiple-choice questions need at least two options")

            if not self.correct_answer:
                raise ValueError("Multiple-choice questions need a correct answer")

            if self.correct_answer not in self.options:
                raise ValueError("Correct answer must be one of the available options")

        if self.question_type == "true_false" and self.correct_answer not in {
            "True",
            "False",
        }:
            raise ValueError(
                "True/false questions need 'True' or 'False' as the answer"
            )
