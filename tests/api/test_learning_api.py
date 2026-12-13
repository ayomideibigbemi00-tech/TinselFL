"""Tests for learning-path and content-completion endpoints."""

import pytest
from fastapi.testclient import TestClient
from tinsel_api.main import create_app

from tinsel_edu.seed import seed_institution


@pytest.fixture
def client(sign_in):
    signed_in = sign_in("learning_api_test", "ana")
    seed_institution(signed_in.repositories["database"])

    return TestClient(create_app(), headers=signed_in.headers)


def next_activity(client, **params):
    return client.get("/api/v1/learners/ana/next-activity", params=params)


def test_default_path_is_lessons_first_and_starts_with_a_lesson(client):
    response = next_activity(client)

    assert response.status_code == 200
    body = response.json()
    assert body["path"] == "lessons_first"
    assert body["source"] == "recommendation"
    assert body["concept_id"] == "place_value"
    assert body["activity_type"] == "lesson"
    assert body["content"]["content_id"] == "place_value_lesson"
    assert body["question"] is None
    assert body["prerequisite_warning"] == []
    assert body["evaluation"] is None


def test_evaluation_first_starts_with_a_question_without_the_answer(client):
    body = next_activity(client, path="evaluation_first").json()

    assert body["activity_type"] == "question"
    assert body["content"] is None
    assert "correct_answer" not in body["question"]
    assert body["evaluation"] == {
        "total": 4,
        "answered": 0,
        "correct": 0,
        "items": [],
    }


def test_evaluation_results_list_answers_without_the_answer_key(client):
    first = next_activity(client, path="evaluation_first").json()["question"]
    client.post(
        "/api/v1/learners/ana/answers",
        json={"question_id": first["question_id"], "submitted_answer": "zzz"},
    )

    items = next_activity(client, path="evaluation_first").json()["evaluation"]["items"]

    assert items == [
        {
            "question_id": first["question_id"],
            "prompt": first["prompt"],
            "difficulty": first["difficulty"],
            "is_correct": False,
        }
    ]


def test_practice_answers_do_not_count_towards_the_evaluation(client):
    first = next_activity(client, path="evaluation_first").json()["question"]
    practice = client.post(
        "/api/v1/learners/ana/answers",
        params={"context": "practice"},
        json={"question_id": first["question_id"], "submitted_answer": "zzz"},
    )

    assert practice.status_code == 200
    body = next_activity(client, path="evaluation_first").json()
    assert body["evaluation"]["answered"] == 0

    second = body["question"]
    client.post(
        "/api/v1/learners/ana/answers",
        params={"context": "evaluation"},
        json={"question_id": second["question_id"], "submitted_answer": "zzz"},
    )

    evaluation = next_activity(client, path="evaluation_first").json()["evaluation"]
    assert evaluation["answered"] == 1
    assert evaluation["items"][0]["question_id"] == second["question_id"]


def test_unknown_answer_context_returns_422(client):
    first = next_activity(client, path="evaluation_first").json()["question"]
    response = client.post(
        "/api/v1/learners/ana/answers",
        params={"context": "homework"},
        json={"question_id": first["question_id"], "submitted_answer": "zzz"},
    )

    assert response.status_code == 422


def test_unknown_path_returns_422(client):
    assert next_activity(client, path="videos_first").status_code == 422


def test_chosen_concept_is_served_with_prerequisite_warning(client):
    body = next_activity(client, concept_id="long_division").json()

    assert body["source"] == "learner_choice"
    assert body["concept_id"] == "long_division"
    assert [item["prerequisite_id"] for item in body["prerequisite_warning"]] == [
        "place_value",
        "short_division",
    ]


def test_unknown_chosen_concept_returns_404(client):
    assert next_activity(client, concept_id="nope").status_code == 404


def test_completing_content_records_it_and_advances_the_path(client):
    response = client.post("/api/v1/learners/ana/content/place_value_lesson/complete")

    assert response.status_code == 201
    assert response.json()["content_id"] == "place_value_lesson"

    body = next_activity(client).json()
    assert body["activity_type"] == "worked_example"
    assert body["content"]["content_id"] == "place_value_example_1"


def test_completing_unknown_content_returns_404(client):
    response = client.post("/api/v1/learners/ana/content/nope/complete")

    assert response.status_code == 404


def test_reanswering_returns_409_until_examples_are_completed(client):
    def submit():
        return client.post(
            "/api/v1/learners/ana/answers",
            json={"question_id": "pv_q1", "submitted_answer": "400"},
        )

    assert submit().status_code == 200
    blocked = submit()
    assert blocked.status_code == 409
    assert "worked examples" in blocked.json()["detail"]

    for content_id in ("place_value_example_1", "place_value_example_2"):
        client.post(f"/api/v1/learners/ana/content/{content_id}/complete")

    assert submit().status_code == 200


def test_a_wrong_answer_shows_the_correct_answer_and_a_right_one_does_not(client):
    from tinsel_edu.seed import build_demo_curriculum

    key = {q.question_id: q.correct_answer for q in build_demo_curriculum().questions}

    first = next_activity(client, path="evaluation_first").json()["question"]
    wrong = client.post(
        "/api/v1/learners/ana/answers",
        json={"question_id": first["question_id"], "submitted_answer": "zzz"},
    ).json()

    assert wrong["is_correct"] is False
    assert wrong["correct_answer"] == key[first["question_id"]]

    second = next_activity(client, path="evaluation_first").json()["question"]
    right = client.post(
        "/api/v1/learners/ana/answers",
        json={
            "question_id": second["question_id"],
            "submitted_answer": key[second["question_id"]],
        },
    ).json()

    assert right["is_correct"] is True
    assert right["correct_answer"] is None


def test_working_comes_only_with_the_answer(sign_in):
    signed_in = sign_in("working_api_test", "ana")
    database = signed_in.repositories["database"]
    seed_institution(database)
    client = TestClient(create_app(), headers=signed_in.headers)

    question = next_activity(client, path="evaluation_first").json()["question"]

    assert "working" not in question

    with database.connect() as connection:
        connection.execute(
            "UPDATE questions SET working = ?, working_regular = ? "
            "WHERE question_id = ?",
            ("1. Every step.\n\nAnswer: x", "1. Short.", question["question_id"]),
        )

    result = client.post(
        "/api/v1/learners/ana/answers",
        json={"question_id": question["question_id"], "submitted_answer": "zzz"},
    ).json()

    assert result["working"] == "1. Every step.\n\nAnswer: x"
    assert result["working_regular"] == "1. Short."


def test_template_questions_work_through_the_api(sign_in):
    from dataclasses import replace

    from tinsel_edu.question_templates import QuestionTemplate
    from tinsel_edu.seed import build_demo_curriculum

    times_table = QuestionTemplate.from_spec(
        {
            "id": "mf_times_t1",
            "concept": "multiplication_facts",
            # Easier than every fixed question, so the evaluation opens with it.
            "difficulty": 0.05,
            "type": "short_answer",
            "prompt": "What is {a} × {b}?",
            "answer": "a * b",
            "vars": {"a": "randint(2, 12)", "b": "randint(2, 12)"},
            "working": ["{a} × {b} = {answer}."],
        }
    )
    signed_in = sign_in("template_api_test", "ana")
    seed_institution(
        signed_in.repositories["database"],
        replace(build_demo_curriculum(), templates=(times_table,)),
    )
    client = TestClient(create_app(), headers=signed_in.headers)

    def first_question():
        return next_activity(
            client, path="evaluation_first", concept_id="multiplication_facts"
        ).json()["question"]

    question = first_question()

    assert question["question_id"].startswith("mf_times_t1@")
    assert "correct_answer" not in question
    assert first_question() == question

    a, b = (int(part) for part in question["prompt"][8:-1].split(" × "))
    result = client.post(
        "/api/v1/learners/ana/answers",
        json={"question_id": question["question_id"], "submitted_answer": str(a * b)},
    )

    assert result.status_code == 200
    assert result.json()["is_correct"] is True
    assert result.json()["working"] == f"1. {a} × {b} = {a * b}.\n\nAnswer: {a * b}"

    again = client.post(
        "/api/v1/learners/ana/answers",
        json={"question_id": question["question_id"], "submitted_answer": "1"},
    )

    assert again.status_code == 409
    assert first_question()["question_id"] != question["question_id"]

    evaluation = next_activity(
        client, path="evaluation_first", concept_id="multiplication_facts"
    ).json()["evaluation"]
    assert evaluation["items"][0]["prompt"] == question["prompt"]
