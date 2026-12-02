"""Data structures for learner interactions in tinselFL Edu."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Interaction:
    """Represent one learner's attempt at an educational question."""

    learner_id: str
    school_id: str
    concept_id: str
    question_id: str
    difficulty: float
    correct: bool
    timestamp: int

    def __post_init__(self) -> None:
        """Reject invalid interaction records.

        Wrong types raise ``TypeError``; invalid values raise ``ValueError``.
        """

        for field_name in (
            "learner_id",
            "school_id",
            "concept_id",
            "question_id",
        ):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")

            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        if not isinstance(self.correct, bool):
            raise TypeError("correct must be a bool")

        if isinstance(self.difficulty, bool) or not isinstance(
            self.difficulty, (int, float)
        ):
            raise TypeError("difficulty must be a number")

        if isinstance(self.timestamp, bool) or not isinstance(self.timestamp, int):
            raise TypeError("timestamp must be an integer")

        if not 0.0 <= self.difficulty <= 1.0:
            raise ValueError("difficulty must be between 0 and 1")

        if self.timestamp < 0:
            raise ValueError("timestamp cannot be negative")
