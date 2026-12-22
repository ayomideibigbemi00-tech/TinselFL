# Content generation

Status: milestone 1 tooling is built, and the worker writes school topics
(Mathematics; other subjects as described under "Other subjects"). No
generated content is in `curricula/`. Decision record:
[Tinsel AI content generation: decision proposal](https://claude.ai/artifact/Uur6QQ6iGHGf2Cgq2UczzE).

## Decisions (E, 11 December 2026)

- Tinsel uses an **open-weight model it keeps a copy of**, not a hosted API.
  Default: Gemma 4 26B-A4B (Apache 2.0). Qwen3 30B-A3B was the first choice,
  but Cloudflare retired it on 20 November 2026; switching took one setting,
  which is the point of owning open weights. Hosted models are left out because their terms limit
  using outputs to build competing models, which would put future training
  data at risk.
- Tinsel will train **its own model** later. Every draft is logged from day
  one so the data exists when that time comes.
- Generation runs **in batch** at curriculum upload. No learner-facing code
  calls a model. If every model is unreachable, learners carry on with
  stored content and only new content waits.

## How it works

```
source text ──> model drafts ──> Tinsel's checks ──> topic file in build/generated/
                    │                   │
                    └──── both written to data/generation/ (training-data log)
```

1. `tools/generate/runners.py`: one `ModelRunner` interface. `cloudflare`
   (Workers AI, free 10,000 neurons a day, no card) and `ollama` (the same
   model on a local machine). `auto` tries Cloudflare, then Ollama.
2. `tools/generate/prompts.py`: versioned prompts (`PROMPT_VERSION`).
3. `tools/generate/verify.py`: the model drafts, this code decides.
   Numeric answers need a `check` expression that is evaluated exactly
   (the same evaluator the curriculum loader uses) and that works the answer
   out from the question's own numbers: models write checks that just repeat
   the answer, which prove nothing. A multiple-choice check may instead be a
   claim (`3/4 > 2/3`) that holds for the answer and fails for every other
   option. Non-numeric maths short
   answers are refused. Typed fractions must be in lowest terms. Multiple
   choice must have exactly one option equal to the answer. True/false needs a
   claim (`4/7 < 1`) whose truth matches the answer. Every `a op b = c` sum in lessons and worked examples
   must be true. Simplified sentences are at most 25 words, Regular 35.
   Duplicates are dropped.
4. `tools/generate/pipeline.py`: asks again for any shortfall (up to three
   rounds, with the rejection reasons fed back), then loads the whole bundle
   with the generated topic swapped in, using the seed's own loader
   (standards, references, answer checks).
5. `tools/generate/datalog.py`: the training-data log. Append-only JSON
   Lines in `data/generation/`: each run (with the source's owner, licence and
   whether training is allowed), each raw reply (saved before it is parsed),
   and each item's verdict with a pass or fail per check. `export` writes a
   zip with a hashed manifest. No learner data is ever written to it.

## Running it

```bash
# Once: settings for Cloudflare Workers AI (a token with Workers AI permission)
export CLOUDFLARE_ACCOUNT_ID=...
export CLOUDFLARE_API_TOKEN=...

python -m tools.generate ping --runner cloudflare
python -m tools.generate topic --bundle curricula/nerdc/jss1-mathematics \
    --topic jss1_fractions --source tools/generate/sources/nerdc-jss1-mathematics.md
python -m tools.generate export --out backups/generation-YYYY-MM-DD.zip
```

Output goes to `build/generated/<bundle>/topics/`, with a `.report.md` beside
each topic: items drafted and kept, failed checks, tokens, estimated neurons,
and a side-by-side sample against the current topic. Nothing is written to
`curricula/`; a person decides whether generated content replaces anything.

To run without Cloudflare, install [Ollama](https://ollama.com), run
`ollama pull gemma4:26b` (check the exact tag in Ollama's library), then use
`--runner ollama`. Thinking mode is switched off on both runners: it used up
the output budget before any JSON was written.

## Second-model review

The checks above prove that answers are right. They cannot tell whether a
question is on topic, clearly worded or fair, so a second open-weight model
from a different family reviews every generated question and worked example:
`@cf/openai/gpt-oss-120b` (Apache 2.0) on Workers AI, or `gpt-oss:20b` on
Ollama (not yet tried).

```bash
python -m tools.generate review --bundle curricula/nerdc/jss1-mathematics \
    --generated build/generated/jss1-mathematics/topics/03-fractions.toml \
    --source tools/generate/sources/nerdc-jss1-mathematics.md \
    [--concept jss1_fraction_types] [--no-top-up]
```

- The reviewer sees the class, the concept, the topic's **other** concepts
  (so it can tell what belongs elsewhere) and each item with its answer. It
  answers keep, fix or drop per item, with issue labels: `off_topic`,
  `wording`, `ambiguous`, `answer_form`, `level`, `repeat`.
- **It is never trusted with maths.** A fix may only reword a question: the
  rewrite must hold exactly the same numbers, keeps the answer and options,
  and must pass every check again; otherwise the question is dropped. Answer
  form instructions ("Give the number only.", the mixed number format) are
  written by code from a fixed list, never by the model, because in testing
  the reviewer wrote the answer into its own format examples. Worked examples
  can only be kept or dropped.
- Code also adds the missing answer form to every mixed number and
  percentage question, whatever the reviewer said.
- Drops that leave a concept short are topped up by the drafting model (up to
  twice), and the new items are reviewed in turn.
- Every decision is logged as a quality label for training Tinsel's own model.
- Output goes to `build/generated/reviewed/` with a `.review.md` report.
  Running the review a second time on its own output is worthwhile: it
  catches problems in the top-up items. One review of a four-concept topic
  costs about 1,100 to 1,300 neurons.

**Back up the log.** `data/` is not committed. Run `export` after every
generation session and keep the zip somewhere other than the machine that
made it.

## Model choice (comparison of 13 December 2026)

`python -m tools.generate compare` runs candidate models on the same
concepts with the same checks and reviewer (`--rounds 1` for first-draft
quality, `--rounds 3` as the real pipeline runs). On JSS1 fraction types:

| Model (Workers AI) | Result |
| --- | --- |
| Gemma 4 26B-A4B (Apache 2.0) | Best: finished the concept in 3 rounds (10 examples, 16 questions after review), 68% passed the code checks, about 190 neurons, simplest English. **Keep as the writer.** |
| gpt-oss-120b (Apache 2.0) | Correct but odd items ("0 7/9", "write 9/3 as a mixed number"), harder English, about 4x the neurons. Keep as the reviewer only. |
| gpt-oss-20b (Apache 2.0) | Weak writer (23%); as a **reviewer** it caught every known problem in the Fractions topic. The offline reviewer. |
| Mistral Small 3.1 24B (Apache 2.0) | Never produced a usable worked example. |
| GLM-4.7-Flash (MIT) | Broken JSON, empty lessons. |
| Qwen3.8 27B (Apache 2.0) | Timed out on Workers AI; about 10x Gemma's output price. |

A short Basic Science sample (states of matter) from four models was
readable from all of them, each with small science slips (for example
"evaporating water turns into steam"), so non-Maths content needs the
reviewer and spot checks by a teacher.

The Workers AI free allowance behaves as a rolling 24 hours, even though the
documentation says it resets at 00:00 UTC. Cloudflare retired 16 language
models on 20 November 2026 with about 15 days' notice, so keep the offline
copy below working.

## Offline copy (no Cloudflare)

On a PC with 32 GB of RAM (the GPU can be small; Ollama runs the rest from
RAM): install Ollama, then `ollama pull gemma4:26b` (16 to 19 GB) and
`ollama pull gpt-oss:20b` (the reviewer), then
`python -m tools.generate ping --runner ollama`. `--runner auto` tries
Cloudflare first and falls back to Ollama. Back up the model folder
(`%USERPROFILE%\.ollama\models` on Windows) to an external drive: the
weights are Apache 2.0, so the copy is ours to keep.

Ollama runs are given a 16k-token context (`OLLAMA_NUM_CTX` changes it);
Ollama's own default would cut off our prompts and long replies.

**Overnight on E's PC** (E's choice, 13 December 2026, until Cloudflare is
paid for): `deploy/pc-worker/README.md`. A Windows scheduled task runs
`python -m tools.generate worker --draft ollama --review ollama --until
06:30` every night from 23:00. `--until` keeps claiming topics until that
local time, resting 15 minutes when nothing is queued, the models are
unreachable or the server is down. It shares the queue with GitHub's
Cloudflare runs. This PC's speed has not been measured yet (the README's
first-night trial does that).

## Worker (school uploads)

`python -m tools.generate worker` writes the topics schools are waiting for
(see `docs/curriculum-upload.md`, stage 3). It claims a job from the API,
outlines the school's topic into 2 to 5 concepts, drafts and checks each
concept, has the reviewer go over it, and sends the topic file and every
draft back. It prints counts only, because GitHub Actions logs are public.
When a teacher's lesson note came with the job, the note is the lesson and
only worked examples and questions are written (see `docs/lesson-notes.md`).

- **Where it runs**: `.github/workflows/content-worker.yml`, every 30 minutes
  and on "Run now". Two topics per run by default (`TINSEL_MAX_JOBS`); about
  four topics fit in a day's free Workers AI allowance.
- **Model lists**: `TINSEL_DRAFT_MODELS` and `TINSEL_REVIEW_MODELS` are tried
  in order, e.g. `cloudflare:@cf/google/gemma-4-26b-a4b-it,ollama:gemma4:26b`.
  If Cloudflare retires a model, put the replacement first; nothing else
  changes. If Cloudflare is down for good, run the same command on a PC with
  Ollama (`--draft ollama --review ollama`).
- **When models fail**: the job goes back to the queue without using an
  attempt, and the run stops; learners are never affected because they only
  ever read stored content.

### Setting it up (once)

1. Make a long random token, e.g. `python -c "import secrets;
   print(secrets.token_urlsafe(40))"`.
2. PythonAnywhere: add `TINSEL_WORKER_TOKEN=<token>` to
   `deploy/pythonanywhere.env`, then Reload.
3. GitHub: repository Settings > Secrets and variables > Actions > New
   repository secret: `TINSEL_API_URL` (`https://tinseledu.pythonanywhere.com`),
   `TINSEL_WORKER_TOKEN` (the same token), `CLOUDFLARE_ACCOUNT_ID` and
   `CLOUDFLARE_API_TOKEN`.
4. For **Run now**: GitHub Settings > Developer settings > Fine-grained
   tokens > Generate: only this repository, permission "Actions: Read and
   write". Add `TINSEL_GITHUB_TOKEN=<it>` to `deploy/pythonanywhere.env` and
   Reload. (PythonAnywhere's free allowlist includes `.github.com`, checked 12 December 2026.)

### A steadier timer

GitHub's own timer is best-effort on free accounts: after the workflow was
added it first ran 13 hours later, then skipped hours at a time (December
2026). `deploy/worker-timer/` is a small Cloudflare Worker (free plan) whose
cron trigger starts the workflow at :07 and :37 past every hour through
GitHub's `workflow_dispatch` API. GitHub's timer stays as a backup; the
workflow's concurrency group stops two runs overlapping, and a run with
nothing waiting ends in under a minute.

Setup, in the Cloudflare dashboard:

1. Workers & Pages > Create > Worker ("Start with Hello World"), name it
   `tinsel-worker-timer`, Deploy.
2. Edit code: replace everything with `deploy/worker-timer/index.js`, Deploy.
3. Settings > Variables and Secrets > Add: type Secret, name `GITHUB_TOKEN`,
   value = a fine-grained GitHub token for this repository only with
   "Actions: Read and write" (the Run now token works).
4. Settings > Trigger events > Add > Cron triggers: `7,37 * * * *`.

Check: the workflow's run list on GitHub shows runs started by
`workflow_dispatch` at :07 and :37. The Worker's logs show only
"ok 204" or "failed <status>", never the token.

## Other subjects (English, Science, ...)

Status: built (December 2026). First live trial, 13 December, JSS1 English
"Pure vowels" (Gemma 4 drafting, gpt-oss-120b reviewing): accepted, 3
concepts, 30 worked examples, 54 questions, about 1,700 neurons and 10
minutes; answers hand-checked correct. It showed overlapping concepts, HTML
tags, worked examples that said "the lesson says" and true/false items
written as questions, which are now refused or prompted against. A second
trial ("The long vowel /iː/", a week that also teaches verbs) ran out of
allowance; it showed drafts and reviews following the week's title instead
of the concept, which the prompts now prevent (`g3`/`gr2`). Code: `tools/generate/general.py`. Maths answers are computed; other subjects'
answers cannot be, so trust comes from these instead:

1. **Only answer forms code can grade**: multiple choice (exactly 4
   options) and true/false. The grader matches exactly, so a typed word or
   sentence would mark right learners wrong. True/false is held to 40% of a
   concept's questions, with True and False mixed.
2. **Grounding**: every question carries `source`, the lesson sentence it
   tests, and code checks it is really in one of the concept's lessons
   (case, punctuation and line breaks ignored; at least 4 words). Learners
   are only tested on what they were taught, and the lessons become the one
   thing to fact-check. `source` is kept in the topic file; the loader
   ignores it.
3. **Code checks**: plain text only (no HTML or Markdown), no rude words
   anywhere, wrong options included (a live trial offered "piss" beside
   "piece"; the list is `UNSUITABLE` in `general.py`), true/false
   items are statements, worked examples reason about the subject rather
   than "the lesson", one right option, no repeated options, no "all/none of
   the above" or a bare "none", the question must not contain the answer's words unless it
   names every option ("In 'Ada ran home', which word is the noun?" is
   fine), the right option must not be far longer than the rest, reading
   level, no repeats, rising difficulty. Options are shuffled (fixed per
   question) because models put the answer first.
4. **Fact and fairness review** by gpt-oss-120b of lessons (L items), worked
   examples (E) and questions (Q). Labels: `factual`, `sensitivity`,
   `off_topic`, `wording`, `ambiguous`, `level`, `repeat`. Lessons and
   examples can only be kept or dropped; questions can be reworded (same
   answer, options and source, checked again). A dropped lesson takes every
   question that quotes it. If the review reply cannot be read, nothing in
   it is kept.
5. **Blind answer check**: the reviewer answers every question from the
   lessons, without the answer key. A different answer, "unsure" or no
   answer drops the question. Two model families agreeing is not proof, but
   it catches most wrong keys and ambiguous questions.
6. Drops are topped up by the drafter (up to twice) and go through 4 and 5
   again. The worker's job is refused if a concept ends short of the
   standards (10 worked examples, 15 questions).
7. **The server checks again** (`install_generated_topic`): the seed's
   loader and standards, plus multiple choice/true-false only, with the
   answer among the options.

Each subject has a few extra writing rules in `SUBJECT_NOTES` (British
spelling and IPA for English, safe experiments for Science, uncertain dates
left out for History, respectful description for religious studies).

**Switching a subject on.** Imported and uploaded topics of other subjects
wait as `unsupported` until a Tinsel admin queues them, a few at a time,
because the free allowance writes only a few topics a day. On the server:

```bash
python -m tinsel_edu.scheme_library queue --subject english_language \
    --class jss1 [--institution tinsel_independent] [--dry-run]
```

**Trying a topic on this machine** (no server; same steps as the worker;
report with neurons per step):

```bash
python -m tools.generate scheme-topic \
    --scheme curricula/schemes/jss1/english-studies.txt --topic 1
```

## Known limits

- Other subjects: no prerequisites across topics yet (only between a
  topic's own concepts), and subjects that need calculations (Physics,
  Chemistry, Further Mathematics, Financial Accounting) go through the
  general checks, so their numbers are checked by the blind answer only.
  Planned backstop: live item statistics (a question most strong learners
  get wrong is probably wrong).
- The reviewer is a model too: it is not consistent from run to run (one run
  kept fraction-versus-decimal comparisons that the next dropped as off
  topic), and it misses near-repeats. Teacher review stays useful, but
  optional.
- A multiple-choice `check` proves the answer's value, not that the question
  asks for that value. The live item statistics planned for later are the
  backstop.
- Algebraic answers (`2x + 3`) cannot be checked yet; such items are refused.
  Checking them needs a symbolic library such as sympy, added when algebra
  topics are generated.
- `outline` proposes topics and concepts from a scheme of work and checks the
  prerequisite graph; turning an outline into a new bundle is still manual.
