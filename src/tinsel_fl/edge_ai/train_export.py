"""Train Edge-DKT in PyTorch (CUDA/CPU), export to ONNX, quantize INT8 & benchmark.

python -m tinsel_fl.edge_ai.train_export --output-dir data/edge_ai
"""

import argparse
import json
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import onnxruntime as ort
import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from torch import nn

from .dataset import DEFAULT_CURRICULUM, KTSplit, build_kt_dataset
from .model import EdgeDKT


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -35.0, 35.0)))


def _roc_auc(y_true: np.ndarray, y_score: np.ndarray) -> float:
    """Exact ROC-AUC via Mann-Whitney U rank statistic (no sklearn needed)."""

    y_true = y_true.astype(np.int64)
    pos = int(y_true.sum())
    neg = len(y_true) - pos
    if pos == 0 or neg == 0:
        return 0.5

    order = np.argsort(y_score, kind="mergesort")
    sorted_scores = y_score[order]
    sorted_labels = y_true[order]

    # Average ranks for ties.
    ranks = np.empty(len(sorted_scores), dtype=np.float64)
    i = 0
    while i < len(sorted_scores):
        j = i + 1
        while j < len(sorted_scores) and sorted_scores[j] == sorted_scores[i]:
            j += 1
        avg_rank = 0.5 * (i + 1 + j)
        ranks[i:j] = avg_rank
        i = j

    pos_rank_sum = float(ranks[sorted_labels == 1].sum())
    return (pos_rank_sum - pos * (pos + 1) / 2.0) / (pos * neg)


def _eval_metrics(probs: np.ndarray, split: KTSplit) -> dict[str, float]:
    valid = split.mask > 0.5
    p = probs[valid]
    y = split.targets[valid]
    return {
        "roc_auc": float(_roc_auc(y, p)),
        "accuracy": float(((p >= 0.5) == (y >= 0.5)).mean()),
        "brier": float(((p - y) ** 2).mean()),
    }


def _to_tensors(split: KTSplit, device: torch.device) -> tuple[torch.Tensor, ...]:
    return (
        torch.from_numpy(split.prev_concepts).to(device),
        torch.from_numpy(split.prev_difficulties).to(device),
        torch.from_numpy(split.prev_correct).to(device),
        torch.from_numpy(split.curr_concepts).to(device),
        torch.from_numpy(split.curr_difficulties).to(device),
        torch.from_numpy(split.targets).to(device),
        torch.from_numpy(split.mask).to(device),
    )


def _predict_torch(model: EdgeDKT, split: KTSplit, device: torch.device) -> np.ndarray:
    model.eval()
    prev_c, prev_d, prev_y, curr_c, curr_d, _, _ = _to_tensors(split, device)
    with torch.no_grad():
        logits = model(prev_c, prev_d, prev_y, curr_c, curr_d)
        return torch.sigmoid(logits).cpu().numpy()


def _predict_ort(session: ort.InferenceSession, split: KTSplit) -> np.ndarray:
    logits = session.run(
        None,
        {
            "prev_concepts": split.prev_concepts,
            "prev_difficulties": split.prev_difficulties,
            "prev_correct": split.prev_correct,
            "curr_concepts": split.curr_concepts,
            "curr_difficulties": split.curr_difficulties,
        },
    )[0]
    return _sigmoid(logits)


def _benchmark_latency_ms(fn, warmup: int = 20, runs: int = 200) -> tuple[float, float]:
    for _ in range(warmup):
        fn()
    times: list[float] = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000.0)
    arr = np.array(times, dtype=np.float64)
    return float(np.percentile(arr, 50)), float(np.percentile(arr, 95))


@dataclass(frozen=True)
class RuntimeBenchmark:
    runtime: str
    size_kb: float
    p50_ms: float
    p95_ms: float
    batch64_learners_per_sec: float
    roc_auc: float
    accuracy: float
    brier: float


def train_and_benchmark(
    curriculum_dir: Path = DEFAULT_CURRICULUM,
    output_dir: Path = Path("data/edge_ai"),
    epochs: int = 30,
    batch_size: int = 64,
    lr: float = 3e-3,
    seed: int = 2026,
) -> dict:
    """Train Edge-DKT, export FP32 & INT8 ONNX, and benchmark all runtimes."""

    output_dir.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(seed)
    np.random.seed(seed)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    device_name = torch.cuda.get_device_name(0) if device.type == "cuda" else "CPU"

    dataset = build_kt_dataset(curriculum_dir=curriculum_dir, seed=seed)
    model = EdgeDKT(num_concepts=len(dataset.concept_to_idx)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)
    loss_fn = nn.BCEWithLogitsLoss(reduction="none")

    tr_pc, tr_pd, tr_py, tr_cc, tr_cd, tr_y, tr_m = _to_tensors(dataset.train, device)
    n_train = dataset.train.num_learners

    best_auc = -1.0
    best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    train_start = time.perf_counter()

    for _ in range(epochs):
        model.train()
        perm = torch.randperm(n_train, device=device)
        for start in range(0, n_train, batch_size):
            idx = perm[start : start + batch_size]
            optimizer.zero_grad(set_to_none=True)
            logits = model(tr_pc[idx], tr_pd[idx], tr_py[idx], tr_cc[idx], tr_cd[idx])
            losses = loss_fn(logits, tr_y[idx]) * tr_m[idx]
            loss = losses.sum() / tr_m[idx].sum().clamp_min(1.0)
            loss.backward()
            optimizer.step()
        scheduler.step()

        val_probs = _predict_torch(model, dataset.val, device)
        val_auc = _eval_metrics(val_probs, dataset.val)["roc_auc"]
        if val_auc > best_auc:
            best_auc = val_auc
            best_state = {
                k: v.detach().cpu().clone() for k, v in model.state_dict().items()
            }

    if device.type == "cuda":
        torch.cuda.synchronize()
    train_seconds = time.perf_counter() - train_start

    model.load_state_dict(best_state)
    pt_path = output_dir / "edge_dkt.pt"
    torch.save(best_state, pt_path)

    vocab_path = output_dir / "vocab.json"
    vocab_path.write_text(
        json.dumps(dataset.concept_to_idx, indent=2), encoding="utf-8"
    )

    # Export FP32 ONNX on CPU with dynamic batch & sequence axes.
    cpu_model = EdgeDKT(num_concepts=len(dataset.concept_to_idx)).cpu()
    cpu_model.load_state_dict(best_state)
    cpu_model.eval()

    fp32_onnx_path = output_dir / "edge_dkt_fp32.onnx"
    dummy = (
        torch.zeros((1, dataset.max_len), dtype=torch.long),
        torch.full((1, dataset.max_len), 0.5, dtype=torch.float32),
        torch.full((1, dataset.max_len), 0.5, dtype=torch.float32),
        torch.ones((1, dataset.max_len), dtype=torch.long),
        torch.full((1, dataset.max_len), 0.5, dtype=torch.float32),
    )
    torch.onnx.export(
        cpu_model,
        dummy,
        str(fp32_onnx_path),
        input_names=[
            "prev_concepts",
            "prev_difficulties",
            "prev_correct",
            "curr_concepts",
            "curr_difficulties",
        ],
        output_names=["logits"],
        dynamic_axes={
            "prev_concepts": {0: "batch", 1: "seq"},
            "prev_difficulties": {0: "batch", 1: "seq"},
            "prev_correct": {0: "batch", 1: "seq"},
            "curr_concepts": {0: "batch", 1: "seq"},
            "curr_difficulties": {0: "batch", 1: "seq"},
            "logits": {0: "batch", 1: "seq"},
        },
        opset_version=17,
        dynamo=False,
    )

    # Dynamic INT8 quantization (weights quantized to 8-bit integers).
    int8_onnx_path = output_dir / "edge_dkt_int8.onnx"
    quantize_dynamic(
        model_input=str(fp32_onnx_path),
        model_output=str(int8_onnx_path),
        weight_type=QuantType.QUInt8,
    )

    # Prepare single-learner and batch-64 slices from held-out test set.
    test = dataset.test
    one_slice = KTSplit(
        prev_concepts=test.prev_concepts[:1],
        prev_difficulties=test.prev_difficulties[:1],
        prev_correct=test.prev_correct[:1],
        curr_concepts=test.curr_concepts[:1],
        curr_difficulties=test.curr_difficulties[:1],
        targets=test.targets[:1],
        mask=test.mask[:1],
    )
    b64 = min(64, test.num_learners)
    batch_slice = KTSplit(
        prev_concepts=test.prev_concepts[:b64],
        prev_difficulties=test.prev_difficulties[:b64],
        prev_correct=test.prev_correct[:b64],
        curr_concepts=test.curr_concepts[:b64],
        curr_difficulties=test.curr_difficulties[:b64],
        targets=test.targets[:b64],
        mask=test.mask[:b64],
    )

    benchmarks: list[RuntimeBenchmark] = []

    # 1. PyTorch FP32 (CPU)
    pt_cpu_probs = _predict_torch(cpu_model, test, torch.device("cpu"))
    pt_cpu_m = _eval_metrics(pt_cpu_probs, test)
    p50, p95 = _benchmark_latency_ms(
        lambda: _predict_torch(cpu_model, one_slice, torch.device("cpu"))
    )
    b_p50, _ = _benchmark_latency_ms(
        lambda: _predict_torch(cpu_model, batch_slice, torch.device("cpu")),
        warmup=10,
        runs=60,
    )
    benchmarks.append(
        RuntimeBenchmark(
            runtime="PyTorch FP32 (CPU)",
            size_kb=pt_path.stat().st_size / 1024.0,
            p50_ms=p50,
            p95_ms=p95,
            batch64_learners_per_sec=b64 / (b_p50 / 1000.0),
            **pt_cpu_m,
        )
    )

    # 2. PyTorch FP32 (CUDA, if available)
    if device.type == "cuda":
        gpu_model = model.to(device).eval()
        gpu_probs = _predict_torch(gpu_model, test, device)
        gpu_m = _eval_metrics(gpu_probs, test)
        one_t = _to_tensors(one_slice, device)[:5]
        b64_t = _to_tensors(batch_slice, device)[:5]

        def _gpu_one():
            with torch.no_grad():
                gpu_model(*one_t)
            torch.cuda.synchronize()

        def _gpu_batch():
            with torch.no_grad():
                gpu_model(*b64_t)
            torch.cuda.synchronize()

        p50, p95 = _benchmark_latency_ms(_gpu_one)
        b_p50, _ = _benchmark_latency_ms(_gpu_batch, warmup=10, runs=60)
        benchmarks.append(
            RuntimeBenchmark(
                runtime=f"PyTorch FP32 ({device_name})",
                size_kb=pt_path.stat().st_size / 1024.0,
                p50_ms=p50,
                p95_ms=p95,
                batch64_learners_per_sec=b64 / (b_p50 / 1000.0),
                **gpu_m,
            )
        )

    # 3 & 4. ONNX Runtime FP32 & INT8 (CPU, 1 thread for realistic edge node)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1

    ort_fp32 = ort.InferenceSession(
        str(fp32_onnx_path), sess_options=opts, providers=["CPUExecutionProvider"]
    )
    ort_int8 = ort.InferenceSession(
        str(int8_onnx_path), sess_options=opts, providers=["CPUExecutionProvider"]
    )

    fp32_probs = _predict_ort(ort_fp32, test)
    int8_probs = _predict_ort(ort_int8, test)

    for label, sess, path, probs in (
        ("ONNX Runtime FP32 (CPU)", ort_fp32, fp32_onnx_path, fp32_probs),
        ("ONNX Runtime INT8 (CPU)", ort_int8, int8_onnx_path, int8_probs),
    ):
        metrics = _eval_metrics(probs, test)
        p50, p95 = _benchmark_latency_ms(lambda s=sess: _predict_ort(s, one_slice))
        b_p50, _ = _benchmark_latency_ms(
            lambda s=sess: _predict_ort(s, batch_slice), warmup=10, runs=60
        )
        benchmarks.append(
            RuntimeBenchmark(
                runtime=label,
                size_kb=path.stat().st_size / 1024.0,
                p50_ms=p50,
                p95_ms=p95,
                batch64_learners_per_sec=b64 / (b_p50 / 1000.0),
                **metrics,
            )
        )

    valid = test.mask > 0.5
    prob_drift = np.abs(fp32_probs[valid] - int8_probs[valid])
    summary = {
        "device": device_name,
        "parameters": cpu_model.num_parameters,
        "train_learners": dataset.train.num_learners,
        "val_learners": dataset.val.num_learners,
        "test_learners": dataset.test.num_learners,
        "test_interactions": dataset.test.num_interactions,
        "train_seconds": round(train_seconds, 2),
        "best_val_auc": round(best_auc, 4),
        "fp32_to_int8_size_ratio": round(
            fp32_onnx_path.stat().st_size / int8_onnx_path.stat().st_size, 2
        ),
        "mean_prob_drift": float(prob_drift.mean()),
        "max_prob_drift": float(prob_drift.max()),
        "benchmarks": [asdict(b) for b in benchmarks],
    }

    (output_dir / "benchmark.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


def format_markdown(summary: dict) -> str:
    lines = [
        "# Edge-DKT On-Device Benchmark (PyTorch → ONNX FP32 → ONNX INT8)",
        "",
        (
            f"- **Training device:** {summary['device']} "
            f"({summary['train_seconds']:.2f}s for {summary['parameters']:,} parameters)"
        ),
        (
            f"- **Held-out test split:** {summary['test_learners']} learners "
            f"({summary['test_interactions']:,} interactions, learner-disjoint)"
        ),
        (
            f"- **INT8 compression:** {summary['fp32_to_int8_size_ratio']:.2f}× smaller "
            f"(mean prob drift `{summary['mean_prob_drift']:.5f}`, "
            f"max `{summary['max_prob_drift']:.5f}`)"
        ),
        "",
        "| Runtime | Size (KB) | p50 (ms) | p95 (ms) | Batch-64 (learners/s) | ROC-AUC | Accuracy | Brier |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in summary["benchmarks"]:
        lines.append(
            f"| {row['runtime']} | {row['size_kb']:.1f} | {row['p50_ms']:.3f} | "
            f"{row['p95_ms']:.3f} | {row['batch64_learners_per_sec']:,.0f} | "
            f"{row['roc_auc']:.4f} | {row['accuracy']:.2%} | {row['brier']:.4f} |"
        )
    lines.append("")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Train, export & benchmark Edge-DKT")
    parser.add_argument("--curriculum", type=Path, default=DEFAULT_CURRICULUM)
    parser.add_argument("--output-dir", type=Path, default=Path("data/edge_ai"))
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args(argv)

    summary = train_and_benchmark(
        curriculum_dir=args.curriculum,
        output_dir=args.output_dir,
        epochs=args.epochs,
        seed=args.seed,
    )
    print(format_markdown(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
