# TinselFL-Edu — Technical Benchmark & Portfolio Summary

A concise, reproducible summary of the privacy-preserving Federated Learning
and On-Device Edge AI systems built in **TinselFL-Edu** on consumer hardware
(**Intel i7-11850H, 32 GB RAM, NVIDIA RTX A2000 Laptop GPU 4 GB VRAM**).

---

## 1. System Architecture

```text
┌─────────────────────────────────────────────────────────────────────────┐
│  School Edge Node ("School-in-a-Box")           [Isolated per school]   │
│                                                                         │
│  Local SQLite DB (WAL) ──► EdgeWorker (tinsel_fl.edge_worker)           │
│   • questions                • Local Rasch ability Newton step          │
│   • responses                • Clipped per-question (grad, curv) sums   │
│   • interactions             • Formal (ε, δ)-DP Gaussian noise (zCDP)   │
│                              • Offline EdgeKTModel (63 KB INT8 ONNX)    │
└───────────────────────────────────────┬─────────────────────────────────┘
                                        │ HTTP POST /fl/v1/updates
                                        │ ONLY clipped, DP-noised aggregates
                                        │ (zero learner IDs / raw answers)
                                        ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  Federated Coordinator (tinsel_fl.coordinator_api)                      │
│   • Strict Pydantic schemas (extra="forbid", allow_inf_nan=False)       │
│   • Bearer auth, duplicate-round protection, min_answers enforcement    │
│   • Aggregates sums across schools → Newton logit step → shared d map   │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Federated Question-Difficulty Calibration & Downstream Impact

Evaluated across **8 heterogeneous schools** (25 to 600 learners, 1,000 to
24,000 answers each) on the real **NERDC JSS1 Mathematics** curriculum (752
fixed-bank questions, 3 seeds, `min_answers = 10`, local fallback enabled).
Calibrated difficulties are evaluated both on label error and on a **paired
fresh cohort** run through the real adaptive engine
(`recommend_next_concept` → `adjust_difficulty` → `select_adaptive_question`).

| School | Learners | Difficulty Error (Authored → Local → **Federated** → Cent.) | Adaptive Picking Error (Authored → Local → **Federated** → Cent.) | In-Zone Rate (Authored → **Federated**) |
| --- | ---: | --- | --- | --- |
| `school-a` | 25 | `0.136 → 0.112 → 0.054 → 0.052` | `0.229 → 0.218 → 0.196 → 0.196` | `50% → 50%` |
| `school-c` | 60 | `0.138 → 0.104 → 0.062 → 0.057` | `0.209 → 0.201 → 0.179 → 0.177` | `53% → 55%` |
| `school-e` | 150 | `0.140 → 0.099 → 0.076 → 0.066` | `0.206 → 0.181 → 0.175 → 0.175` | `55% → 56%` |
| `school-h` | 600 | `0.141 → 0.095 → 0.084 → 0.077` | `0.197 → 0.174 → 0.167 → 0.165` | `55% → 58%` |

**Key findings:**
- **14–15% reduction in adaptive picking error** across every school size,
  matching centralised pooling without ever moving raw learner responses.
- **Local fallback** for `min_answers` held-back questions closes half the
  remaining gap between federated and centralised on large schools
  (`school-h`: `0.090 → 0.084` vs `0.077` centralised).

---

## 3. Formal $(\varepsilon, \delta)$-Differential Privacy Trade-Off (zCDP Composition)

Implemented in `src/tinsel_fl/privacy.py` using exact zero-Concentrated
Differential Privacy (Bun & Steinke 2016) composition across a fixed 20-round
budget (`delta = 1e-5`, `min_answers = 10`, `local_fallback = on`, 3 seeds):

| Privacy Budget ($\varepsilon$) | Noise Multiplier $z$ | Rounds | Mean Diff Error | Small School (`a`) | Large School (`h`) | Picking Error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| $\varepsilon = 0.5$ | 61.35 | 20 | 0.305 | 0.319 | 0.273 | 0.230 |
| $\varepsilon = 1$ | 30.99 | 20 | 0.244 | 0.236 | 0.227 | 0.221 |
| $\varepsilon = 2$ | 15.81 | 20 | 0.183 | 0.156 | 0.180 | 0.193 |
| $\varepsilon = 4$ | 8.20 | 20 | 0.135 | 0.105 | 0.140 | 0.180 |
| **$\varepsilon = 8$** | **4.37** | **20** | **0.105** | **0.075** | **0.115** | **0.176** |
| $\infty$ (no DP) | - | 35 | 0.072 | 0.054 | 0.084 | 0.175 |

**Key finding:** At $\varepsilon = 8$ (and $\varepsilon = 4$ for small schools),
formal DP beats authored labels (`0.138`) and preserves nearly the entire
downstream picking gain (`0.176` vs `0.175` non-DP). At $\varepsilon \le 2$,
independent per-school noise variance scales with $\sqrt{M \cdot T}$,
quantitatively motivating secure aggregation or shorter round budgets.

---

## 4. On-Device Edge AI: PyTorch → ONNX FP32 → INT8 Quantization

Compact 1-layer **Causal Self-Attention + FFN** Knowledge Tracing network
(`EdgeDKT`, **42,177 parameters**) trained in PyTorch on an **NVIDIA RTX A2000
(4 GB VRAM)** in **3.17 seconds** (35 epochs, 1,615 learners, 64,600
interactions, strict learner-disjoint split; evaluated on 243 held-out test
learners / 9,720 interactions):

| Runtime | Model Size (KB) | p50 Latency (ms) | p95 Latency (ms) | Batch-64 Throughput (learners/s) | ROC-AUC | Accuracy | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PyTorch FP32 (CPU) | 170.9 | 0.677 | 0.777 | 28,500 | 0.7775 | 70.95% | 0.1898 |
| PyTorch FP32 (RTX A2000 GPU) | 170.9 | 0.947 | 1.698 | 77,906 | 0.7775 | 70.95% | 0.1898 |
| ONNX Runtime FP32 (CPU, 1T) | 173.5 | 0.149 | 0.167 | 11,030 | 0.7775 | 70.95% | 0.1898 |
| **ONNX Runtime INT8 (CPU, 1T)** | **63.4** | **0.149** | **0.172** | **12,335** | **0.7776** | **70.78%** | **0.1899** |

**Key findings:**
- **2.74× model size compression** (`173.5 KB → 63.4 KB`) with **zero ROC-AUC
  loss** (`0.7775 → 0.7776`, mean probability drift `0.00625`).
- **4.54× faster single-learner CPU inference** than PyTorch CPU (`0.149 ms`
  vs `0.677 ms` p50), running completely offline via `EdgeKTModel` with zero
  PyTorch dependency at deployment time.

---

## 5. Reproduction Commands

```powershell
# Phase 1: Federated calibration + downstream picking + (ε, δ)-DP sweep
python -m tinsel_fl.experiment --seeds 3 --downstream
python -m tinsel_fl.experiment --seeds 3 --dp-sweep --downstream

# Phase 2: Multi-school School-in-a-Box HTTP sync (Docker Compose or pytest)
python -m pytest tests/test_fl_edge_sync.py
python deploy/fl/seed_demo.py
docker compose -f deploy/fl/docker-compose.fl.yml up --build -d coordinator
docker compose -f deploy/fl/docker-compose.fl.yml up edge-school-a edge-school-b edge-school-c

# Phase 3: Edge-DKT GPU training, ONNX FP32 -> INT8 export & benchmark
.\.venv-edge\Scripts\python.exe -m tinsel_fl.edge_ai.train_export --output-dir data/edge_ai --epochs 35
```
