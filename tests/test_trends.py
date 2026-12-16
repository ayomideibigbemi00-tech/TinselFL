"""Tests for learner performance trend calculations."""

import pytest

from tinsel_edu.responses import LearnerResponse
from tinsel_edu.trends import calculate_performance_trend


def make_response(
    response_id: str,
    learner_id: str,
    is_correct: bool,
    timestamp: int,
) -> LearnerResponse:
    return LearnerResponse(
        response_id=response_id,
        learner_id=learner_id,
        question_id=f"question_{response_id}",
        submitted_answer="answer",
        is_correct=is_correct,
        timestamp=timestamp,
    )


def test_detects_improving_performance():
    responses = [make_response(f"r{i}", "learner1", False, i) for i in range(5)] + [
        make_response(f"r{i}", "learner1", True, i) for i in range(5, 10)
    ]

    result = calculate_performance_trend("learner1", responses)

    assert result["trend"] == "improving"
    assert result["previous_accuracy"] == 0.0
    assert result["recent_accuracy"] == 1.0
    assert result["change"] == 1.0
    assert result["previous_attempts"] == 5
    assert result["recent_attempts"] == 5


def test_detects_declining_performance():
    responses = [make_response(f"r{i}", "learner1", True, i) for i in range(5)] + [
        make_response(f"r{i}", "learner1", False, i) for i in range(5, 10)
    ]

    result = calculate_performance_trend("learner1", responses)

    assert result["trend"] == "declining"
    assert result["previous_accuracy"] == 1.0
    assert result["recent_accuracy"] == 0.0
    assert result["change"] == -1.0


def test_detects_stable_performance():
    responses = [
        make_response(
            f"r{i}",
            "learner1",
            i % 2 == 0,
            i,
        )
        for i in range(10)
    ]

    result = calculate_performance_trend(
        "learner1",
        responses,
        threshold=0.3,
    )

    assert result["trend"] == "stable"
    assert result["previous_accuracy"] == 0.6
    assert result["recent_accuracy"] == 0.4
    assert result["change"] == pytest.approx(-0.2)


def test_returns_insufficient_data_with_fewer_than_ten_attempts():
    responses = [make_response(f"r{i}", "learner1", True, i) for i in range(9)]

    result = calculate_performance_trend("learner1", responses)

    assert result == {
        "learner_id": "learner1",
        "trend": "insufficient_data",
        "previous_accuracy": None,
        "recent_accuracy": None,
        "change": None,
        "previous_attempts": 0,
        "recent_attempts": 0,
    }


def test_returns_insufficient_data_for_no_attempts():
    result = calculate_performance_trend("learner1", [])

    assert result["trend"] == "insufficient_data"


def test_filters_responses_from_other_learners():
    responses = [make_response(f"r{i}", "learner1", True, i) for i in range(5)] + [
        make_response(f"other{i}", "learner2", False, i) for i in range(20)
    ]

    result = calculate_performance_trend("learner1", responses)

    assert result["trend"] == "insufficient_data"


def test_uses_chronological_order():
    responses = [make_response(f"r{i}", "learner1", True, i) for i in range(5, 10)] + [
        make_response(f"r{i}", "learner1", False, i) for i in range(5)
    ]

    result = calculate_performance_trend("learner1", responses)

    assert result["trend"] == "improving"
    assert result["previous_accuracy"] == 0.0
    assert result["recent_accuracy"] == 1.0


def test_uses_response_id_to_break_timestamp_ties():
    responses = [
        make_response("a", "learner1", False, 1),
        make_response("b", "learner1", False, 2),
        make_response("c", "learner1", False, 3),
        make_response("d", "learner1", False, 4),
        make_response("e", "learner1", False, 5),
        make_response("j", "learner1", True, 5),
        make_response("f", "learner1", True, 6),
        make_response("g", "learner1", True, 7),
        make_response("h", "learner1", True, 8),
        make_response("i", "learner1", True, 9),
    ]

    result = calculate_performance_trend("learner1", responses)

    assert result["trend"] == "improving"
    assert result["previous_accuracy"] == 0.0
    assert result["recent_accuracy"] == 1.0


def test_threshold_boundary_is_improving():
    responses = [make_response(f"r{i}", "learner1", False, i) for i in range(5)] + [
        make_response(f"r{i}", "learner1", True, i) for i in range(5, 10)
    ]

    result = calculate_performance_trend(
        "learner1",
        responses,
        threshold=1.0,
    )

    assert result["trend"] == "improving"


def test_float_precision_boundary_is_improving_and_declining():
    # 0.3 - 0.2 == 0.09999999999999998 in IEEE-754 float, must still match 0.10.
    improving = [make_response(f"p{i}", "learner1", i < 2, i) for i in range(10)] + [
        make_response(f"r{i}", "learner1", i < 3, 10 + i) for i in range(10)
    ]
    assert (
        calculate_performance_trend(
            "learner1", improving, window_size=10, threshold=0.10
        )["trend"]
        == "improving"
    )

    declining = [make_response(f"p{i}", "learner1", i < 3, i) for i in range(10)] + [
        make_response(f"r{i}", "learner1", i < 2, 10 + i) for i in range(10)
    ]
    assert (
        calculate_performance_trend(
            "learner1", declining, window_size=10, threshold=0.10
        )["trend"]
        == "declining"
    )


def test_zero_threshold_with_zero_change_is_stable():
    responses = [make_response(f"r{i}", "learner1", i % 5 < 2, i) for i in range(10)]

    result = calculate_performance_trend(
        "learner1",
        responses,
        window_size=5,
        threshold=0.0,
    )

    assert result["trend"] == "stable"


def test_rejects_invalid_window_size():
    with pytest.raises(ValueError, match="window_size"):
        calculate_performance_trend(
            "learner1",
            [],
            window_size=0,
        )


def test_rejects_invalid_threshold():
    with pytest.raises(ValueError, match="threshold"):
        calculate_performance_trend(
            "learner1",
            [],
            threshold=1.5,
        )


def test_does_not_modify_original_responses():
    responses = [make_response(f"r{i}", "learner1", True, 10 - i) for i in range(10)]
    original_order = responses.copy()

    calculate_performance_trend("learner1", responses)

    assert responses == original_order
