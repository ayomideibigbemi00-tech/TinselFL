"""Formal (epsilon, delta)-Differential Privacy for federated calibration.

Uses the Gaussian mechanism with zero-Concentrated Differential Privacy
(zCDP, Bun & Steinke 2016) composition across federated rounds.

Each federated round releases three bounded sums per question from a school,
for every question the coordinator asked about (including questions with no
answers, so which questions appear does not depend on the data):

* likelihood gradient sum: each response contributes ``p - y`` in ``[-1, 1]``,
  clipped to ``[-gradient_clip, +gradient_clip]``;
* likelihood curvature sum: each response contributes ``p(1 - p)`` in
  ``[0, 0.25]``, clipped to ``[0, curvature_clip]``;
* answer count: each response contributes ``1``.

The school then shares only questions whose *noisy* count reaches
``min_answers``, and sends the noisy count (rounded). Both are
post-processing, so they cost no extra privacy.

With shared noise multiplier ``z`` (so ``sigma = z * sensitivity`` for each
sum), each sum is ``1 / (2 z^2)``-zCDP, so one round of three sums is
``3 / (2 z^2)``-zCDP. Across ``T`` rounds zCDP composes additively to
``rho = 3 T / (2 z^2)``, which converts to ``(epsilon, delta)``-DP via:

    epsilon = rho + 2 * sqrt(rho * ln(1 / delta))

Privacy units:

* ``learner`` (default, and the only unit the coordinator and edge worker
  accept): protects a learner's entire answer history. Each learner
  contributes at most once per question and to at most
  ``max_answers_per_learner`` (``K``) questions, giving L2 sensitivity
  ``sqrt(K) * C`` for each sum. A learner's ability estimate is refit from
  their own answers only, so removing a learner changes only their own
  contributions and the bound holds.
* ``record``: sensitivity ``C`` per sum, as if one answer changed one number.
  This is NOT a sound guarantee here: changing one answer also moves that
  learner's refit ability, which shifts every other contribution they make.
  It is kept only so simulations can be compared with earlier results.

Noise must come from an unpredictable source. ``secure_rng`` returns one;
a seeded ``random.Random`` makes the noise reproducible by anyone who knows
the seed, so seeds are for simulations and tests only. Known limitation:
floating-point Gaussian sampling is not hardened against the attacks in
Mironov (2012); a discrete Gaussian sampler would close that gap.
"""

import math
import random
from dataclasses import dataclass
from typing import Literal

PrivacyUnit = Literal["record", "learner"]

DEFAULT_DELTA = 1e-5
DEFAULT_DP_ROUNDS = 20
DEFAULT_GRADIENT_CLIP = 1.0
DEFAULT_CURVATURE_CLIP = 0.25
DEFAULT_MAX_ANSWERS_PER_LEARNER = 40
# Noised sums released per question per round: gradient, curvature, count.
RELEASES_PER_ROUND = 3


def secure_rng() -> random.Random:
    """Return a random source seeded from the operating system on every draw."""

    return random.SystemRandom()


@dataclass(frozen=True, slots=True)
class PrivacyBudget:
    """Target (epsilon, delta)-DP guarantee for a federated calibration run."""

    epsilon: float
    delta: float = DEFAULT_DELTA
    unit: PrivacyUnit = "learner"
    gradient_clip: float = DEFAULT_GRADIENT_CLIP
    curvature_clip: float = DEFAULT_CURVATURE_CLIP
    max_answers_per_learner: int = DEFAULT_MAX_ANSWERS_PER_LEARNER

    def __post_init__(self) -> None:
        if not math.isfinite(self.epsilon) or self.epsilon <= 0.0:
            raise ValueError("epsilon must be finite and positive")

        if not (0.0 < self.delta < 1.0):
            raise ValueError("delta must be strictly between 0 and 1")

        if self.unit not in ("record", "learner"):
            raise ValueError(f"Unknown privacy unit: {self.unit!r}")

        if not (0.0 < self.gradient_clip <= 1.0):
            raise ValueError("gradient_clip must be in (0, 1]")

        if not (0.0 < self.curvature_clip <= 0.25):
            raise ValueError("curvature_clip must be in (0, 0.25]")

        if self.max_answers_per_learner < 1:
            raise ValueError("max_answers_per_learner must be at least 1")

    @property
    def gradient_sensitivity(self) -> float:
        """L2 sensitivity of the per-question gradient vector in one round."""

        scale = (
            math.sqrt(self.max_answers_per_learner) if self.unit == "learner" else 1.0
        )
        return self.gradient_clip * scale

    @property
    def curvature_sensitivity(self) -> float:
        """L2 sensitivity of the per-question curvature vector in one round."""

        scale = (
            math.sqrt(self.max_answers_per_learner) if self.unit == "learner" else 1.0
        )
        return self.curvature_clip * scale

    @property
    def count_sensitivity(self) -> float:
        """L2 sensitivity of the per-question answer-count vector in one round."""

        if self.unit == "learner":
            return math.sqrt(self.max_answers_per_learner)
        return 1.0


@dataclass(frozen=True, slots=True)
class PrivacyAccounting:
    """Actual privacy budget spent over the completed federated rounds."""

    epsilon: float
    delta: float
    rho: float
    noise_multiplier: float
    gradient_noise_sd: float
    curvature_noise_sd: float
    count_noise_sd: float
    rounds: int
    unit: PrivacyUnit


def zcdp_rho_for_dp(epsilon: float, delta: float) -> float:
    """Invert ``epsilon = rho + 2 * sqrt(rho * ln(1 / delta))`` for ``rho``."""

    if not math.isfinite(epsilon) or epsilon <= 0.0:
        raise ValueError("epsilon must be finite and positive")

    if not (0.0 < delta < 1.0):
        raise ValueError("delta must be strictly between 0 and 1")

    log_inv_delta = math.log(1.0 / delta)
    sqrt_rho = math.sqrt(log_inv_delta + epsilon) - math.sqrt(log_inv_delta)
    return sqrt_rho * sqrt_rho


def dp_epsilon_from_zcdp(rho: float, delta: float) -> float:
    """Convert ``rho``-zCDP to ``(epsilon, delta)``-DP."""

    if not math.isfinite(rho) or rho < 0.0:
        raise ValueError("rho must be finite and non-negative")

    if not (0.0 < delta < 1.0):
        raise ValueError("delta must be strictly between 0 and 1")

    if rho == 0.0:
        return 0.0

    return rho + 2.0 * math.sqrt(rho * math.log(1.0 / delta))


def calibrate_gaussian_mechanism(
    budget: PrivacyBudget,
    max_rounds: int,
) -> tuple[float, float, float]:
    """Return ``(noise_multiplier, gradient_noise_sd, curvature_noise_sd)``.

    Calibrates per-round Gaussian noise so that running up to ``max_rounds``
    federated rounds satisfies ``(budget.epsilon, budget.delta)``-DP. The
    answer-count noise is ``noise_multiplier * budget.count_sensitivity``.
    """

    if max_rounds < 1:
        raise ValueError("max_rounds must be at least 1")

    rho_total = zcdp_rho_for_dp(budget.epsilon, budget.delta)
    noise_multiplier = math.sqrt(RELEASES_PER_ROUND * max_rounds / (2.0 * rho_total))
    gradient_noise_sd = noise_multiplier * budget.gradient_sensitivity
    curvature_noise_sd = noise_multiplier * budget.curvature_sensitivity
    return noise_multiplier, gradient_noise_sd, curvature_noise_sd


def account_privacy(
    budget: PrivacyBudget,
    noise_multiplier: float,
    rounds_completed: int,
) -> PrivacyAccounting:
    """Compute the exact (epsilon, delta) spent after ``rounds_completed``."""

    if not math.isfinite(noise_multiplier) or noise_multiplier <= 0.0:
        raise ValueError("noise_multiplier must be finite and positive")

    if rounds_completed < 0:
        raise ValueError("rounds_completed cannot be negative")

    rho_spent = RELEASES_PER_ROUND * rounds_completed / (2.0 * noise_multiplier**2)
    epsilon_spent = dp_epsilon_from_zcdp(rho_spent, budget.delta)
    return PrivacyAccounting(
        epsilon=epsilon_spent,
        delta=budget.delta,
        rho=rho_spent,
        noise_multiplier=noise_multiplier,
        gradient_noise_sd=noise_multiplier * budget.gradient_sensitivity,
        curvature_noise_sd=noise_multiplier * budget.curvature_sensitivity,
        count_noise_sd=noise_multiplier * budget.count_sensitivity,
        rounds=rounds_completed,
        unit=budget.unit,
    )
