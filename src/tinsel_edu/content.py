"""Data structures for teaching content: lessons and worked examples."""

from dataclasses import dataclass

LESSON = "lesson"
WORKED_EXAMPLE = "worked_example"
CONTENT_KINDS = (LESSON, WORKED_EXAMPLE)


@dataclass(frozen=True, slots=True)
class LearningContent:
    """Represent one piece of teaching content for a concept.

    A concept's lessons are shown before its worked examples. Within each kind,
    ``position`` sets the order, starting from 0.

    ``body`` is the Simplified explanation (every word explained, every step
    shown). ``regular_body`` is an optional shorter Regular explanation for
    learners who choose it; when it is empty, Regular shows ``body``.
    """

    content_id: str
    concept_id: str
    kind: str
    title: str
    body: str
    position: int = 0
    regular_body: str = ""

    def __post_init__(self) -> None:
        """Validate teaching content."""

        if not isinstance(self.regular_body, str):
            raise TypeError("regular_body must be a string")

        for field_name in (
            "content_id",
            "concept_id",
            "title",
            "body",
        ):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")

            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        if self.kind not in CONTENT_KINDS:
            raise ValueError(f"kind must be one of: {', '.join(CONTENT_KINDS)}")

        if isinstance(self.position, bool) or not isinstance(self.position, int):
            raise TypeError("position must be an integer")

        if self.position < 0:
            raise ValueError("position cannot be negative")


@dataclass(frozen=True, slots=True)
class ContentCompletion:
    """Record that a learner finished a lesson or worked example."""

    completion_id: str
    learner_id: str
    content_id: str
    timestamp: int

    def __post_init__(self) -> None:
        """Validate the completion record."""

        for field_name in ("completion_id", "learner_id", "content_id"):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")

            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        if isinstance(self.timestamp, bool) or not isinstance(self.timestamp, int):
            raise TypeError("timestamp must be an integer")

        if self.timestamp < 0:
            raise ValueError("timestamp cannot be negative")
