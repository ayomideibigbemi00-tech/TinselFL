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
python -m tinsel_fl.experiment --seeds 5 --min-answers 10 --noise-sd 1.0
```

## Results (5 seeds, JSS1 Mathematics, 752 questions)

Difficulty error is the mean gap between the `d` a school would use and the
true `d`, over the questions its learners answered (0 to 1 scale). Federated
here uses the default safeguard: a school shares a question only after 10
answers, no noise.

| School | Learners | Authored | Local only | Centralised | Federated |
| --- | ---: | ---: | ---: | ---: | ---: |
| school-a | 25 | 0.149 | 0.114 | 0.053 | 0.055 |
| school-c | 60 | 0.148 | 0.102 | 0.055 | 0.060 |
| school-e | 150 | 0.145 | 0.096 | 0.066 | 0.076 |
| school-h | 600 | 0.145 | 0.097 | 0.078 | 0.090 |

Federated settings compared (difficulty error, smallest to largest school):

| Federated setting | Error range | Rounds | Numbers sent (all schools) |
| --- | --- | ---: | ---: |
| No safeguards (min 1, no noise) | 0.053 to 0.078, same as centralised | 36 | 154,978 |
| Min 10 answers, no noise | 0.055 to 0.090 | 35 | 80,740 |
| Min 10 answers, noise sd 1.0 | 0.056 to 0.092 | 100 | 228,180 |

Badly mislabelled questions spotted (recall): local only 19% to 42% across
schools, centralised 48% to 73%, federated (min 10) 44% to 74%. Flags that
were right (precision): local only 64% to 88%, centralised about 75%,
federated (min 10) about 80%. Full tables: run the commands above.

What this shows, within the simulation:

- **Federated gets nearly all of the benefit of pooling without moving raw
  answers.** With no safeguards it matches centralised exactly, as the maths
  says it should. The minimum-answers rule costs a little accuracy (most for
  large schools, which hold back their rarely answered questions) and halves
  the data sent. Noise at sd 1.0 costs very little more, but the rounds then
  never settle and all 100 run.
- **Pooling helps a lot.** Centralised and federated calibration roughly halve
  the difficulty error for small schools, and for the two smallest they spot
  three to four times as many mislabelled questions as local only.
- **Large schools gain less, but still gain.** Even a 600-learner school
  answers many questions only a handful of times, because the picker keeps
  choosing the questions nearest its target. Per-question answer counts, not
  school size, limit local calibration.
- **Better `d` does not improve mastery estimates.** Mastery error stayed at
  about 0.13 and agreement with the true "mastered" line at about 71% for all
  four approaches. With weights between 0.5 and 1.5, the estimator barely
  responds to `d`. The value of calibration is in question quality (finding
  mislabelled questions) and, still to be measured, question picking.
- **The noise is not a formal privacy guarantee.** Setting noise from a
  differential-privacy budget is future work.

## Next steps

1. Re-run learners with each approach's `d` to measure question picking and
   recommendations, not just labels.
2. Let a school fall back to its own local estimate for questions it holds
   back under the minimum-answers rule.
3. Only if the results justify it: an offline dry run on real school
   databases that reports suspect questions. No live `d` changes without
   approval.
