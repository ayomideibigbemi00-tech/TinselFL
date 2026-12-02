from tinsel_edu.data import Interaction
from tinsel_edu.progress import build_progress_report
from tinsel_edu.responses import LearnerResponse


def make_response(
    response_id="r1",
    learner_id="learner-1",
    question_id="q1",
    submitted_answer="A",
    is_correct=True,
    timestamp=100,
):
    return LearnerResponse(
        response_id=response_id,
        learner_id=learner_id,
        question_id=question_id,
        submitted_answer=submitted_answer,
        is_correct=is_correct,
        timestamp=timestamp,
    )


def make_interaction(
    learner_id="learner-1",
    school_id="school-1",
    concept_id="concept-1",
    question_id="q1",
    difficulty=0.5,
    correct=True,
    timestamp=100,
):
    return Interaction(
        learner_id=learner_id,
        school_id=school_id,
        concept_id=concept_id,
        question_id=question_id,
        difficulty=difficulty,
        correct=correct,
        timestamp=timestamp,
    )


def test_build_progress_report_calculates_overall_statistics():
    responses = [
        make_response(response_id="r1", question_id="q1"),
        make_response(
            response_id="r2",
            question_id="q2",
            is_correct=False,
            timestamp=200,
        ),
        make_response(
            response_id="r3",
            question_id="q3",
            is_correct=True,
            timestamp=300,
        ),
    ]

    interactions = [
        make_interaction(question_id="q1", correct=True),
        make_interaction(question_id="q2", correct=False),
        make_interaction(question_id="q3", correct=True),
    ]

    report = build_progress_report("learner-1", responses, interactions)

    assert report["learner_id"] == "learner-1"
    assert report["total_attempts"] == 3
    assert report["correct_answers"] == 2
    assert report["incorrect_answers"] == 1
    assert report["accuracy"] == 2 / 3


def test_build_progress_report_handles_empty_records():
    report = build_progress_report("learner-1", [], [])

    assert report["learner_id"] == "learner-1"
    assert report["total_attempts"] == 0
    assert report["correct_answers"] == 0
    assert report["incorrect_answers"] == 0
    assert report["accuracy"] == 0.0
    assert report["concepts"] == {}
    assert report["history"] == []


def test_build_progress_report_filters_other_learners():
    responses = [
        make_response(response_id="r1"),
        make_response(
            response_id="r2",
            learner_id="learner-2",
        ),
    ]

    interactions = [
        make_interaction(),
        make_interaction(
            learner_id="learner-2",
            concept_id="concept-2",
        ),
    ]

    report = build_progress_report("learner-1", responses, interactions)

    assert report["total_attempts"] == 1
    assert list(report["concepts"]) == ["concept-1"]
    assert len(report["history"]) == 1


def test_build_progress_report_calculates_concept_statistics():
    responses = [
        make_response(question_id="q1"),
        make_response(
            response_id="r2",
            question_id="q2",
            is_correct=False,
            timestamp=200,
        ),
    ]

    interactions = [
        make_interaction(
            question_id="q1",
            correct=True,
            difficulty=0.5,
        ),
        make_interaction(
            question_id="q2",
            correct=False,
            difficulty=0.5,
        ),
    ]

    report = build_progress_report("learner-1", responses, interactions)

    concept = report["concepts"]["concept-1"]

    assert concept["attempts"] == 2
    assert concept["correct"] == 1
    assert concept["incorrect"] == 1
    assert concept["accuracy"] == 0.5
    assert 0 <= concept["mastery"] <= 1


def test_build_progress_report_tracks_multiple_concepts():
    responses = [
        make_response(question_id="q1"),
        make_response(
            response_id="r2",
            question_id="q2",
            timestamp=200,
        ),
    ]

    interactions = [
        make_interaction(
            question_id="q1",
            concept_id="algebra",
        ),
        make_interaction(
            question_id="q2",
            concept_id="geometry",
        ),
    ]

    report = build_progress_report("learner-1", responses, interactions)

    assert set(report["concepts"]) == {
        "algebra",
        "geometry",
    }


def test_build_progress_report_sorts_history_chronologically():
    responses = [
        make_response(
            response_id="r3",
            question_id="q3",
            timestamp=300,
        ),
        make_response(
            response_id="r1",
            question_id="q1",
            timestamp=100,
        ),
        make_response(
            response_id="r2",
            question_id="q2",
            timestamp=200,
        ),
    ]

    report = build_progress_report("learner-1", responses, [])

    assert [item["response_id"] for item in report["history"]] == ["r1", "r2", "r3"]


def test_build_progress_report_uses_response_id_for_timestamp_ties():
    responses = [
        make_response(
            response_id="r2",
            question_id="q2",
            timestamp=100,
        ),
        make_response(
            response_id="r1",
            question_id="q1",
            timestamp=100,
        ),
    ]

    report = build_progress_report("learner-1", responses, [])

    assert [item["response_id"] for item in report["history"]] == ["r1", "r2"]


def test_build_progress_report_handles_unmatched_responses():
    responses = [
        make_response(question_id="q1"),
        make_response(
            response_id="r2",
            question_id="q2",
            timestamp=200,
        ),
    ]

    interactions = [
        make_interaction(question_id="q1"),
    ]

    report = build_progress_report("learner-1", responses, interactions)

    assert report["history"][0]["concept_id"] == "concept-1"
    assert report["history"][1]["concept_id"] is None
    assert report["total_attempts"] == 2


def test_build_progress_report_does_not_mutate_input_responses():
    responses = [
        make_response(
            response_id="r2",
            timestamp=200,
        ),
        make_response(
            response_id="r1",
            timestamp=100,
        ),
    ]

    original_order = [response.response_id for response in responses]

    build_progress_report("learner-1", responses, [])

    assert [response.response_id for response in responses] == original_order
