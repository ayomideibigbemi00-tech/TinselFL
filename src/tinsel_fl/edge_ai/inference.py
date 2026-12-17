"""Offline ONNX Runtime inference wrapper for Edge-DKT (no PyTorch required)."""

import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import onnxruntime as ort


@dataclass(frozen=True, slots=True)
class HistoryStep:
    """One past learner answer used as input to Edge-DKT."""

    concept_id: str
    difficulty: float
    correct: bool


class EdgeKTModel:
    """Runs an exported FP32 or INT8 Edge-DKT ONNX model on CPU."""

    def __init__(self, model_path: str | Path, vocab_path: str | Path) -> None:
        self.model_path = Path(model_path)
        self.vocab_path = Path(vocab_path)
        self.concept_to_idx: dict[str, int] = json.loads(
            self.vocab_path.read_text(encoding="utf-8")
        )
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )

    def predict_next_correct(
        self,
        history: Sequence[HistoryStep],
        next_concept_id: str,
        next_difficulty: float,
    ) -> float:
        """Predict P(correct) for one learner's next question."""

        seq_len = len(history) + 1
        prev_c = np.zeros((1, seq_len), dtype=np.int64)
        prev_d = np.full((1, seq_len), 0.5, dtype=np.float32)
        prev_y = np.full((1, seq_len), 0.5, dtype=np.float32)
        curr_c = np.zeros((1, seq_len), dtype=np.int64)
        curr_d = np.zeros((1, seq_len), dtype=np.float32)

        for t, step in enumerate(history):
            curr_c[0, t] = self.concept_to_idx.get(step.concept_id, 0)
            curr_d[0, t] = float(step.difficulty)
            if t > 0:
                prev = history[t - 1]
                prev_c[0, t] = self.concept_to_idx.get(prev.concept_id, 0)
                prev_d[0, t] = float(prev.difficulty)
                prev_y[0, t] = 1.0 if prev.correct else 0.0

        last = seq_len - 1
        curr_c[0, last] = self.concept_to_idx.get(next_concept_id, 0)
        curr_d[0, last] = float(next_difficulty)
        if history:
            prev = history[-1]
            prev_c[0, last] = self.concept_to_idx.get(prev.concept_id, 0)
            prev_d[0, last] = float(prev.difficulty)
            prev_y[0, last] = 1.0 if prev.correct else 0.0

        logits = self.session.run(
            None,
            {
                "prev_concepts": prev_c,
                "prev_difficulties": prev_d,
                "prev_correct": prev_y,
                "curr_concepts": curr_c,
                "curr_difficulties": curr_d,
            },
        )[0]
        logit = float(logits[0, last])
        return 1.0 / (1.0 + math.exp(-max(-35.0, min(35.0, logit))))
