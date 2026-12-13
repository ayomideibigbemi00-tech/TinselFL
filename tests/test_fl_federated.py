"""Tests for federated question-difficulty calibration (tinsel_fl.federated)."""

import random
from dataclasses import fields

import pytest

from tinsel_fl.calibration import Response, calibrate_difficulties, probability_correct
from tinsel_fl.federated import (
    NUMBERS_PER_QUESTION,
    SchoolClient,
    federated_calibration,
)


def _school_answers(school_id, learners, true_logits, answers_each, rng):
    rows = []
    for number in range(learners):
        ability = rng.gauss(0.0, 1.0)
        key = f"{school_id}/L{number}"
        for question_id in rng.sample(sorted(true_logits), answers_each):
            chance = probability_correct(ability, true_logits[question_id])
            rows.append(Response(key, question_id, rng.random() < chance))
    return rows


@pytest.fixture
def schools():
    rng = random.Random(3)
    true_logits = {f"q{n}": -1.5 + 0.3 * n for n in range(11)}
    data = {
        "small": _school_answers("small", 8, true_logits, 6, rng),
        "large": _school_answers("large", 120, true_logits, 6, rng),
    }
    authored = {question_id: 0.5 for question_id in true_logits}
    return data, authored


def test_without_safeguards_federated_matches_centralised(schools):
    data, authored = schools
    pooled = [row for rows in data.values() for row in rows]

    central = calibrate_difficulties(pooled, authored)
    federated = federated_calibration(
        [SchoolClient(name, rows) for name, rows in data.items()],
        authored,
        min_answers=1,
    )

    assert federated.converged
    assert set(federated.difficulties) == set(central.difficulties)
    for question_id, difficulty in central.difficulties.items():
        assert federated.difficulties[question_id] == pytest.approx(
            difficulty, abs=1e-6
        )
    assert federated.answer_counts == central.answer_counts


def test_min_answers_keeps_small_counts_at_home(schools):
    data, authored = schools
    small_only = [SchoolClient("small", data["small"])]

    # The small school answered each question fewer than 20 times, so it
    # shares nothing and every question keeps its authored difficulty.
    result = federated_calibration(small_only, authored, min_answers=20)

    assert result.difficulties == {}
    assert result.numbers_shared == 0


def test_shared_numbers_are_counted(schools):
    data, authored = schools
    client = SchoolClient("large", data["large"])

    result = federated_calibration([client], authored, min_answers=1, max_rounds=3)

    assert result.rounds == 3
    assert result.numbers_shared == 3 * NUMBERS_PER_QUESTION * len(client.question_ids)


def test_shared_statistics_hold_no_learner_detail(schools):
    data, authored = schools
    client = SchoolClient("large", data["large"])
    logits = {question_id: 0.0 for question_id in authored}

    shared = client.share_statistics(logits, 1, 0.0, random.Random(0))

    # One aggregate per question; no learner keys or single answers.
    assert set(shared) <= set(authored)
    for item in shared.values():
        assert [field.name for field in fields(item)] == [
            "gradient",
            "curvature",
            "answers",
        ]


def test_noise_changes_results_but_stays_in_range(schools):
    data, authored = schools
    clients = [SchoolClient(name, rows) for name, rows in data.items()]

    quiet = federated_calibration(clients, authored, min_answers=1)
    clients = [SchoolClient(name, rows) for name, rows in data.items()]
    noisy = federated_calibration(
        clients, authored, min_answers=1, noise_sd=2.0, max_rounds=20, seed=4
    )

    assert noisy.difficulties != quiet.difficulties
    assert all(0.0 <= value <= 1.0 for value in noisy.difficulties.values())


def test_noise_is_reproducible_with_a_seed(schools):
    data, authored = schools

    def once():
        clients = [SchoolClient(name, rows) for name, rows in data.items()]
        return federated_calibration(
            clients, authored, noise_sd=1.0, max_rounds=10, seed=9
        ).difficulties

    assert once() == once()


def test_federated_calibration_rejects_bad_input(schools):
    data, authored = schools
    client = SchoolClient("large", data["large"])

    with pytest.raises(ValueError):
        federated_calibration([], authored)

    for bad in (
        {"min_answers": 0},
        {"noise_sd": -0.1},
        {"prior_sd": 0},
        {"max_rounds": 0},
    ):
        with pytest.raises(ValueError):
            federated_calibration([client], authored, **bad)

    with pytest.raises(KeyError):
        federated_calibration([client], {"q0": 0.5})

    with pytest.raises(ValueError):
        SchoolClient(" ", [])

    with pytest.raises(ValueError):
        SchoolClient("x", [], ability_sd=0)


def test_a_school_with_no_answers_shares_nothing():
    empty = SchoolClient("empty", [])

    assert empty.share_statistics({}, 1, 0.0, random.Random(0)) == {}
