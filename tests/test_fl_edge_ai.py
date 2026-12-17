"""Tests for Phase 3 On-Device Edge AI (Edge-DKT PyTorch -> ONNX -> INT8)."""

from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
ort = pytest.importorskip("onnxruntime")

from tinsel_fl.edge_ai.dataset import build_kt_dataset
from tinsel_fl.edge_ai.inference import EdgeKTModel, HistoryStep
from tinsel_fl.edge_ai.model import EdgeDKT
from tinsel_fl.edge_ai.train_export import train_and_benchmark
from tinsel_fl.simulation import SchoolSpec


def test_dataset_splits_are_learner_disjoint_and_causal():
    ds = build_kt_dataset(
        schools=(SchoolSpec("s1", 30, 0.0), SchoolSpec("s2", 30, 0.2)),
        answers_per_learner=10,
        seed=7,
    )
    assert ds.train.num_learners + ds.val.num_learners + ds.test.num_learners == 60
    assert ds.train.prev_concepts[:, 0].sum() == 0
    assert (ds.train.prev_correct[:, 0] == 0.5).all()
    # Step t's prev_correct equals step t-1's target (no future leakage).
    assert (ds.train.prev_correct[:, 1:] == ds.train.targets[:, :-1]).all()


def test_train_export_quantize_and_edge_inference(tmp_path: Path):
    summary = train_and_benchmark(
        output_dir=tmp_path,
        epochs=2,
        seed=11,
    )

    fp32_path = tmp_path / "edge_dkt_fp32.onnx"
    int8_path = tmp_path / "edge_dkt_int8.onnx"
    vocab_path = tmp_path / "vocab.json"

    assert fp32_path.exists()
    assert int8_path.exists()
    assert vocab_path.exists()
    assert int8_path.stat().st_size < fp32_path.stat().st_size
    assert summary["fp32_to_int8_size_ratio"] > 1.5
    assert summary["mean_prob_drift"] < 0.05

    # Verify offline EdgeKTModel inference (zero PyTorch required at runtime).
    edge = EdgeKTModel(int8_path, vocab_path)
    first_concept = next(iter(edge.concept_to_idx))
    p_cold = edge.predict_next_correct([], first_concept, 0.5)
    p_warm = edge.predict_next_correct(
        [
            HistoryStep(first_concept, 0.4, True),
            HistoryStep(first_concept, 0.6, True),
        ],
        first_concept,
        0.5,
    )
    assert 0.0 < p_cold < 1.0
    assert 0.0 < p_warm < 1.0


def test_edge_dkt_forward_shape():
    model = EdgeDKT(num_concepts=20)
    pc = torch.zeros((4, 8), dtype=torch.long)
    pd = torch.full((4, 8), 0.5)
    py = torch.full((4, 8), 0.5)
    cc = torch.ones((4, 8), dtype=torch.long)
    cd = torch.full((4, 8), 0.5)
    out = model(pc, pd, py, cc, cd)
    assert out.shape == (4, 8)
