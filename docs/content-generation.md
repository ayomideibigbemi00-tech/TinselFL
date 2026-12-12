# Content generation

Status: milestone 1 tooling is built. No generated content is in `curricula/`
or the live database yet. Decision record:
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

**Back up the log.** `data/` is not committed. Run `export` after every
generation session and keep the zip somewhere other than the machine that
made it.

## Known limits

- Maths only. Other subjects need different checks (a second-model review
  and live item statistics), since their answers cannot be computed.
- A multiple-choice `check` proves the answer's value, not that the question
  asks for that value. The live item statistics planned for later are the
  backstop.
- Algebraic answers (`2x + 3`) cannot be checked yet; such items are refused.
  Checking them needs a symbolic library such as sympy, added when algebra
  topics are generated.
- `outline` proposes topics and concepts from a scheme of work and checks the
  prerequisite graph; turning an outline into a new bundle is still manual.
