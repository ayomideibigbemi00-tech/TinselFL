"""Build learner-split knowledge-tracing datasets from Tinsel simulations."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from tinsel_edu.curriculum_files import load_curriculum
from tinsel_fl.simulation import DEFAULT_SCHOOLS, SimulationConfig, simulate

DEFAULT_CURRICULUM = Path("curricula/nerdc/jss1-mathematics")


@dataclass(frozen=True)
class KTSplit:
    """Padded batch tensors for one learner-disjoint split (train/val/test)."""

    prev_concepts: np.ndarray  # int64   [N, L]
    prev_difficulties: np.ndarray  # float32 [N, L]
    prev_correct: np.ndarray  # float32 [N, L]
    curr_concepts: np.ndarray  # int64   [N, L]
    curr_difficulties: np.ndarray  # float32 [N, L]
    targets: np.ndarray  # float32 [N, L]
    mask: np.ndarray  # float32 [N, L]

    @property
    def num_learners(self) -> int:
        return int(self.targets.shape[0])

    @property
    def num_interactions(self) -> int:
        return int(self.mask.sum())


@dataclass(frozen=True)
class KTDataset:
    """Learner-disjoint train/val/test splits plus concept vocabulary."""

    concept_to_idx: dict[str, int]
    max_len: int
    train: KTSplit
    val: KTSplit
    test: KTSplit


def _encode_sequences(
    sequences: list[list[tuple[int, float, float]]],
    max_len: int,
) -> KTSplit:
    n = len(sequences)
    prev_c = np.zeros((n, max_len), dtype=np.int64)
    prev_d = np.full((n, max_len), 0.5, dtype=np.float32)
    prev_y = np.full((n, max_len), 0.5, dtype=np.float32)
    curr_c = np.zeros((n, max_len), dtype=np.int64)
    curr_d = np.zeros((n, max_len), dtype=np.float32)
    targets = np.zeros((n, max_len), dtype=np.float32)
    mask = np.zeros((n, max_len), dtype=np.float32)

    for row_idx, seq in enumerate(sequences):
        steps = seq[:max_len]
        for t, (c_idx, diff, y) in enumerate(steps):
            curr_c[row_idx, t] = c_idx
            curr_d[row_idx, t] = diff
            targets[row_idx, t] = y
            mask[row_idx, t] = 1.0
            if t > 0:
                p_c, p_d, p_y = steps[t - 1]
                prev_c[row_idx, t] = p_c
                prev_d[row_idx, t] = p_d
                prev_y[row_idx, t] = p_y

    return KTSplit(
        prev_concepts=prev_c,
        prev_difficulties=prev_d,
        prev_correct=prev_y,
        curr_concepts=curr_c,
        curr_difficulties=curr_d,
        targets=targets,
        mask=mask,
    )


def build_kt_dataset(
    curriculum_dir: Path = DEFAULT_CURRICULUM,
    seed: int = 2026,
    answers_per_learner: int = 40,
    schools=DEFAULT_SCHOOLS,
) -> KTDataset:
    """Simulate schools on a real NERDC curriculum and split strictly by learner."""

    curriculum = load_curriculum(curriculum_dir).curriculum
    config = SimulationConfig(
        schools=schools,
        answers_per_learner=answers_per_learner,
        seed=seed,
    )
    world = simulate(curriculum.concepts, curriculum.questions, config)
    true_diff = world.true_difficulty

    concept_ids = sorted(c.concept_id for c in world.concepts)
    concept_to_idx = {cid: idx + 1 for idx, cid in enumerate(concept_ids)}

    by_learner: dict[str, list[tuple[int, float, float]]] = {}
    for school in world.schools:
        for row in school.interactions:
            key = f"{school.spec.school_id}/{row.learner_id}"
            by_learner.setdefault(key, []).append(
                (
                    concept_to_idx[row.concept_id],
                    float(true_diff[row.question_id]),
                    1.0 if row.correct else 0.0,
                )
            )

    learner_keys = sorted(by_learner)
    rng = np.random.default_rng(seed)
    rng.shuffle(learner_keys)

    n = len(learner_keys)
    n_train = int(n * 0.70)
    n_val = int(n * 0.15)
    train_keys = learner_keys[:n_train]
    val_keys = learner_keys[n_train : n_train + n_val]
    test_keys = learner_keys[n_train + n_val :]

    return KTDataset(
        concept_to_idx=concept_to_idx,
        max_len=answers_per_learner,
        train=_encode_sequences(
            [by_learner[k] for k in train_keys], answers_per_learner
        ),
        val=_encode_sequences([by_learner[k] for k in val_keys], answers_per_learner),
        test=_encode_sequences([by_learner[k] for k in test_keys], answers_per_learner),
    )
