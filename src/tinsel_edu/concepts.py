"""Data structures for the educational concept catalogue."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Concept:
    """Represent one concept within a subject and topic."""

    concept_id: str
    name: str
    subject_id: str
    topic_id: str
    description: str = ""
    prerequisites: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Validate concept metadata."""

        for field_name in (
            "concept_id",
            "name",
            "subject_id",
            "topic_id",
        ):
            value = getattr(self, field_name)

            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        for prerequisite_id in self.prerequisites:
            if not prerequisite_id.strip():
                raise ValueError("Prerequisite IDs cannot be empty")

        if self.concept_id in self.prerequisites:
            raise ValueError("A concept cannot depend on itself")

        if len(self.prerequisites) != len(set(self.prerequisites)):
            raise ValueError("Prerequisites must be unique")
