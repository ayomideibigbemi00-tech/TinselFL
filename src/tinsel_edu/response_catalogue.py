"""Manage recorded learner responses."""

from .grader import grade_response
from .questions import Question
from .responses import LearnerResponse


class ResponseCatalogue:
    """Store, retrieve, and grade learner responses."""

    def __init__(self) -> None:
        self._responses: dict[str, LearnerResponse] = {}

    def add(self, response: LearnerResponse) -> None:
        """Record an existing learner response."""

        if response.response_id in self._responses:
            raise ValueError(f"Response already exists: {response.response_id}")

        self._responses[response.response_id] = response

    def submit_answer(
        self,
        question: Question,
        response_id: str,
        learner_id: str,
        submitted_answer: str,
        timestamp: int,
    ) -> LearnerResponse:
        """Grade an answer and store the resulting response."""

        if response_id in self._responses:
            raise ValueError(f"Response already exists: {response_id}")

        response = grade_response(
            question=question,
            response_id=response_id,
            learner_id=learner_id,
            submitted_answer=submitted_answer,
            timestamp=timestamp,
        )

        self.add(response)

        return response

    def get(self, response_id: str) -> LearnerResponse:
        """Retrieve a response by its ID."""

        try:
            return self._responses[response_id]
        except KeyError:
            raise KeyError(f"Unknown response: {response_id}") from None

    def get_all(self) -> list[LearnerResponse]:
        """Return all recorded responses."""

        return list(self._responses.values())

    def get_by_learner(
        self,
        learner_id: str,
    ) -> list[LearnerResponse]:
        """Return all responses submitted by a learner."""

        return [
            response
            for response in self._responses.values()
            if response.learner_id == learner_id
        ]

    def get_by_question(
        self,
        question_id: str,
    ) -> list[LearnerResponse]:
        """Return all responses associated with a question."""

        return [
            response
            for response in self._responses.values()
            if response.question_id == question_id
        ]

    def __len__(self) -> int:
        """Return the number of recorded responses."""

        return len(self._responses)
