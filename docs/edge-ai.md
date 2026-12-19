# On-Device Edge AI: Quantized Deep Knowledge Tracing (Edge-DKT)

Status: **prototype, trained and tested on simulated learners only.** It runs
offline on CPU via ONNX Runtime (`src/tinsel_fl/edge_ai/inference.py`, no
PyTorch needed at inference time).

What this does and does not show:

- **Simulated data.** Every learner and answer comes from
  `tinsel_fl.simulation`, which generates answers from a simple ability-minus-
  difficulty model. The ROC-AUC below measures how well the network recovers
  that simulator, not how well it predicts real Nigerian learners.
- **No baseline yet.** It has not been compared with Tinsel's current mastery
  estimator or with a plain Rasch/logistic model on the same split, so there
  is no evidence yet that it is better than what the product already does.
  The mastery estimator stays unchanged until such a comparison is done.
- **Not wired in.** Nothing in the product, the API or the School-in-a-Box
  edge worker uses this model yet.
- **Not checked by CI.** CI does not install PyTorch, so
  `tests/test_fl_edge_ai.py` is skipped there. The numbers below were measured
  on the author's laptop and have not been re-run independently.

## Architecture

`EdgeDKT` (`src/tinsel_fl/edge_ai/model.py`) is a compact 1-layer **Causal
Self-Attention + FFN** (SAKT-lite) knowledge-tracing network (**42,177
parameters**):

- At step $t$, previous interaction features
  `[embed(prev_concept_t), prev_difficulty_t, prev_correct_t]` are projected
  into a 64-dim hidden space and passed through 4-head causal self-attention
  and a 2-layer FFN (strictly masked so step $t$ never sees $y_t$).
- The target question `[embed(curr_concept_t), curr_difficulty_t]` is
  concatenated with the causal state and mapped to the next-step correctness
  logit $P(y_t = 1)$.
- Because all sequence-modeling weights live in standard `Linear` / `MatMul`
  operators (rather than opaque RNN cells), dynamic INT8 quantization
  compresses almost the entire model cleanly.

## Reproducing the Benchmark

```powershell
# Optional isolated GPU environment (keeps the zero-dependency core .venv clean)
py -3.14 -m venv .venv-edge
.\.venv-edge\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cu128
.\.venv-edge\Scripts\python.exe -m pip install onnx onnxruntime onnxscript numpy -e . --no-deps

# Train on GPU, export FP32 ONNX, quantize to INT8 ONNX, and benchmark
.\.venv-edge\Scripts\python.exe -m tinsel_fl.edge_ai.train_export --output-dir data/edge_ai --epochs 35
```

## Benchmark Results (NVIDIA RTX A2000 4 GB + Intel i7-11850H)

- **Dataset:** NERDC JSS1 Mathematics (`tinsel_fl.simulation`, 1,615 learners,
  40 answers/learner, strict learner-disjoint 70 / 15 / 15 split; 243 held-out
  test learners / 9,720 interactions).
- **Training time:** **3.17 seconds** (35 epochs on NVIDIA RTX A2000 Laptop GPU).
- **FP32 → INT8 compression:** **2.74× smaller** (`173.5 KB → 63.4 KB`), with
  mean probability drift `0.00625` (max `0.02690`) and virtually identical
  ROC-AUC (`0.7775 → 0.7776`).
- **Single-learner CPU latency:** **0.149 ms p50** (`0.172 ms` p95) on 1 CPU
  thread, 4.54× faster than PyTorch CPU (`0.677 ms`). The speed-up comes from
  ONNX Runtime, not from INT8: the FP32 ONNX model is just as fast. INT8's
  gain is size.

| Runtime | Size (KB) | p50 (ms) | p95 (ms) | Batch-64 (learners/s) | ROC-AUC | Accuracy | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PyTorch FP32 (CPU) | 170.9 | 0.677 | 0.777 | 28,500 | 0.7775 | 70.95% | 0.1898 |
| PyTorch FP32 (NVIDIA RTX A2000 Laptop GPU) | 170.9 | 0.947 | 1.698 | 77,906 | 0.7775 | 70.95% | 0.1898 |
| ONNX Runtime FP32 (CPU) | 173.5 | 0.149 | 0.167 | 11,030 | 0.7775 | 70.95% | 0.1898 |
| ONNX Runtime INT8 (CPU) | 63.4 | 0.149 | 0.172 | 12,335 | 0.7776 | 70.78% | 0.1899 |

## Offline Edge Inference

```python
from tinsel_fl.edge_ai.inference import EdgeKTModel, HistoryStep

model = EdgeKTModel("data/edge_ai/edge_dkt_int8.onnx", "data/edge_ai/vocab.json")
prob = model.predict_next_correct(
    history=[HistoryStep("jss1_place_value", 0.4, True)],
    next_concept_id="jss1_place_value",
    next_difficulty=0.6,
)
```
