"""Tests for formal (epsilon, delta)-DP, local fallback, and downstream replay."""

import math
import random

import pytest

from tinsel_edu.concepts import Concept
from tinsel_edu.questions import Question
from tinsel_fl.calibration import Response, probability_correct
from tinsel_fl.evaluation import (
    AUTHORED,
    FEDERATED,
    LOCAL,
    difficulties_with_fallback,
    evaluate_world,
)
from tinsel_fl.federated import SchoolClient, federated_calibration
from tinsel_fl.privacy import (
    PrivacyBudget,
    account_privacy,
    calibrate_gaussian_mechanism,
    dp_epsilon_from_zcdp,
    zcdp_rho_for_dp,
)
from tinsel_fl.simulation import (
    SchoolSpec,
    SimulationConfig,
    simulate,
    simulate_downstream,
)


@pytest.mark.parametrize(
    ("epsilon", "delta"),
    [(0.5, 1e-5), (1.0, 1e-5), (2.0, 1e-6), (8.0, 1e-4)],
)
def test_zcdp_conversion_round_trips_exactly(epsilon, delta):
    rho = zcdp_rho_for_dp(epsilon, delta)
    recovered = dp_epsilon_from_zcdp(rho, delta)
    assert recovered == pytest.approx(epsilon, rel=1e-12)


def test_noise_multiplier_scales_monotonically_with_budget_and_rounds():
    tight = PrivacyBudget(epsilon=0.5, delta=1e-5)
    loose = PrivacyBudget(epsilon=4.0, delta=1e-5)

    z_tight, g_tight, h_tight = calibrate_gaussian_mechanism(tight, max_rounds=20)
    z_loose, g_loose, h_loose = calibrate_gaussian_mechanism(loose, max_rounds=20)
    z_more_rounds, _, _ = calibrate_gaussian_mechanism(loose, max_rounds=40)

    assert z_tight > z_loose
    assert g_tight > g_loose
    assert h_tight > h_loose
    assert z_more_rounds == pytest.approx(z_loose * math.sqrt(2.0), rel=1e-12)


def test_learner_unit_scales_sensitivity_by_sqrt_max_answers():
    rec = PrivacyBudget(epsilon=2.0, unit="record")
    lrn = PrivacyBudget(epsilon=2.0, unit="learner", max_answers_per_learner=25)

    assert lrn.gradient_sensitivity == pytest.approx(5.0 * rec.gradient_sensitivity)
    assert lrn.curvature_sensitivity == pytest.approx(5.0 * rec.curvature_sensitivity)


def test_federated_calibration_tracks_dp_accounting_and_rejects_conflict():
    rng = random.Random(11)
    true_logits = {f"q{i}": -1.0 + 0.4 * i for i in range(6)}
    rows = []
    for learner in range(30):
        ability = rng.gauss(0.0, 1.0)
        for qid, logit in true_logits.items():
            rows.append(
                Response(
                    f"s1/L{learner}",
                    qid,
                    rng.random() < probability_correct(ability, logit),
                )
            )
    authored = {qid: 0.5 for qid in true_logits}
    budget = PrivacyBudget(epsilon=2.0, delta=1e-5, unit="record")

    result = federated_calibration(
        [SchoolClient("s1", rows)],
        authored,
        min_answers=5,
        max_rounds=10,
        privacy_budget=budget,
        seed=7,
    )

    assert result.privacy is not None
    assert result.privacy.rounds == result.rounds
    assert result.privacy.epsilon <= budget.epsilon + 1e-12
    assert result.privacy.delta == budget.delta
    assert result.privacy.unit == "record"

    # Early stopping spends strictly less epsilon than full rounds.
    early = account_privacy(budget, result.privacy.noise_multiplier, 5)
    assert early.epsilon < budget.epsilon

    with pytest.raises(ValueError, match="not both"):
        federated_calibration(
            [SchoolClient("s1", rows)],
            authored,
            noise_sd=0.5,
            privacy_budget=budget,
        )


def test_learner_dp_caps_contributions_per_learner():
    # One learner submits 10 responses on different questions, but budget caps at 3.
    rows = [Response("s1/L1", f"q{i}", True) for i in range(10)]
    client = SchoolClient("s1", rows)
    logits = {f"q{i}": 0.0 for i in range(10)}
    budget = PrivacyBudget(epsilon=2.0, unit="learner", max_answers_per_learner=3)

    shared = client.share_statistics(
        logits,
        min_answers=1,
        noise_sd=0.0,
        rng=random.Random(0),
        privacy_budget=budget,
        gradient_noise_sd=0.0,
        curvature_noise_sd=0.0,
        count_noise_sd=0.0,
    )

    assert len(shared) == 3
    assert sum(item.answers for item in shared.values()) == 3


def test_difficulties_with_fallback_prefers_federated_then_local_then_authored():
    authored = {"q1": 0.5, "q2": 0.5, "q3": 0.5}
    local = {"q1": 0.2, "q2": 0.8}
    federated = {"q1": 0.3}

    combined = difficulties_with_fallback(authored, local, federated)

    assert combined == {"q1": 0.3, "q2": 0.8, "q3": 0.5}


def test_downstream_simulation_is_paired_and_measures_picking_error():
    concepts = [Concept("c1", "Concept 1", "t1", "s1")]
    questions = [
        Question(f"q{i}", "c1", f"Q{i}", 0.1 + 0.08 * i, "short_answer", "1")
        for i in range(10)
    ]
    config = SimulationConfig(
        schools=(SchoolSpec("s1", 25, 0.0), SchoolSpec("s2", 40, 0.2)),
        answers_per_learner=8,
        seed=42,
    )
    world = simulate(concepts, questions, config)

    # Identical inputs + seed give identical downstream metrics.
    m1 = simulate_downstream(
        world, world.schools[0].spec, world.authored_difficulty, config, seed=99
    )
    m2 = simulate_downstream(
        world, world.schools[0].spec, world.authored_difficulty, config, seed=99
    )
    assert m1 == m2
    assert 0.0 <= m1.picking_error <= 1.0
    assert 0.0 <= m1.in_zone_rate <= 1.0

    # Truth difficulties should have lower or equal picking error than noisy authored ones.
    m_true = simulate_downstream(
        world, world.schools[0].spec, world.true_difficulty, config, seed=99
    )
    assert m_true.picking_error <= m1.picking_error

    report = evaluate_world(
        world,
        min_answers=5,
        local_fallback=True,
        include_downstream=True,
        downstream_config=config,
    )
    for approach in (AUTHORED, LOCAL, FEDERATED):
        assert report.schools[0].scores[approach].downstream is not None


def test_learner_level_is_the_default_unit():
    assert PrivacyBudget(epsilon=1.0).unit == "learner"


def test_count_sensitivity_matches_the_unit():
    assert PrivacyBudget(epsilon=1.0, unit="record").count_sensitivity == 1.0
    learner = PrivacyBudget(epsilon=1.0, max_answers_per_learner=16)
    assert learner.count_sensitivity == pytest.approx(4.0)


def test_full_round_budget_spends_exactly_epsilon_with_three_releases():
    budget = PrivacyBudget(epsilon=3.0, delta=1e-6)
    z, _, _ = calibrate_gaussian_mechanism(budget, max_rounds=12)

    spent = account_privacy(budget, z, 12)

    # Three Gaussian releases per round, each 1 / (2 z^2)-zCDP.
    assert spent.rho == pytest.approx(3 * 12 / (2 * z * z), rel=1e-12)
    assert spent.epsilon == pytest.approx(budget.epsilon, rel=1e-12)
    assert spent.count_noise_sd == pytest.approx(z * budget.count_sensitivity)


def test_private_sharing_uses_noisy_counts_for_every_question():
    rows = [Response(f"s1/L{i}", "q0", i % 2 == 0) for i in range(12)]
    client = SchoolClient("s1", rows)
    logits = {"q0": 0.0, "q1": 0.0, "q2": 0.0}
    budget = PrivacyBudget(epsilon=2.0, max_answers_per_learner=1)

    class FixedNoise(random.Random):
        def gauss(self, mu=0.0, sigma=1.0):
            return 3.4

    shared = client.share_statistics(
        logits,
        min_answers=3,
        noise_sd=0.0,
        rng=FixedNoise(),
        privacy_budget=budget,
        gradient_noise_sd=1.0,
        curvature_noise_sd=1.0,
        count_noise_sd=1.0,
    )

    # q0's count is 12 + noise; q1 and q2 have no answers but still get noise,
    # so whether they are shared depends on the noisy count, not a real one.
    assert shared["q0"].answers == round(12 + 3.4)
    assert set(shared) == {"q0", "q1", "q2"}
    assert shared["q1"].answers == 3
    assert shared["q1"].gradient == pytest.approx(3.4)


def test_private_sharing_needs_every_noise_level():
    client = SchoolClient("s1", [Response("s1/L1", "q0", True)])
    budget = PrivacyBudget(epsilon=2.0)

    with pytest.raises(ValueError, match="count noise"):
        client.share_statistics(
            {"q0": 0.0},
            min_answers=1,
            noise_sd=0.0,
            rng=random.Random(0),
            privacy_budget=budget,
            gradient_noise_sd=1.0,
            curvature_noise_sd=1.0,
        )
