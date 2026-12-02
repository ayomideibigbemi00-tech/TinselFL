"""Manage the educational concept catalogue."""

from .concepts import Concept


class ConceptCatalogue:
    """Store and retrieve educational concepts."""

    def __init__(self) -> None:
        self._concepts: dict[str, Concept] = {}

    def add(self, concept: Concept) -> None:
        """Add a concept to the catalogue."""

        if concept.concept_id in self._concepts:
            raise ValueError(f"Concept already exists: {concept.concept_id}")

        self._concepts[concept.concept_id] = concept

    def get(self, concept_id: str) -> Concept:
        """Retrieve a concept by its ID."""

        try:
            return self._concepts[concept_id]
        except KeyError:
            raise KeyError(f"Unknown concept: {concept_id}") from None

    def get_all(self) -> list[Concept]:
        """Return all registered concepts."""

        return list(self._concepts.values())

    def validate_prerequisites(self) -> None:
        """Validate prerequisite references and detect circular dependencies."""

        for concept in self._concepts.values():
            for prerequisite in concept.prerequisites:
                if prerequisite not in self._concepts:
                    raise ValueError(
                        f"Unknown prerequisite '{prerequisite}' "
                        f"for concept '{concept.concept_id}'"
                    )

        visited = set()
        active = set()

        def visit(concept_id: str) -> None:
            if concept_id in active:
                raise ValueError(
                    f"Circular prerequisite dependency detected: {concept_id}"
                )

            if concept_id in visited:
                return

            active.add(concept_id)

            concept = self._concepts[concept_id]

            for prerequisite in concept.prerequisites:
                visit(prerequisite)

            active.remove(concept_id)
            visited.add(concept_id)

        for concept_id in self._concepts:
            visit(concept_id)

    def __len__(self) -> int:
        """Return the number of registered concepts."""

        return len(self._concepts)
