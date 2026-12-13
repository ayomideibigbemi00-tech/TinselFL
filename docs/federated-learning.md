# Federated learning: question difficulty (simulation)

Status: **simulation only.** Nothing here runs in the live product, reads a
real school database or changes a question's difficulty. Federated rounds are
the next milestone and are not built yet.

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
3. **Evaluation** (`evaluation.py`). Three ways of choosing `d`: authored (as
   today), local only (each school calibrates from its own answers) and
   centralised (all raw answers pooled; an upper bound for the experiment,
   never done in the product).

All assumptions are invented and the results depend on them. They are listed
at the top of `simulation.py`.

Run it from the repository root:

```
python -m tinsel_fl.experiment --seeds 5 --output report.md
```

## First results (5 seeds, JSS1 Mathematics, 752 questions)

Difficulty error is the mean gap between the `d` a school would use and the
true `d`, over the questions its learners answered (0 to 1 scale).

| School | Learners | Authored | Local only | Centralised |
| --- | ---: | ---: | ---: | ---: |
| school-a | 25 | 0.149 | 0.114 | 0.053 |
| school-c | 60 | 0.148 | 0.102 | 0.055 |
| school-e | 150 | 0.145 | 0.096 | 0.066 |
| school-h | 600 | 0.145 | 0.097 | 0.078 |

Badly mislabelled questions spotted (recall): local only 19% to 42% across
schools, centralised 48% to 73%. Flags that were right (precision): local only
64% to 88%, centralised about 75%. Full tables: run the command above.

What this shows, within the simulation:

- **Pooling helps a lot.** Centralised calibration halves the difficulty error
  for small schools, and for the two smallest it spots three to four times as
  many mislabelled questions as local only.
- **Large schools gain less, but still gain.** Even a 600-learner school
  answers many questions only a handful of times, because the picker keeps
  choosing the questions nearest its target. Per-question answer counts, not
  school size, limit local calibration.
- **Better `d` does not improve mastery estimates.** Mastery error stayed at
  about 0.13 and agreement with the true "mastered" line at about 71% for all
  three approaches. With weights between 0.5 and 1.5, the estimator barely
  responds to `d`. The value of calibration is in question quality (finding
  mislabelled questions) and, still to be measured, question picking.

## Next steps

1. Federated rounds: each school computes per-question statistics from its own
   answers; a coordinator adds them up and returns new `d`. Add a minimum
   number of answers before a school shares a question's statistics, and
   optional noise. Compare with local only and centralised.
2. Re-run learners with each approach's `d` to measure question picking and
   recommendations, not just labels.
3. Only if the results justify it: an offline dry run on real school
   databases that reports suspect questions. No live `d` changes without
   approval.
