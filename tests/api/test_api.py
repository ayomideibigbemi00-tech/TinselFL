"""Tests for the Tinsel API."""

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.concepts import Concept
from tinsel_edu.curriculum import AcademicField, Subject, Topic
from tinsel_edu.questions import Question


@pytest.fixture
def learner_api(sign_in):
    """Create a signed-in API client with a populated institution database."""

    signed_in = sign_in("learner_api_test", "student_1")

    repositories = signed_in.repositories

    repositories["fields"].add(
        AcademicField(
            field_id="science",
            name="Science",
        )
    )

    repositories["subjects"].add(
        Subject(
            subject_id="biology",
            name="Biology",
            field_id="science",
        )
    )

    repositories["topics"].add(
        Topic(
            topic_id="cells",
            name="Cells",
            subject_id="biology",
        )
    )

    repositories["concepts"].add(
        Concept(
            concept_id="cell_structure",
            name="Cell Structure",
            subject_id="biology",
            topic_id="cells",
        )
    )

    repositories["questions"].add(
        Question(
            question_id="cell_question_1",
            concept_id="cell_structure",
            prompt="Which organelle contains genetic material?",
            difficulty=0.3,
            question_type="multiple_choice",
            options=("Nucleus", "Ribosome", "Cell membrane"),
            correct_answer="Nucleus",
        )
    )

    repositories["questions"].add(
        Question(
            question_id="cell_question_2",
            concept_id="cell_structure",
            prompt="Which organelle produces energy?",
            difficulty=0.6,
            question_type="multiple_choice",
            options=("Mitochondrion", "Vacuole", "Cell wall"),
            correct_answer="Mitochondrion",
        )
    )

    with TestClient(create_app(), headers=signed_in.headers) as client:
        yield client, repositories


def test_health_endpoint():
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "tinsel-api",
    }


def test_fields_endpoint(sign_in):
    signed_in = sign_in("api_test", "student_1")
    client = TestClient(create_app(), headers=signed_in.headers)

    response = client.get("/api/v1/fields")

    assert response.status_code == 200
    assert response.json() == []


def test_missing_subject_returns_404(sign_in):
    signed_in = sign_in("api_test", "student_1")
    client = TestClient(create_app(), headers=signed_in.headers)

    response = client.get("/api/v1/subjects/missing/topics")

    assert response.status_code == 404
    assert response.json()["detail"] == "Subject not found"


def test_api_isolates_data_between_institutions(sign_in):
    school_a = sign_in("school_a", "student_1")
    school_b = sign_in("school_b", "student_1")

    with school_a.repositories["database"].connect() as connection:
        connection.execute(
            """
            INSERT INTO academic_fields (field_id, name)
            VALUES (?, ?)
            """,
            ("science", "Science"),
        )

    with TestClient(create_app()) as client:
        school_a_response = client.get("/api/v1/fields", headers=school_a.headers)

        assert school_a_response.status_code == 200
        assert len(school_a_response.json()) == 1
        assert school_a_response.json()[0]["field_id"] == "science"

        school_b_response = client.get("/api/v1/fields", headers=school_b.headers)

        assert school_b_response.status_code == 200
        assert school_b_response.json() == []


def test_request_repositories_use_resolved_institution(sign_in):
    from tinsel_api import dependencies

    signed_in = sign_in("school_a", "student_1")
    account = dependencies.get_directory().get_account("student_1")
    context = dependencies.get_request_context(account, "school_a")

    repositories = dependencies.get_request_repositories(context)

    assert context.institution_id == "school_a"
    assert repositories["database"].database_path.name == "school_a.db"
    assert signed_in.repositories["database"].database_path.name == "school_a.db"


def test_assessment_service_uses_institution_scoped_repositories(sign_in):
    from tinsel_api import dependencies

    repositories = sign_in("school_a", "student_1").repositories
    service = dependencies.create_assessment_service(repositories)

    assert service.school_id == "school_a"
    assert (
        service.questions.database.database_path
        == service.responses.database.database_path
        == service.interactions.database.database_path
    )


def test_learner_progress_endpoint(learner_api):
    client, _ = learner_api

    response = client.get("/api/v1/learners/student_1/progress")

    assert response.status_code == 200
    assert isinstance(response.json(), dict)


def test_learner_recommendations_endpoint(learner_api):
    client, _ = learner_api

    response = client.get("/api/v1/learners/student_1/recommendations")

    assert response.status_code == 200
    assert response.json()["learner_id"] == "student_1"
    assert response.json()["recommended_concept"] == "cell_structure"


def test_learner_next_question_endpoint(learner_api):
    client, _ = learner_api

    response = client.get("/api/v1/learners/student_1/next-question")

    assert response.status_code == 200

    data = response.json()

    assert data["learner_id"] == "student_1"
    assert data["recommendation"]["recommended_concept"] == "cell_structure"
    assert data["question"]["question_id"] in {
        "cell_question_1",
        "cell_question_2",
    }


def test_next_question_never_exposes_correct_answer(learner_api):
    client, _ = learner_api

    response = client.get("/api/v1/learners/student_1/next-question")

    assert response.status_code == 200

    question = response.json()["question"]

    assert "correct_answer" not in question
    assert "Nucleus" not in question.values()


def test_submit_correct_answer_persists_response_and_interaction(
    learner_api,
):
    client, repositories = learner_api

    response = client.post(
        "/api/v1/learners/student_1/answers",
        json={
            "question_id": "cell_question_1",
            "submitted_answer": "Nucleus",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["learner_id"] == "student_1"
    assert data["question_id"] == "cell_question_1"
    assert data["submitted_answer"] == "Nucleus"
    assert data["is_correct"] is True
    assert data["response_id"]

    stored_responses = repositories["responses"].get_by_learner("student_1")
    stored_interactions = repositories["interactions"].get_by_learner("student_1")

    assert len(stored_responses) == 1
    assert stored_responses[0].response_id == data["response_id"]
    assert stored_responses[0].is_correct is True

    assert len(stored_interactions) == 1
    assert stored_interactions[0].question_id == "cell_question_1"
    assert stored_interactions[0].correct is True


def test_submit_incorrect_answer_is_graded(learner_api):
    client, repositories = learner_api

    response = client.post(
        "/api/v1/learners/student_1/answers",
        json={
            "question_id": "cell_question_1",
            "submitted_answer": "Ribosome",
        },
    )

    assert response.status_code == 200
    assert response.json()["is_correct"] is False

    stored_responses = repositories["responses"].get_by_learner("student_1")

    assert len(stored_responses) == 1
    assert stored_responses[0].is_correct is False


def test_answering_question_removes_it_from_next_question_selection(
    learner_api,
):
    client, _ = learner_api

    submission = client.post(
        "/api/v1/learners/student_1/answers",
        json={
            "question_id": "cell_question_1",
            "submitted_answer": "Nucleus",
        },
    )

    assert submission.status_code == 200

    next_question = client.get("/api/v1/learners/student_1/next-question")

    assert next_question.status_code == 200
    assert next_question.json()["question"]["question_id"] == "cell_question_2"


def test_submitting_unknown_question_returns_404(learner_api):
    client, _ = learner_api

    response = client.post(
        "/api/v1/learners/student_1/answers",
        json={
            "question_id": "missing_question",
            "submitted_answer": "Anything",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Question not found"


def test_submitting_empty_answer_returns_422(learner_api):
    client, _ = learner_api

    response = client.post(
        "/api/v1/learners/student_1/answers",
        json={
            "question_id": "cell_question_1",
            "submitted_answer": "",
        },
    )

    assert response.status_code == 422


def test_next_question_blocks_unmastered_prerequisite(learner_api):
    client, repositories = learner_api

    repositories["concepts"].add(
        Concept(
            concept_id="cell_function",
            name="Cell Function",
            subject_id="biology",
            topic_id="cells",
            prerequisites=("cell_structure",),
        )
    )

    repositories["questions"].add(
        Question(
            question_id="cell_function_question",
            concept_id="cell_function",
            prompt="What is the primary function of the mitochondrion?",
            difficulty=0.5,
            question_type="multiple_choice",
            options=("Energy production", "Protein synthesis"),
            correct_answer="Energy production",
        )
    )

    # Answer both prerequisite questions incorrectly.
    for question_id in ("cell_question_1", "cell_question_2"):
        response = client.post(
            "/api/v1/learners/student_1/answers",
            json={
                "question_id": question_id,
                "submitted_answer": "Incorrect",
            },
        )
        assert response.status_code == 200

    response = client.get("/api/v1/learners/student_1/next-question")

    assert response.status_code == 409
    assert "prerequisite" in response.json()["detail"].lower()


def test_next_question_allows_mastered_prerequisite(learner_api):
    client, repositories = learner_api

    repositories["concepts"].add(
        Concept(
            concept_id="cell_function",
            name="Cell Function",
            subject_id="biology",
            topic_id="cells",
            prerequisites=("cell_structure",),
        )
    )

    repositories["questions"].add(
        Question(
            question_id="cell_function_question",
            concept_id="cell_function",
            prompt="What is the primary function of the mitochondrion?",
            difficulty=0.5,
            question_type="multiple_choice",
            options=("Energy production", "Protein synthesis"),
            correct_answer="Energy production",
        )
    )

    # Two correct answers produce sufficient prerequisite mastery.
    for question_id, answer in (
        ("cell_question_1", "Nucleus"),
        ("cell_question_2", "Mitochondrion"),
    ):
        response = client.post(
            "/api/v1/learners/student_1/answers",
            json={
                "question_id": question_id,
                "submitted_answer": answer,
            },
        )
        assert response.status_code == 200

    response = client.get("/api/v1/learners/student_1/next-question")

    assert response.status_code == 200

    data = response.json()

    assert data["recommendation"]["recommended_concept"] == "cell_function"
    assert data["question"]["question_id"] == "cell_function_question"


def test_next_question_returns_conflict_when_question_bank_is_exhausted(
    learner_api,
):
    client, _ = learner_api

    for question_id, answer in (
        ("cell_question_1", "Nucleus"),
        ("cell_question_2", "Mitochondrion"),
    ):
        response = client.post(
            "/api/v1/learners/student_1/answers",
            json={
                "question_id": question_id,
                "submitted_answer": answer,
            },
        )
        assert response.status_code == 200

    response = client.get("/api/v1/learners/student_1/next-question")

    assert response.status_code == 409
    assert response.json()["detail"] == "No concepts have available questions"


def test_readiness_endpoint_reports_database_available(api_environment):
    client = TestClient(create_app())
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "service": "tinsel-api",
    }


def test_readiness_endpoint_reports_directory_unavailable(
    api_environment,
    monkeypatch,
):
    from tinsel_api import dependencies

    client = TestClient(create_app())

    def unavailable():
        raise OSError("disk gone")

    monkeypatch.setattr(dependencies.get_directory(), "connect", unavailable)
    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["detail"] == "The platform directory is unavailable"


def test_whitespace_only_learner_id_returns_422(learner_api):
    client, _ = learner_api

    response = client.get("/api/v1/learners/%20%20/progress")

    assert response.status_code == 422
    assert response.json()["detail"] == "learner_id cannot be empty"


def test_learner_id_longer_than_limit_returns_422(learner_api):
    client, _ = learner_api

    response = client.get(f"/api/v1/learners/{'a' * 129}/progress")

    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"question_id": "   ", "submitted_answer": "Nucleus"},
        {"question_id": "cell_question_1", "submitted_answer": "   "},
        {
            "question_id": "cell_question_1",
            "submitted_answer": "Nucleus",
            "unexpected": "not accepted",
        },
    ],
)
def test_answer_submission_rejects_invalid_payloads(learner_api, payload):
    client, _ = learner_api

    response = client.post(
        "/api/v1/learners/student_1/answers",
        json=payload,
    )

    assert response.status_code == 422


def test_performance_trend_endpoint_returns_insufficient_data(learner_api):
    client, _ = learner_api

    response = client.get("/api/v1/learners/student_1/performance-trend")

    assert response.status_code == 200
    assert response.json() == {
        "learner_id": "student_1",
        "trend": "insufficient_data",
        "previous_accuracy": None,
        "recent_accuracy": None,
        "change": None,
        "previous_attempts": 0,
        "recent_attempts": 0,
    }


def test_next_question_returns_conflict_if_selected_question_disappears(
    learner_api,
    monkeypatch,
):
    from tinsel_api import dependencies

    client, repositories = learner_api
    assessment = dependencies.create_assessment_service(repositories)

    monkeypatch.setattr(
        assessment,
        "get_next_question",
        lambda **kwargs: None,
    )
    client.app.dependency_overrides[dependencies.get_request_assessment_service] = (
        lambda: assessment
    )

    try:
        response = client.get("/api/v1/learners/student_1/next-question")
    finally:
        client.app.dependency_overrides.clear()

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "No unanswered question is currently available for the recommended concept"
    )
