# Question templates

A question template is one question pattern that gives every learner fresh
numbers, every time. Code picks the numbers, works out the answer and writes
the step-by-step working, so the bank never runs out and every answer is
correct. No model runs while learners use Tinsel.

This page covers what is built, how it behaves for learners, the file format,
and how the format grows to Further Maths, Physics and Chemistry.

## What is built (December 2026)

- The engine: `tinsel_edu.question_templates` (core, no FastAPI). A safe
  formula language, number formats, template parsing, question generation and
  a checker.
- Storage: a `question_templates` table in each school's own database, and a
  `template_id` column on `questions` (both added to older databases on
  start-up).
- Selection: practice, the 10-question evaluation and the recommender all see
  templates alongside the fixed questions.
- Content: **448 templates covering all 218 NERDC Mathematics concepts (JSS1–SS3)** —
  108 templates for all 48 JSS1 concepts (`curricula/nerdc/jss1-mathematics/templates/`),
  64 templates for all 32 JSS2 concepts (`curricula/nerdc/jss2-mathematics/templates/`),
  62 templates for all 31 JSS3 concepts (`curricula/nerdc/jss3-mathematics/templates/`),
  76 templates for all 38 SS1 concepts (`curricula/nerdc/sss1-mathematics/templates/`),
  74 templates for all 37 SS2 concepts (`curricula/nerdc/sss2-mathematics/templates/`),
  and 64 templates for all 32 SS3 concepts (`curricula/nerdc/sss3-mathematics/templates/`).
  The 3,434 fixed questions are unchanged and still used.

Planned, not built: the AI writing templates
(`tools/generate`), and the grading extensions listed at the end.

## How learners meet template questions

- **Their own numbers.** The seed for a learner's question is a hash of the
  learner, the template and how many of its questions they have answered. Two
  learners almost never get the same numbers, so answers can't be copied.
- **Stable until answered.** Reloading the page shows the same question. A new
  one comes only after an answer.
- **Same repeat rule as fixed questions.** A template counts as one question:
  once a learner answers a question from it, the template is closed until they
  review the concept's worked examples. When it reopens they get new numbers,
  not the question they already saw (the wording and options are compared, and
  up to 25 seeds are tried to find an unseen one).
- **Stored when answered.** The question the learner saw is written to
  `questions` with the answer, so history, the evaluation results screen and
  the mastery estimate (which uses the template's difficulty) all work as
  before. These stored questions are not part of the fixed bank: they are never
  offered again.
- **Practice** picks the open question nearest the target difficulty, as
  before. On a tie a template question comes first.
- **The evaluation** still runs from easiest to hardest. Fixed questions and
  templates are ranked together by difficulty, and each of the 10 steps covers
  a stretch of that ranking; a template in the stretch is used before a fixed
  question, so each learner's evaluation has their own numbers. Its length is
  10, or fewer if the concept has fewer fixed questions plus templates.
- **A broken template is never shown.** If one fails to produce a question it
  is logged and skipped, and the learner gets a fixed question instead.
- **Answers are checked against the question shown.** The learner API only
  accepts an answer to the learner's current question from a template. An
  older one (answered in another tab, or made before the template was changed)
  gets a 409 and the app loads the next question.

Mastery estimation and the recommender thresholds are unchanged. A concept
with an open template still counts as having questions available.

## Where templates live

In a bundle, next to `topics/`:

```
curricula/nerdc/jss1-mathematics/
  curriculum.toml
  topics/...
  templates/
    01-whole-numbers.toml    [[templates]] tables, one per template
    ...
```

`templates/` is optional. The loader reads every `*.toml` there, the seed
stores them, and `python -m tinsel_edu.seed ... --refresh-content` adds,
updates and removes them (a template that is no longer in the bundle is
removed for the concepts the bundle covers; questions learners already
answered stay).

## The format

```toml
[[templates]]
id = "jss1_add_subtract_fractions_t1"     # lower case, digits, underscores
concept = "jss1_add_subtract_fractions"
difficulty = 0.4                          # 0 to 1, like fixed questions
type = "short_answer"                     # or multiple_choice, true_false
prompt = "Work out {a}/{b} + {c}/{d}. Give a fraction in lowest terms."
answer = "frac(a, b) + frac(c, d)"        # a formula
format = "fraction"                       # how the answer is written
where = ["b != d", "gcd(a, b) == 1"]      # choose again until all are true
checks = ["answer * m == top"]            # must hold, or the template is wrong
working = [                               # numbered for you; "Answer: ..." added
    "The LCM of {b} and {d} is {m}.",
    "{a}/{b} = {a * m // b}/{m} and {c}/{d} = {c * m // d}/{m}.",
    { when = "gcd(top, m) > 1", text = "Simplify by dividing by {gcd(top, m)}." },
]
# working_regular = [...]                 # optional shorter Regular-level text
# options = ["frac(a + c, b + d)", ...]   # multiple choice: wrong answers
# min_variety = 10                        # different questions needed in a check
# source = "..."  notes = "..."           # provenance, free text

[templates.vars]                          # worked out in this order
b = "randint(2, 10)"
d = "randint(2, 10)"
a = "randint(1, b - 1)"
c = "randint(1, d - 1)"
m = "lcm(b, d)"
top = "a * m // b + c * m // d"
```

- **Text** (`prompt`, `working`) holds placeholders: `{formula}` or
  `{formula:format}`. Write `{{` and `}}` for literal braces (sets).
- **Multiple choice**: `options` are formulas for the wrong answers. They are
  written in the template's `format`, shuffled with the answer, and if any two
  would read the same (or equal the same number) the values are chosen again.
- **True/false**: `answer` is a condition; it becomes `True` or `False`.
- **`where`** throws away unsuitable numbers. **`checks`** are different: they
  test the template itself, and a failing check is an error. Write checks that
  recompute the answer another way from the question's numbers, never
  `answer == answer`.

### Formulas

Formulas are parsed, never run as Python. Allowed: numbers (`0.1` is exactly
1/10), text in quotes, `True`/`False`, tuples `(a, b)`, `+ - * / // % **`
(`/` is exact), comparisons, `and`/`or`/`not`, `x if c else y`, indexing
`pair[0]`, and these functions:

| Kind | Functions |
| --- | --- |
| Random (only in `vars`) | `randint(lo, hi[, step])`, `choice(...)`, `sample(k, ...)`, `randlist(k, lo, hi)`, `shuffle(...)` |
| Numbers | `frac`, `gcd`, `lcm`, `abs`, `min`, `max`, `sum`, `floor`, `ceil`, `whole`, `num`, `den`, `round_dp`, `round_sf`, `sqrt` (exact for squares), `is_square`, `is_prime`, `factorial`, `comb`, `perm` |
| Trig and logs (give floats; round them) | `sin`, `cos`, `tan`, `asin`, `acos`, `atan` (degrees), `log(x[, base])` |
| Lists | `len`, `sorted`, `count`, `factors`, `multiples`, `prime_factors`, `digits`, `mode`, `median`, `mean` |
| Writing | `text(x, format)`, `join(sep, items[, format])`, `fr(a, b)` (unsimplified), `power_form`, `poly(coef, letter, ...)`, `ordinal`, `br` (brackets negatives), `to_base`, `from_base`, `expand_base`, `division_chain` |

Constants: `pi` (float), `pi_22_7`, `pi_3_14` (exact). Numbers bigger than
10^30, powers above 64 and lists longer than 200 are refused.

### Formats

`auto` (whole numbers, terminating decimals, otherwise fractions), `int`,
`comma`, `decimal`, `fraction`, `mixed`, `money` (₦1,250.50), `percent`,
`signed`, `text`, `dp0`–`dp6`, `sf1`–`sf6` (keeps significant trailing zeros),
`std1`–`std6` (standard form, `3.2 × 10⁴`). A value that is not exact (from
`sqrt`, trig or `log`) must use a `dp`/`sf`/`std` format or be rounded first.

Typed answers are marked as [architecture.md](architecture.md#5-learning-model-reference)
describes: plain numbers match by value (`3.50` = `3.5`, `1,200` = `1200`) and the
unit and rounding are read from the prompt. So:

- Name the unit the answer is in ("in cm²", "how many litres"). The learner may
  then type it, and any other unit is wrong.
- Say how to round ("correct to 1 decimal place") whenever the answer is rounded.
- A template that wants a fraction in one form says so ("in lowest terms") and
  uses `fraction`. Without that, an equal fraction or decimal is also accepted.

## Checking a template

`check_template(template, samples=200)` makes that many questions and fails if
any seed finds no values in 200 tries, any check fails, a formula breaks,
there are fewer than `min_variety` different questions, more than 10 draws per
question are needed on average (so a seed almost never runs out of tries), or
more than 15% of draws are thrown away because two multiple-choice options
read the same. That last rule catches wrong-answer formulas that repeat the
right answer for one case, which would silently stop that case (say, scalene
triangles) from ever being asked. The loader runs it
with 60 samples on every template; the test suite runs 500 per JSS1 template.

## Extending to Further Maths, Physics and Chemistry

The language already covers most of what these need:

- **Formulae** (`v = u + at`, `PV = nRT`, the quadratic formula): `vars` plus
  exact arithmetic, `sqrt`, trig and `log`.
- **Significant figures and standard form**: `round_sf`, `sf3`, `std3`.
- **Linked data** (an element with its relative atomic mass, a planet with its
  gravity): `choice(('Na', 23), ('Mg', 24))` then `pair[0]`, `pair[1]`.
- **Units in the question**: write them in the text ("in m/s").

Needed later (not built, each small):

- **More units and a tolerance.** Units and rounding now work from the prompt's
  own words (`answer_units.py`, `grader.py`), with no extra keys to fill in. Add
  units such as N, J or mol to `answer_units.py` when a subject needs them. A
  `tolerance` key would only be needed for measured values, such as a reading
  off a graph or an experiment.
- **Chemical equations.** Balancing is best asked as multiple choice (options
  are coefficient sets) or as "the coefficient of X". A `balance()` helper that
  solves the coefficients would let templates generate equations safely.
- **Algebraic answers** (Further Maths: "differentiate 3x^2 + 2x"). Multiple
  choice works now via `poly`. Typed expressions need an equivalence grader,
  which is one of the open grading questions.

## Who writes templates

So far: written by hand and reviewed (JSS1). Next: `tools/generate` asks the
open-weight model to write templates instead of fixed questions, and the
reviewer model plus `check_template` vet them before they are stored, ahead of
time and never while learners wait.
