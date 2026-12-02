"""Manage academic fields, subjects, and curriculum topics."""

from .curriculum import AcademicField, Subject, Topic


class CurriculumCatalogue:
    """Store and retrieve curriculum information."""

    def __init__(self) -> None:
        self._fields: dict[str, AcademicField] = {}
        self._subjects: dict[str, Subject] = {}
        self._topics: dict[str, Topic] = {}

    def add_field(self, field: AcademicField) -> None:
        """Register an academic field."""

        if field.field_id in self._fields:
            raise ValueError(f"Academic field already exists: {field.field_id}")

        self._fields[field.field_id] = field

    def get_field(self, field_id: str) -> AcademicField:
        """Retrieve an academic field."""

        try:
            return self._fields[field_id]
        except KeyError:
            raise KeyError(f"Unknown academic field: {field_id}") from None

    def get_all_fields(self) -> list[AcademicField]:
        """Return all registered academic fields."""

        return list(self._fields.values())

    def add_subject(self, subject: Subject) -> None:
        """Register a subject under an existing academic field."""

        if subject.subject_id in self._subjects:
            raise ValueError(f"Subject already exists: {subject.subject_id}")

        if subject.field_id not in self._fields:
            raise ValueError(f"Unknown academic field: {subject.field_id}")

        self._subjects[subject.subject_id] = subject

    def get_subject(self, subject_id: str) -> Subject:
        """Retrieve a subject."""

        try:
            return self._subjects[subject_id]
        except KeyError:
            raise KeyError(f"Unknown subject: {subject_id}") from None

    def get_all_subjects(self) -> list[Subject]:
        """Return all registered subjects."""

        return list(self._subjects.values())

    def get_subjects_by_field(
        self,
        field_id: str,
    ) -> list[Subject]:
        """Return all subjects belonging to an academic field."""

        if field_id not in self._fields:
            raise KeyError(f"Unknown academic field: {field_id}")

        return [
            subject
            for subject in self._subjects.values()
            if subject.field_id == field_id
        ]

    def add_topic(self, topic: Topic) -> None:
        """Register a topic or subtopic."""

        if topic.topic_id in self._topics:
            raise ValueError(f"Topic already exists: {topic.topic_id}")

        if topic.subject_id not in self._subjects:
            raise ValueError(f"Unknown subject: {topic.subject_id}")

        if topic.parent_topic_id is not None:
            parent = self._topics.get(topic.parent_topic_id)

            if parent is None:
                raise ValueError(f"Unknown parent topic: {topic.parent_topic_id}")

            if parent.subject_id != topic.subject_id:
                raise ValueError("Parent topic must belong to the same subject")

        self._topics[topic.topic_id] = topic

    def get_topic(self, topic_id: str) -> Topic:
        """Retrieve a topic."""

        try:
            return self._topics[topic_id]
        except KeyError:
            raise KeyError(f"Unknown topic: {topic_id}") from None

    def get_all_topics(self) -> list[Topic]:
        """Return all registered topics."""

        return list(self._topics.values())

    def get_topics_by_subject(
        self,
        subject_id: str,
    ) -> list[Topic]:
        """Return all topics belonging to a subject."""

        if subject_id not in self._subjects:
            raise KeyError(f"Unknown subject: {subject_id}")

        return [
            topic for topic in self._topics.values() if topic.subject_id == subject_id
        ]

    def get_subtopics(self, parent_topic_id: str) -> list[Topic]:
        """Return direct children of a topic."""

        if parent_topic_id not in self._topics:
            raise KeyError(f"Unknown topic: {parent_topic_id}")

        return [
            topic
            for topic in self._topics.values()
            if topic.parent_topic_id == parent_topic_id
        ]

    def get_topic_tree(self, topic_id: str) -> list[Topic]:
        """Return a topic and all its descendants."""

        if topic_id not in self._topics:
            raise KeyError(f"Unknown topic: {topic_id}")

        descendants = []

        def collect_children(parent_id: str) -> None:
            children = self.get_subtopics(parent_id)

            for child in children:
                descendants.append(child)
                collect_children(child.topic_id)

        collect_children(topic_id)

        return [self._topics[topic_id], *descendants]

    def validate_curriculum(self) -> None:
        """Validate relationships across the entire curriculum."""

        for subject in self._subjects.values():
            if subject.field_id not in self._fields:
                raise ValueError(f"Unknown academic field: {subject.field_id}")

        for topic in self._topics.values():
            if topic.subject_id not in self._subjects:
                raise ValueError(f"Unknown subject: {topic.subject_id}")

            if topic.parent_topic_id is not None:
                parent = self._topics.get(topic.parent_topic_id)

                if parent is None:
                    raise ValueError(f"Unknown parent topic: {topic.parent_topic_id}")

                if parent.subject_id != topic.subject_id:
                    raise ValueError("Parent topic must belong to the same subject")

        visited = set()
        active = set()

        def visit(topic_id: str) -> None:
            if topic_id in active:
                raise ValueError(f"Circular topic hierarchy detected: {topic_id}")

            if topic_id in visited:
                return

            active.add(topic_id)

            topic = self._topics[topic_id]

            if topic.parent_topic_id is not None:
                visit(topic.parent_topic_id)

            active.remove(topic_id)
            visited.add(topic_id)

        for topic_id in self._topics:
            visit(topic_id)
