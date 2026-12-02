"""Manage the educational question bank."""

from .catalogue import ConceptCatalogue
from .questions import Question


class QuestionCatalogue:
    """Store and retrieve educational questions."""

    def __init__(self) -> None:
        self._questions: dict[str, Question] = {}

    def add(self, question: Question) -> None:
        """Add a question to the catalogue."""

        if question.question_id in self._questions:
            raise ValueError(f"Question already exists: {question.question_id}")

        self._questions[question.question_id] = question

    def get(self, question_id: str) -> Question:
        """Retrieve a question by its ID."""

        try:
            return self._questions[question_id]
        except KeyError:
            raise KeyError(f"Unknown question: {question_id}") from None

    def get_all(self) -> list[Question]:
        """Return all registered questions."""

        return list(self._questions.values())

    def get_by_concept(self, concept_id: str) -> list[Question]:
        """Return all questions associated with a concept."""

        return [
            question
            for question in self._questions.values()
            if question.concept_id == concept_id
        ]

    def get_by_difficulty(
        self,
        minimum: float = 0.0,
        maximum: float = 1.0,
    ) -> list[Question]:
        """Return questions within a difficulty range."""

        if not 0.0 <= minimum <= 1.0:
            raise ValueError("minimum must be between 0 and 1")

        if not 0.0 <= maximum <= 1.0:
            raise ValueError("maximum must be between 0 and 1")

        if minimum > maximum:
            raise ValueError("minimum cannot exceed maximum")

        return [
            question
            for question in self._questions.values()
            if minimum <= question.difficulty <= maximum
        ]

    def validate_concepts(
        self,
        concepts: ConceptCatalogue,
    ) -> None:
        """Ensure every question references an existing concept."""

        for question in self._questions.values():
            try:
                concepts.get(question.concept_id)
            except KeyError:
                raise ValueError(
                    f"Question '{question.question_id}' references "
                    f"unknown concept '{question.concept_id}'"
                ) from None

    def __len__(self) -> int:
        """Return the number of registered questions."""

        return len(self._questions)
