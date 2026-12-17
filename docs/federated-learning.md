# Federated learning: question difficulty (simulation)

Status: **simulation only.** Nothing here runs in the live product, reads a
real school database or changes a question's difficulty. Federated rounds are
built and tested on simulated schools only.

## Why question difficulty

Every question has a difficulty `d` from 0 (easy) to 1 (hard), set by an
author or the AI generator. The mastery estimator weights answers by it
(correct: `0.5 + d`, incorrect: `1.5 - d`) and the question picker aims at a
target `d`. A wrong `d` therefore feeds wrong numbers into both. Answers can
correct `d`, but one school rarely has enough answers per question. Pooling
learning across schools, without pooling learners' answers, is what federated
learning would add.

The mastery estimator itself is unchanged. Calibration only proposes better
`d` values for it.

## How the simulation works

`src/tinsel_fl` is a separate package on top of the core engine. The engine
and the API never import it.

1. **Simulated schools** (`simulation.py`). Eight schools of 25 to 600
   learners with different average ability. Every learner has a hidden true
   ability per concept; every question has a hidden true difficulty: the
   authored `d` plus an authoring error, and 10% of questions badly
   mislabelled. Learners answer 40 questions each through the real
   recommender, `adjust_difficulty` and `select_adaptive_question`, which use
   the authored `d`, as the live system does.
2. **Calibration** (`calibration.py`). A Rasch model,
   `P(correct) = 1 / (1 + exp(-(ability - b)))`, fitted with priors: each
   question's `b` is pulled towards its authored `d`, each learner's ability
   towards 0. The question step is written as per-question sums of gradient
   and curvature, which add up across schools. That is what a federated round
   will exchange instead of raw answers.
3. **Federated rounds** (`federated.py`). Each round the coordinator sends
   the current shared difficulties; each school updates its own learners'
   abilities and sends back, per question, only three numbers (gradient,
   curvature, answer count). A school shares a question only after
   `min_answers` answers (default 10) and can add random noise. The
   coordinator adds the numbers up and updates each question. Raw answers and
   learner abilities never leave a school.
4. **Evaluation** (`evaluation.py`). Four ways of choosing `d`: authored (as
   today), local only (each school calibrates from its own answers),
   centralised (all raw answers pooled; an upper bound for the experiment,
   never done in the product) and federated.

All assumptions are invented and the results depend on them. They are listed
at the top of `simulation.py`.

Run it from the repository root:

```
python -m tinsel_fl.experiment --seeds 5 --output report.md
python -m tinsel_fl.experiment --seeds 3 --downstream
python -m tinsel_fl.experiment --seeds 3 --epsilon 4.0 --downstream
python -m tinsel_fl.experiment --seeds 3 --dp-sweep --downstream
```

## Results (Phase 1: local fallback, downstream picking & formal DP)

### 1. Local fallback & downstream adaptive question picking (3 seeds, JSS1 Mathematics)

When a school holds back a rarely answered question under `min_answers = 10`,
it now falls back to its own local calibrated `d` rather than the raw authored
`d`. On a paired fresh cohort of learners run through the real engine
(`recommend_next_concept` → `adjust_difficulty` → `select_adaptive_question`),
federated calibration cuts adaptive picking error (`mean |target d - true d|`)
across every school and closely matches centralised calibration:

| School | Learners | Diff error (Authored → Local → Fed → Cent) | Picking error (Authored → Local → Fed → Cent) | In-zone rate (Authored → Fed) |
| --- | ---: | --- | --- | --- |
| school-a | 25 | `0.136 → 0.112 → 0.054 → 0.052` | `0.229 → 0.218 → 0.196 → 0.196` | `50% → 50%` |
| school-c | 60 | `0.138 → 0.104 → 0.062 → 0.057` | `0.209 → 0.201 → 0.179 → 0.177` | `53% → 55%` |
| school-e | 150 | `0.140 → 0.099 → 0.076 → 0.066` | `0.206 → 0.181 → 0.175 → 0.175` | `55% → 56%` |
| school-h | 600 | `0.141 → 0.095 → 0.084 → 0.077` | `0.197 → 0.174 → 0.167 → 0.165` | `55% → 58%` |

* **Local fallback helps large schools most:** `school-h`'s federated difficulty
  error drops from `0.090` (authored fallback) to `0.084` (local fallback),
  closing half the remaining gap to centralised (`0.077`).
* **Downstream question picking improves everywhere:** Adaptive picking error
  drops by **14–15%** from authored (`0.229 → 0.196` for `school-a`;
  `0.197 → 0.167` for `school-h`), and the share of questions landing in the
  productive zone (`true P(correct) ∈ [0.35, 0.85]`) rises by up to +3 points.

### 2. Formal $(\varepsilon, \delta)$-Differential Privacy sweep (record-level, $\delta = 10^{-5}$, 3 seeds)

`src/tinsel_fl/privacy.py` implements clipped per-question gradient/curvature
updates with Gaussian noise calibrated via exact **zCDP multi-round
composition** (Bun & Steinke 2016) over a fixed round budget (`max_rounds = 20`,
`min_answers = 10`, `local_fallback = on`):

| Privacy budget ($\varepsilon$) | Noise $z$ | Rounds | Mean diff error | Small school (`a`) | Large school (`h`) | Picking error | In-zone rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| $\varepsilon = 0.5$ | 61.35 | 20 | 0.305 | 0.319 | 0.273 | 0.230 | 53% |
| $\varepsilon = 1$ | 30.99 | 20 | 0.244 | 0.236 | 0.227 | 0.221 | 54% |
| $\varepsilon = 2$ | 15.81 | 20 | 0.183 | 0.156 | 0.180 | 0.193 | 54% |
| $\varepsilon = 4$ | 8.20 | 20 | 0.135 | 0.105 | 0.140 | 0.180 | 54% |
| $\varepsilon = 8$ | 4.37 | 20 | 0.105 | 0.075 | 0.115 | 0.176 | 55% |
| $\infty$ (no DP) | - | 35 | 0.072 | 0.054 | 0.084 | 0.175 | 55% |

* **Practical privacy-utility frontier:** At $\varepsilon = 8$ (and for small
  schools at $\varepsilon = 4$), formal record-level DP still beats authored
  difficulties and preserves nearly all of the downstream picking-error gain
  (`0.176` vs `0.175` non-DP federated, vs `0.206` authored).
* **Tight budgets ($\varepsilon \le 2$) expose the per-school noise floor:**
  Because each of the 8 schools adds independent local Gaussian noise on every
  round, variance scales with $\sqrt{M \cdot T}$. Achieving strong utility at
  $\varepsilon \le 2$ requires either fewer rounds or secure aggregation (so
  noise is added once to the cross-school sum rather than per school).

## Phase 2: School-in-a-Box Edge Node & Coordinator

The edge-sync runtime decouples each school's local SQLite database from the
coordinator over HTTP:

- **`src/tinsel_fl/sqlite_source.py`**: reads fixed-bank `questions` and
  `interactions` from a school's SQLite database without exporting learner IDs
  or raw answers.
- **`src/tinsel_fl/coordinator_api.py`**: standalone FastAPI service
  (`/fl/v1/round`, `/fl/v1/updates`, `/fl/v1/aggregate`, `/fl/v1/difficulties`)
  with strict schemas (`extra="forbid"`) and bearer-token auth.
- **`src/tinsel_fl/edge_worker.py`**: offline-capable school edge worker that
  computes local Rasch ability updates + clipped, $(\varepsilon, \delta)$-DP
  noised per-question sums, posts only those aggregates, and writes merged
  calibrated difficulties (with local fallback) to JSON.
- **`deploy/fl/Dockerfile.edge` & `deploy/fl/docker-compose.fl.yml`**:
  1 coordinator + 3 isolated school edge containers, each mounting only its
  own school's SQLite file read-only:

```powershell
python deploy/fl/seed_demo.py
docker compose -f deploy/fl/docker-compose.fl.yml up --build --abort-on-container-exit
```

## Next steps

1. **Phase 3 (On-Device Edge AI):** Train a compact PyTorch knowledge-tracing /
   difficulty model on GPU, export to ONNX, quantize to INT8, and benchmark
   FP32 vs INT8 size, latency, and accuracy.
2. **Phase 4 (Portfolio & Production Polish):** Update `README.md` and publish
   a concise reproducible benchmark summary.
3. **Offline dry run on real school databases** before any live `d` changes.
