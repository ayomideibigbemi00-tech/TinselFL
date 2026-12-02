import pytest

from tinsel_edu.data import Interaction


def make_interaction(**overrides):
    values = {
        "learner_id": "student_001",
        "school_id": "school_001",
        "concept_id": "fractions",
        "question_id": "question_001",
        "difficulty": 0.5,
        "correct": True,
        "timestamp": 1_761_000_000,
    }
    values.update(overrides)
    return Interaction(**values)


def test_valid_interaction_can_be_created():
    interaction = make_interaction()
    assert interaction.learner_id == "student_001"
    assert interaction.school_id == "school_001"
    assert interaction.correct is True


@pytest.mark.parametrize(
    "field",
    ["learner_id", "school_id", "concept_id", "question_id"],
)
def test_empty_identifiers_are_rejected(field):
    with pytest.raises(ValueError, match="cannot be empty"):
        make_interaction(**{field: "   "})


@pytest.mark.parametrize("difficulty", [-0.1, 1.1])
def test_difficulty_outside_range_is_rejected(difficulty):
    with pytest.raises(ValueError, match="difficulty"):
        make_interaction(difficulty=difficulty)


def test_negative_timestamp_is_rejected():
    with pytest.raises(ValueError, match="timestamp"):
        make_interaction(timestamp=-1)


@pytest.mark.parametrize(
    "field",
    ["learner_id", "school_id", "concept_id", "question_id"],
)
@pytest.mark.parametrize("value", [None, 5, b"x"])
def test_non_string_identifiers_are_rejected(field, value):
    with pytest.raises(TypeError, match=field):
        make_interaction(**{field: value})


@pytest.mark.parametrize("correct", ["False", "True", 1, 0, None])
def test_non_bool_correct_is_rejected(correct):
    with pytest.raises(TypeError, match="correct"):
        make_interaction(correct=correct)


@pytest.mark.parametrize("timestamp", [1.5, "1000", None, True])
def test_non_integer_timestamp_is_rejected(timestamp):
    with pytest.raises(TypeError, match="timestamp"):
        make_interaction(timestamp=timestamp)


@pytest.mark.parametrize("difficulty", ["0.5", None, True])
def test_non_numeric_difficulty_is_rejected(difficulty):
    with pytest.raises(TypeError, match="difficulty"):
        make_interaction(difficulty=difficulty)


@pytest.mark.parametrize("difficulty", [0, 1, 0.0, 1.0])
def test_difficulty_boundaries_are_accepted(difficulty):
    assert make_interaction(difficulty=difficulty).difficulty == difficulty


def test_nan_difficulty_is_rejected():
    with pytest.raises(ValueError, match="difficulty"):
        make_interaction(difficulty=float("nan"))


def test_zero_timestamp_is_accepted():
    assert make_interaction(timestamp=0).timestamp == 0


def test_interaction_is_immutable():
    interaction = make_interaction()

    with pytest.raises(AttributeError):
        interaction.correct = False
