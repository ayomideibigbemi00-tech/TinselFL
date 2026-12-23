# Curricula

Curricula are data, not code. Each directory under `curricula/` that holds a
`curriculum.toml` is one curriculum bundle: one class level of one subject, for
example `nerdc/jss1-mathematics`. The same format serves every subject.

Seed an empty institution database with one:

```bash
python -m tinsel_edu.seed --institution tinsel_independent \
    --curriculum curricula/nerdc/jss1-mathematics
```

The seed only runs on an empty database. It writes the whole bundle in one
transaction, so it writes all of it or none.

## Layout

```
curricula/nerdc/jss1-mathematics/
  curriculum.toml          metadata, academic fields, subjects
  topics/
    01-whole-numbers.toml  one topic and its concepts
    02-factors-multiples.toml
    ...
  templates/               optional: question templates (fresh numbers)
    01-whole-numbers.toml
```

Topic files are read in name order. The number prefix only sets that order.

## `curriculum.toml`

```toml
[curriculum]
id = "nerdc_jss1_mathematics"
name = "JSS1 Mathematics (NERDC-aligned)"
status = "draft"            # draft until a subject teacher has reviewed it
alignment = "NERDC 9-Year Basic Education Curriculum, Mathematics, JSS1"
notes = "Who wrote it, how, and what still needs review."
requires = []               # bundles this one builds on, e.g. ["jss1-mathematics"]

[[fields]]
id = "mathematics"
name = "Mathematics"

[[subjects]]
id = "jss1_mathematics"
name = "JSS1 Mathematics"
field = "mathematics"
class_level = "jss1"
```

`class_level` (one of `jss1`, `jss2`, `jss3`, `ss1`, `ss2`, `ss3`) says which
class the subject is taught in. Recommendations for a learner start at their
class, so every class-specific subject should set it.

## Building on earlier classes

A bundle lists the bundles it builds on in `requires`, by directory name beside
it. JSS2 Mathematics requires `jss1-mathematics`, so its concepts can name JSS1
concepts as prerequisites. Loading a bundle loads everything it requires first,
recursively, so this seeds JSS1 and JSS2 together:

```bash
python -m tinsel_edu.seed --institution tinsel_independent \
    --curriculum curricula/nerdc/jss2-mathematics
```

`--curriculum` can be repeated to load several subjects at once. A field that
appears in several bundles (such as `mathematics`) must be defined identically in
each of them.

## Coverage

Every bundle has a `COVERAGE.md`. It maps each topic in at least three
published schemes of work, covering all three terms (and, for SSS, the WAEC and
NECO syllabuses), to the concepts that cover it. It also lists the known gaps.
Build it before drafting the bundle, and keep it up to date.

## Topic files

```toml
[topic]
id = "jss1_factors_multiples"
name = "Factors, multiples, HCF and LCM"
subject = "jss1_mathematics"
alignment = "JSS1 · Number and Numeration · LCM and HCF"   # inherited by concepts

[[concepts]]
id = "jss1_hcf"
name = "Highest common factor (HCF)"
description = "..."
prerequisites = ["jss1_prime_factorisation"]   # any concept ID in the bundle
alignment = "..."                              # optional; overrides the topic's

[[concepts.lessons]]      # one or more, shown in this order
title = "..."
body = """..."""          # the Simplified explanation (the default)
regular = """..."""       # optional: the Regular explanation

[[concepts.examples]]     # worked examples of this same concept, in order
title = "..."
body = """..."""
regular = """..."""       # optional
difficulty = 0.2          # optional; required when [standards] asks for order

[[concepts.questions]]
prompt = "What is the HCF of 18 and 24?"
type = "short_answer"     # short_answer | multiple_choice | true_false
answer = "6"
difficulty = 0.3          # 0 to 1
check = "6"               # optional: arithmetic whose value must equal answer

[[concepts.questions]]
prompt = "Which word in this sentence is a pronoun? 'She gave Ada the book.'"
type = "multiple_choice"
options = ["She", "gave", "Ada", "book"]
answer = "She"
difficulty = 0.3
```

IDs for lessons, examples and questions are generated from the concept ID
(`jss1_hcf_lesson_1`, `jss1_hcf_example_2`, `jss1_hcf_q3`), so they stay stable
as long as entries are only appended. Generated bundles keep each list sorted
from easiest to hardest, so adding items there renumbers them. That is safe
while bundles are only seeded into empty databases; once learners have
attempts stored, question IDs will need to be written into the files.

## Standards

A bundle can set its own minimums in `curriculum.toml`:

```toml
[standards]
min_worked_examples = 10
min_questions = 15
increasing_difficulty = true   # examples and questions go from easiest to hardest
```

With `increasing_difficulty`, every worked example needs a `difficulty`, and
both lists must never get easier further down. Bundles without `[standards]`
keep the minimums below.

## Generated examples and questions

Mathematics bundles get most of their worked examples and questions from
`tools/curriculum`. A generator per concept makes problems whose answers are
computed in Python, so a generated answer can't be mistyped, and it makes later
items harder (bigger numbers, more steps, word problems). Generated items carry
`generated = true`; hand-written items are kept as they are.

```powershell
python -m tools.curriculum.expand curricula/nerdc/jss1-mathematics          # rewrite
python -m tools.curriculum.expand --check curricula/nerdc/jss1-mathematics  # verify
```

Output is deterministic (each concept's random numbers are seeded by its ID),
and the test suite fails if a committed bundle differs from what its generators
produce. To change a generated item, change its generator and run the tool;
don't edit the item by hand.

## Question templates

`templates/*.toml` hold question templates: a question pattern whose numbers
are chosen fresh for every learner, with the answer and working computed by
code. They sit beside the fixed questions and never replace them. See
[docs/question-templates.md](../docs/question-templates.md) for the format.

## What the loader checks

`tinsel_edu.curriculum_files.load_curriculum` refuses a bundle when:

- a file is missing or is not valid TOML, or a required key is blank;
- any field, subject, topic, concept, content or question ID is duplicated;
- a subject or topic names a field or subject the bundle does not define;
- a prerequisite is unknown, or the prerequisite graph has a cycle;
- a concept has no lesson, no worked example or no question;
- a question has an unknown type or no numeric difficulty, a multiple-choice
  answer is not one of its options, or a true/false answer is not True/False;
- a `check` expression does not equal the stated numeric answer;
- a template is malformed, names an unknown concept, reuses an ID, or fails
  `check_template` (60 sample questions).

The test suite also requires every bundled concept to have at least one
lesson, two worked examples and four questions, and an alignment. A bundle's
`[standards]` table can raise those minimums.

## Writing questions for any subject

The grader matches a short answer in words exactly, ignoring case and extra
spaces. For numbers it also accepts the unit the prompt asks for and sensible
rounding, unless the question is about rounding or asks for a form (see
"Grading" in `docs/architecture.md`). So:

- Use `short_answer` only where one canonical answer exists (`6`, `3/4`,
  `Abuja`, `noun`). Say the expected form in the prompt when it matters, such
  as "Give your answer as a fraction in its lowest terms".
- Store the number alone (`12`) and name its unit in the prompt ("in m/s"). Say
  how to round whenever the stored answer is rounded.
- Use `multiple_choice` when the answer can be phrased several ways: most
  English, science and social studies questions.
- Use `check` on numeric answers wherever the answer can be recomputed.
- Give every question a `working`: numbered steps that get to the answer,
  ending with `Answer: <the stored answer>`. Learners see it only after they
  answer. `working_regular` is an optional shorter version for the Regular
  explanation level. Generated questions get theirs from the same steps their
  generator writes for worked examples. `tests/test_question_working.py` checks
  that each working ends with its question's answer, and lists the classes
  whose questions must all have one.

```toml
[[concepts.questions]]
prompt = "What is 3/4 of 20?"
type = "short_answer"
answer = "15"
working = """
1. Find 1/4 of 20 by dividing by 4: 20 ÷ 4 = 5.
2. 3/4 is three of those quarters: 3 × 5 = 15.

Answer: 15
"""
difficulty = 0.3
```

## Content rules

Learners pick how lessons and worked examples are explained:

- **Simplified** (`body`, the default) is for a learner who is struggling. Define
  every key word before using it, put one idea in each short paragraph, give a
  method as numbered steps followed by a small example, show every step of a
  worked example with the reason for it, and finish with a check.
- **Regular** (`regular`) keeps every step and the reason for it, but does not
  stop to explain everyday words or ideas from earlier classes, so it reads
  faster. Leave it out when it would say the same as Simplified.

In generators, wrap a step in `simple(...)` when it belongs to Simplified only,
or in `both(simplified, regular)` when Regular says it more briefly. `worked()`
then writes both versions.

- All wording is Tinsel's own. Align to NERDC performance objectives, but never
  copy text from NERDC documents, schemes of work or textbooks.
- Keep examples and names Nigerian and everyday (naira, markets, local places).
- Leave out religious instruction and content that needs judgement to mark
  (essays, practical skills, drawing) until a review process exists for it.
- `status = "draft"` until a qualified teacher has reviewed the bundle.
