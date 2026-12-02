"""Data structures for learner responses."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LearnerResponse:
    """Represent a learner's response to an educational question."""

    response_id: str
    learner_id: str
    question_id: str
    submitted_answer: str
    is_correct: bool
    timestamp: int

    def __post_init__(self) -> None:
        """Validate learner response information."""

        for field_name in (
            "response_id",
            "learner_id",
            "question_id",
            "submitted_answer",
        ):
            value = getattr(self, field_name)

            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        if self.timestamp < 0:
            raise ValueError("timestamp cannot be negative")
