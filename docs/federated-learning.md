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

## Results (simulated schools only)

Every number below comes from simulated schools and learners on the real JSS1
Mathematics question bank, from a fresh run of the commands above on
2026-12-19 (seeds 2026 to 2028). Re-running gives the same numbers on the same
code and curriculum. Earlier versions of this page quoted numbers that no
longer matched the code, and a privacy table built on accounting that was
not sound; both are replaced here.

### 1. Without differential privacy

`python -m tinsel_fl.experiment --seeds 3 --downstream`. A school holds back a
question until it has `min_answers = 10` answers and then uses its own local
calibration for it (local fallback). A fresh cohort of learners is then run
through the real engine (`recommend_next_concept` → `adjust_difficulty` →
`select_adaptive_question`) with each set of difficulties.

| School | Learners | Diff error (Authored / Local / Fed / Cent) | Picking error (Authored / Local / Fed / Cent) | In-zone rate (Authored / Fed) |
| --- | ---: | --- | --- | --- |
| school-a | 25 | `0.145 / 0.119 / 0.052 / 0.050` | `0.230 / 0.223 / 0.201 / 0.200` | `50% / 50%` |
| school-c | 60 | `0.144 / 0.109 / 0.062 / 0.057` | `0.218 / 0.204 / 0.181 / 0.182` | `53% / 54%` |
| school-e | 150 | `0.142 / 0.096 / 0.068 / 0.060` | `0.210 / 0.184 / 0.174 / 0.174` | `53% / 55%` |
| school-h | 600 | `0.142 / 0.092 / 0.081 / 0.073` | `0.200 / 0.174 / 0.164 / 0.162` | `56% / 59%` |

* Federated calibration roughly halves difficulty error against authored
  labels and lands close to centralised pooling, without moving raw answers.
* Picking error falls 13% to 21% against authored labels across the eight
  schools (13% for the smallest). Against each school calibrating on its own,
  the gain is smaller: 10% for the smallest school and 6% for the largest.
* The share of questions in the productive zone (`true P(correct)` between
  0.35 and 0.85) moves by 0 to 3 points.
* Better difficulties do **not** improve the mastery estimates themselves
  (mastery error is unchanged, about 0.13 to 0.14 in every column), because
  the estimator's weights barely respond to `d`. The value is in question
  quality and picking.

### 2. With differential privacy (learner-level, the sound guarantee)

`python -m tinsel_fl.experiment --seeds 3 --dp-sweep --downstream`.
`src/tinsel_fl/privacy.py` releases three Gaussian-noised sums per question
per round (gradient, curvature and answer count) for every question, applies
`min_answers` to the noisy count, and composes the rounds with zCDP (Bun &
Steinke 2016). Each learner counts for at most 40 questions. 20 rounds,
`delta = 1e-5`, local fallback on.

| Privacy budget (ε) | Noise z | Rounds | Mean diff error | Small school | Large school | Picking error | In-zone rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ε = 0.5 | 75.14 | 20 | 0.512 | 0.520 | 0.509 | 0.279 | 51% |
| ε = 1 | 37.96 | 20 | 0.483 | 0.477 | 0.487 | 0.267 | 52% |
| ε = 2 | 19.36 | 20 | 0.449 | 0.430 | 0.461 | 0.268 | 51% |
| ε = 4 | 10.04 | 20 | 0.383 | 0.336 | 0.411 | 0.244 | 53% |
| ε = 8 | 5.35 | 20 | 0.342 | 0.275 | 0.376 | 0.229 | 54% |
| ∞ (no DP) | - | 36 | 0.068 | 0.052 | 0.081 | 0.173 | 56% |

Authored labels score about 0.144 difficulty error and 0.208 picking error, so
**with a sound guarantee, every budget tested makes difficulties worse than
not calibrating at all.** Each school adds its own noise in every round, and
protecting a whole learner (up to 40 answers) needs about six times the noise
of protecting one answer. Ways to make private calibration useful, to test
before any real use: secure aggregation (noise added once to the cross-school
sum), far fewer rounds, a smaller per-learner cap, and damping noisy Newton
steps. The earlier table claiming ε = 8 kept nearly all the gain used
"record-level" accounting, which is not valid here: one answer also moves its
learner's refit ability, which shifts all their other contributions.

## Phase 2: School-in-a-Box edge node and coordinator (simulated schools)

The edge-sync runtime connects each school's local SQLite database to the
coordinator over HTTP. It has only been run against simulated school
databases.

- **`src/tinsel_fl/sqlite_source.py`**: reads fixed-bank `questions` and
  `interactions` from a school's SQLite database read-only, without exporting
  learner IDs or raw answers.
- **`src/tinsel_fl/coordinator_api.py`**: standalone FastAPI service
  (`/fl/v1/round`, `/fl/v1/updates`, `/fl/v1/aggregate`,
  `/fl/v1/difficulties`) with strict schemas. Every school has its own token
  (`TINSEL_FL_SCHOOL_TOKENS=school_a=...,school_b=...`) and can only submit
  under its own name; a separate `TINSEL_FL_ADMIN_TOKEN` may force
  aggregation. Submitted sums larger than an honest school could send, given
  the clipping and noise, are rejected. Only learner-level privacy is
  accepted.
- **`src/tinsel_fl/edge_worker.py`**: the school's worker. It checks the
  coordinator's privacy settings against its own policy (by default DP
  required, learner-level, ε at most 8, δ at most 1e-5; `--max-epsilon`,
  `--max-delta`, `--allow-no-dp` change that), computes the noise itself
  rather than trusting the coordinator's numbers, draws it from the operating
  system's secure random source, counts every release it sends (even ones the
  coordinator rejects), and stops at the round budget.
- **`deploy/fl/Dockerfile.edge` & `deploy/fl/docker-compose.fl.yml`**:
  1 coordinator + 3 simulated school containers, each mounting only its own
  school's SQLite file read-only. The tokens in the compose file are public
  demo values.

```powershell
python deploy/fl/seed_demo.py
docker compose -f deploy/fl/docker-compose.fl.yml up --build --abort-on-container-exit
```

### Known limitations

- **Poisoning.** The bounds check stops absurd numbers, not a careful liar: a
  school that overstates its answer counts can still send larger sums and
  pull the shared difficulties. Robust aggregation (for example, clipping each
  school's influence or a median-based step) is future work.
- **Round budget after a restart.** The edge worker counts its releases in
  memory, so a restarted worker starts counting again.
- **Floating-point noise.** Gaussian noise is sampled in floating point, which
  is not hardened against the attacks in Mironov (2012). A discrete Gaussian
  sampler would close that.
- **No secure aggregation.** The coordinator sees each school's noised sums
  separately.

## Next steps

1. **Make private calibration useful**: test secure aggregation, fewer
   rounds, a smaller per-learner cap and damped steps against the table in
   section 2. Until one of them beats authored labels under learner-level DP,
   federated calibration should not run on real learners.
2. **Edge AI** (`docs/edge-ai.md`): compare the Edge-DKT model with the
   current mastery estimator on the same data before any adoption.
3. **Offline dry run on real school databases** before any live `d` changes.
