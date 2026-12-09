"""Represent academic fields, subjects, and curriculum topics."""

from dataclasses import dataclass, field

from .class_levels import CLASS_LEVELS


@dataclass(frozen=True, slots=True)
class AcademicField:
    """Represent a broad area of education."""

    field_id: str
    name: str
    description: str = ""

    def __post_init__(self) -> None:
        """Validate academic field information."""

        if not self.field_id.strip():
            raise ValueError("field_id cannot be empty")

        if not self.name.strip():
            raise ValueError("name cannot be empty")


@dataclass(frozen=True, slots=True)
class Subject:
    """Represent an academic subject."""

    subject_id: str
    name: str
    field_id: str
    description: str = ""
    # The school class this subject is taught in (CLASS_LEVELS), or "" when
    # the subject is not tied to one class.
    class_level: str = ""

    def __post_init__(self) -> None:
        """Validate subject information."""

        if not self.subject_id.strip():
            raise ValueError("subject_id cannot be empty")

        if not self.name.strip():
            raise ValueError("name cannot be empty")

        if not self.field_id.strip():
            raise ValueError("field_id cannot be empty")

        if self.class_level and self.class_level not in CLASS_LEVELS:
            raise ValueError(f"Unknown class level: {self.class_level}")


@dataclass(frozen=True, slots=True)
class Topic:
    """Represent a topic or subtopic in a subject."""

    topic_id: str
    name: str
    subject_id: str
    parent_topic_id: str | None = None
    description: str = ""
    # Teaching order within the curriculum (0 = unordered, sorted by name).
    # Not part of a topic's identity, so it is left out of comparisons.
    position: int = field(default=0, compare=False)

    def __post_init__(self) -> None:
        """Validate topic information."""

        if not self.topic_id.strip():
            raise ValueError("topic_id cannot be empty")

        if not self.name.strip():
            raise ValueError("name cannot be empty")

        if not self.subject_id.strip():
            raise ValueError("subject_id cannot be empty")

        if self.parent_topic_id == self.topic_id:
            raise ValueError("A topic cannot be its own parent")

        if not isinstance(self.position, int) or self.position < 0:
            raise ValueError("position must be a non-negative integer")
