# Document Intelligence Pipeline: plan

## Context

Learning project and portfolio piece. It takes messy contract PDFs and returns clean, cited,
validated JSON. Built one phase at a time; each phase ends with a measurable result and with the
user explaining it back.

Goal: the user can explain every design choice and trade-off and reproduce it. Not vibe-coded.

**The product (end state):** pick the fields to find, upload a contract or pick a sample, get JSON
with each answer, the exact quote from the contract (highlighted in the PDF), and a needs-review
flag that the user accepts or fixes.

**4 questions the project must answer (hiring manager):**
1. Which documents did we choose, and why?
2. OCR-style vs multimodal parsing: quality vs cost?
3. Which fields did the model handle well or badly, and why?
4. How did we handle schema validation (what broke, what we caught, did retries help)?

The point of each phase is that the user can say two things when it is done: what we added, and
what it changes in the bigger picture of the pipeline.

---

## How this plan is used

Tutor + AI-assisted. Follows the shared standard in `../PLAN.md` (layout, prod bar, checklist).
Docs follow the style of the testdriven.io FastAPI CRUD tutorial
(https://testdriven.io/blog/fastapi-crud/): objectives first, the project tree as it grows, code
added one piece at a time with the file named before each block, "Here, we..." explanations, and
a runnable checkpoint after every step. No TDD for now: tests stay small and guard invariants;
pipeline quality is measured with evals. TDD comes back after the 4 projects.

1. Paste the tutor contract plus the part's prompt into a fresh session. The tutor writes
   `learn/phase-N.md` and `learn/py/phase-N.md`, then stops.
2. The user drives with AI pairing. Core logic (schema, prompts, scoring, validators, parsers
   interface) is drafted by the user first, at least as a skeleton; Claude then helps
   finish, debug, and writes boilerplate on request.
3. Explain-back gate: before committing, the user explains each changed file to Claude. The user
   commits; Claude never commits.

### Tutor contract (paste at the top of every phase prompt)

```
You are a tutor, not an implementer. Read PLAN.md first, then the previous part's learn/ doc.

First output learn/phase-N.md and learn/py/phase-N.md (one pair per lettered part, e.g. 1a and
1b), then stop. While I work, pair with me: I draft core logic first; you suggest, debug, and
write boilerplate when I ask. Before I commit, run the explain-back gate: I explain each changed
file, you probe gaps. Never commit. End each doc's Conclusion with which checklist items in
../PLAN.md this part covers.

Who I am. A full-stack JavaScript engineer (Node, Express, React, npm). Newer to Python. Not a
native English speaker. Define any Python, data, ML or LLM term the first time it shows up. JS
analogies help (npm, Express, lodash, Promise).

Simple English (most important style rule). Write as if explaining to a smart 15-year-old whose
first language is not English. learn/phase-0b.md is the reference for the level.
- Short sentences: one idea each, about 15 words. Split any sentence with "and", "which" or ";"
  doing two jobs.
- Common words. Not "flatten", "payoff", "swallow", "wire together", "by construction",
  "idempotent", "invariant" (unless defined). No idioms, no phrasal verbs that mean something
  else ("fall back" -> "use the backup plan").
- Start each doc with a "Words used in this part" list: every key term in one plain line plus a
  tiny example.
- Explain code as numbered steps of what happens, in order. Show a small concrete example (real
  input -> real output) before the general rule.
- Prefer lists over paragraphs. Paragraphs at most 3 short sentences.
- Say "guess" instead of "predict". Avoid "vs", "e.g.", "i.e.", "x" for "times" in prose.

Style: the testdriven.io FastAPI CRUD tutorial. Objectives up front ("By the end of this part
you should be able to:"). Show the project tree after setup (mkdir/touch commands, then "You
should now have:") and again when files are added. Build each file one piece at a time: name the
file before every block ("Put this in `path`:", "Add to the bottom of `path`:", "Update the
imports at the top of `path`:"), then explain it right after ("Here, we..." plus a short
numbered list when there are several moves). After every step, a checkpoint: the exact command
in a `sh` block with no `$` prompt (so it copies straight into the terminal), then its real
output in a separate `text` block, run on real data where possible. Put the complete final
version of each file that was built in pieces inside a collapsed <details> block. Always wrap
file names in backticks (markdown eats __init__ otherwise).

No TDD. Code first, checked by checkpoints. One small test file per part, written last, for the
invariants that must never silently break. Quality of the pipeline is measured with evals.

Keep it focused. About 700 visible lines at most (collapsed <details> full-file references do
not count). Simple English comes first: if it cannot fit, split it into lettered parts rather
than make the English denser. Say what we add, why the pipeline
needs it, and what it changes in the bigger picture. Skip history and API trivia.

Pull out the one idea. Every doc has a "Remember this" box holding the single most important
idea of the part, in two to four sentences plus a one-line hook I can repeat from memory.

Explain design before code. Every doc has a "Design decisions" section: each table, schema,
interface or algorithm choice, why it looks this way, and the main alternative in one line.

My decisions stay mine. Where the plan marks a step as a user decision (fields, schema,
prompts, scoring rules, split rules), first lay out the options and the
evidence to look at, ask me to decide and write it down, then give a reference version inside a
<details> block so I can compare after.

Experiments. Any part that runs the pipeline on data has an Experiment section: the exact
command, the run_id it produces, the table I should expect (shape, not numbers), and the
EXPERIMENTS.md entry to fill in. Tune on dev only; test is for final numbers.

Python lives in the companion. Never explain syntax inline in learn/phase-N.md. Put one italic
link line after a code block that needs it, pointing at an anchor in learn/py/phase-N.md.

Prose. No em dashes. Sentence case headings. Plain words. No time estimates. Never write my
name; I am "the user". Keys are written as sk-or-v1-... .
```

Each part's prompt below is the delta that follows the contract.

---

## The learn/phase-N.md template

```markdown
# Phase N: <title>

One or two lines: what you build in this part and how (piece by piece, checkpoint after each).

## Words used in this part
Every key term of the part, one plain line each plus a tiny example. Read before anything else.

## Objectives
"By the end of this part you should be able to:" then 4 or 5 numbered, checkable skills.

## Dependencies
New libraries (with what each is for) and anything the part assumes already exists.

## The big picture
Five to ten lines. What the pipeline could do before this part, what it can do after, and which
later parts depend on it.

## Remember this
> The single most important idea in two to four sentences, then a bold one-line hook.

## Why
Two to four short paragraphs, bold lead-in each. Only the reasons that shape the code.

## Design decisions
One bullet per choice: what we picked, why, the main alternative and why not.

## Worked example
Two or three predict-then-reveal rounds (<details> blocks) on real CUAD data, only the cases
that cause real bugs or real surprises.

## Project setup
Commands that create the files (mkdir/touch), then "You should now have:" and the tree.

## Step 1: <what this step makes work>
**Why.** One sentence tied to the product.
"Put this in `path`:" / "Add to the bottom of `path`:" / "Update the imports ..." + block.
"Here, we..." explanation. User decision steps: options, decide, then a <details> reference.
Checkpoint: command in a `sh` block (no `$`), real output in a `text` block. Make sure it
matches before moving on.

## Step 2 ... Step N
The last step is the small test file for this part's invariants. Then "Your project structure
should now look like this:" with the tree, and the full built-up files in <details>.

## Break it on purpose
One or two deliberate failures: what to change, what to predict, the real error output.

## Experiment
Only for parts that run on data. Command, run_id, expected table shape, EXPERIMENTS.md entry.

## Gotchas
Three or four bullets.

## Explain back, then commit
The gate, then the exact git add/commit commands.

## Conclusion
Two or three lines on what now exists. "Go back through the objectives." Two questions to check
understanding. "Looking for more challenges?" with two or three optional extensions. Checklist
items covered (from ../PLAN.md).
```

## The learn/py/phase-N.md template

```markdown
# Python for Phase N

One line: covers the Python this part introduces; read sideways, one section at a time.

<a id="py-1"></a>
## PY-1. <construct, named the way I would search for it>
Two or three sentences of plain English, the JS equivalent, the real line from this repo that
uses it, and what it buys over the simpler version.
```

Rules: explicit `<a id="py-N"></a>` anchors; examples are real lines from this repo, never
`foo`/`bar`; three to eight sections, each readable in a minute; link back to earlier companions
by anchor instead of repeating them. The phase doc links in with
`*Python here: [label](./py/phase-N.md#py-3).*` right after the code block.

---

## Decisions (fixed)

| Area | Choice |
|---|---|
| Data | CUAD v1 (510 contracts, 41 categories, lawyer-labelled spans) |
| Scope | 12 fields, 3 per group (final pick in Phase 0) |
| LLM | OpenRouter, open-weight. Extraction: DeepSeek V4 Flash (kept in E1.1; text only). Multimodal parse: one vision LLM, chosen in 3a3 from DeepSeek V4.1 Flash and Kimi K2.6. `response_format: json_schema` + `require_parameters: true`. Local (Phase 5, experiment only): Qwen3.8-27B, GGUF `UD-Q4_K_XL`, served by llama.cpp `llama-server` (build 12973) on one RTX 3090 (24 GB). The engine and the model live outside the project, in one machine folder `$LLM_HOME` (`~/llm`, set in `~/.bashrc`, layout in `~/llm/README.md`): `engines/llama.cpp-b12973/` and `models/unsloth/Qwen3.8-27B-GGUF/`, with `models/SHA256SUMS`. This was set up before Phase 5 and is not a part. `make llm` builds its paths from `$LLM_HOME` and checks the build. OpenRouter stays the default for the app and all other runs |
| Validation | Pydantic (always; provider schema enforcement is not guaranteed) |
| Parsers | pypdf (naive, free) vs Docling (layout, local, free) vs vision LLM (page images, paid) |
| Fields in the app | Picked from a list (12 chips in 4 groups), not typed: deterministic, no extra paid call, only measured fields (user decision, 2026-11-16). The free-text planner of the brief is cut. The model always extracts all 12; the API keeps the chosen ones |
| Store | DuckDB for everything (`data/docintel.duckdb`): evals (contracts, labels, splits, runs, predictions, scores, cost, latency) and the app (requests, reviews) |
| Tracing | Arize Phoenix as a local process + structlog JSON logs |
| Serve | **Local only, one user (the user).** One FastAPI process serves the API and the React (Vite) + daisyUI app at `localhost:8000`. No auth, rate limit or spend cap: the only guards are the per-call token limits and a credit limit on the OpenRouter key. No Docker, CI or deploy work; they are README "future work" |
| Libraries | Popular, maintained, 0 open advisories (npm/PyPI + OSV, checked 2026-11-15). API: fastapi, uvicorn, python-multipart, sse-starlette. UI: react, vite, TypeScript, tailwindcss + daisyui, lucide-react, @tanstack/react-query, react-pdf, eventsource-parser. Observability: arize-phoenix-otel, openinference-instrumentation-openai, structlog. Lockfiles committed (`uv.lock`, `web/package-lock.json`) |
| Tooling | Python 3.12, uv, pytest, ruff, Jupyter, Makefile |
| Time | 3 weeks, one part per working day (see Roadmap). Phase 5 is a week-4 extension. No time estimates inside docs |

## Candidate 12 fields (confirmed in Phase 0d)

| Group | Fields | Answer shape |
|---|---|---|
| Basic facts | Parties, Agreement Date, Governing Law | short value |
| Yes/no + quote | Non-Compete, Change of Control, Anti-Assignment | bool + span |
| Numbers/terms | Renewal Term, Notice Period to Terminate Renewal, Cap on Liability | duration/amount + span |
| License/IP | License Grant, IP Ownership Assignment, Non-Transferable License | long legal span |

## Repo layout (target)

Standard layout shared by every project (see ../PLAN.md). Only `domain/` is project-specific.

```
src/docintel/
  core/      config.py (pydantic-settings) · llm.py (OpenRouter client, cost, retries) · logs.py (structlog JSON) · tracing.py (Phoenix)
  domain/    schema/ (field models) · extract/ · validate/ · parse/ (+ scan degrader) · locate.py · pipeline.py
  evals/     store.py (DuckDB) · datasets.py (CUAD download/load, splits) · scorers.py (P/R) · runner.py (run_id)
  db/        app_data.py (app tables `requests` + `reviews` in the same DuckDB file, stats query)
  api/       app.py (request_id middleware) · routes.py · fields.py · schemas.py · samples.py · samples/ (10 sample PDFs)
web/         React + Vite + daisyUI app (built to web/dist, served by FastAPI)
learn/       phase docs · notebooks/ · tests/
Makefile · PLAN.md · EXPERIMENTS.md · README.md · LICENSE · CLAUDE.md
```

This project is local-first, so it leaves out parts of the shared layout: `evals/mini/` and the CI eval gate,
`Dockerfile` and deploy workflows. They are README "future work". `db/` holds only the app's DuckDB tables (no
Postgres, no migrations tool).

Agentic pattern: each capability (`extract`, `parse`, `locate`) is a typed function (Pydantic in,
Pydantic out) with a trace span, called by the API, the eval runner, and later as an agent tool.

## Data model (DuckDB tables)

Everything lives in one file, `data/docintel.duckdb`. Browse it with `duckdb -readonly data/docintel.duckdb` or `make nb`.

- `contracts`, `labels` and `splits` come from `make data`.
- `llm_calls` logs tokens, cost and latency for each call.
- `runs`, `predictions` and `scores` hold each eval run, its answers and its marks.
- `scores_r1` keeps the marks from the old scoring rules (see E1.2).
- `issues` holds each rule a field broke (errors and warnings); `attempts` holds every call of a retry run, with its
  errors and cost.
- Runs named `<run_id>-first`, `-blank-v`, ... are derived by `trust`: stored answers, no new calls.
- `eval_sets` holds frozen doc sets (`e3`). E3 runs use `--split e3`, and `runs.parser` is the cell, such as
  `deepseek_vl@heavy`. Parsed text is cached in `data/parse_cache/<cell>/`.
- `requests` holds one row per app extract (good or failed, with the full answer); `reviews` holds each Accept or
  Modify on a field (one per field; `DELETE` undoes it).

Settings (`.env`): `OPENROUTER_API_KEY`; `DOCINTEL_MODEL` (default `deepseek/deepseek-v4-flash`, the model kept in
E1.1); `DOCINTEL_PROVIDER` (default `parasail`, with no backup provider); `TRACING` (default on); `APP_DB` (the app
tables; tests use a temp file).

Phase 5 adds settings for the local server (names and the local cost rule decided in 5b). Local runs keep using
`runs`, `predictions`, `scores` and `llm_calls`, with a model name that shows the run is local.

## Experiment discipline (every phase)

- Every run gets an entry in `EXPERIMENTS.md`: ID, question/hypothesis, data (split, N docs),
  setup (model, parser, prompt version), results (P/R table, cost, latency), conclusion, next step.
- Splits fixed in Phase 0: **dev** (look at, tune on) and **test** (final numbers only). Never
  tune on test.
- Every run is tagged with a `run_id` in DuckDB, so any number in the write-up traces to a run.
- Change one thing at a time vs a baseline.

---

## Roadmap (3 weeks)

The project is done at the end of week 3 (weeks 1 to 3 of `../PLAN.md`). One part per working
day. Parts were merged to fit; the router and the free-text planner are cut (README future work).

| Week | Part | Topic | What it builds | Status |
|---|---|---|---|---|
| 1 | 0a | setup | uv project, deps, Makefile, ruff, pytest (read and run) | done |
| 1 | 0b | data loader | CUAD download, `contracts` + `labels` tables, invariant test | done |
| 1 | 0c | explore | notebook `00_explore.ipynb`: 6 questions, 6 findings (no `src/` code) | done |
| 1 | 0d | fields, subset, split | choose 12 fields + doc subset + split rules, `make_splits`, test, E0 | done |
| 1 | 1a | schema | Pydantic field models (strict), settings, `response_format`, schema test | done |
| 1 | 1a2 | LLM client | OpenRouter client: retries (network/429), `llm_calls` log, live call, fake-server test | done |
| 1 | 1b | prompt + extract | prompt v1 (versioned files), `extract()`, live run on one dev contract, prompt test | done |
| 1 | 1b2 | scoring rules | `answers` table, match rules, TP/FP/FN outcome table, `evals/scorers.py`, scorer test | done |
| 2 | 1c | store + score a run | `runs`/`predictions`/`scores` tables, cost estimate, bad-answer rule, `score(run_id)`, row test | done |
| 2 | 1c2 | batch run | threads, resume, CLI, pilot, resume test, E1 run | done |
| 2 | 1c3 | E1 results | P/R/F1 per field + group (micro/macro decision), `report`, chart, real misses, metrics test | done |
| 2 | 1c4 | model comparison | open-weights check, pilots, E1.1 table, model decision (no new code) | done |
| 2 | 1d | scoring review | error review by cause, scoring fixes + rescore (E1.2) | done |
| 2 | 1d2 | prompt v2 | keep rule, prompt v2 for the weak fields (E1.3) | done |
| 2 | 2a | validators + citations | content rules outside the schema, quote-in-source check | done |
| 2 | 2a2 | needs-review rules | review rules, `issues` table, `validate` replay, review report, E2.0 | done |
| 2 | 2b | retry loop | provider setting, repair retry loop, `attempts` table, `--retries` | done |
| 2 | 2b2 | trust replay tool | first answers, blanking, derived runs, policy for failed fields before the run | done |
| 2 | 2b3 | trust run | keep rule for retries, one dev run with `--retries 2`, E2.1 to E2.3, Phase 2 numbers | done |
| 2 | 3a | parser interface | common `parse()` interface, pypdf, disk cache | done |
| 2 | 3a2 | Docling | trace Docling's pipeline, wrap it, measure on an 8 GB Mac | done |
| 2 | 3a3 | vision parser | page images, token limit, budget, cost first, pilot of two vision models, E3.0 | done |
| 2 | 3b | fake scans + CER | seeded scan degrader, CER against CUAD's `.txt` | done |
| 2 | 3b2 | experiment design + wiring | docs, metric, costs, keep rule, Docling OCR, frozen set, parse stage | done |
| 2 | 3b3 | parser experiment | parse + pipeline per cell, compare table, chart, E3 | done |
| 3 | 4a | API | FastAPI app, `run_pipeline`, `Literal` field names + `GET /v1/fields`, samples + upload, parser by PDF, limits, time limit | done |
| 3 | 4a2 | highlights + stream | quote -> page boxes (`locate`), evidence lines for "maybe missed", stage events, `POST /v1/extract/stream` (SSE) | done |
| 3 | 4b | traces + logs | request_id middleware, structlog JSON logs, OTel spans (parse, extract, attempt, check, highlight) + OpenInference, local Phoenix (`make phoenix`), how to read a trace | done |
| 3 | 4b2 | requests + reviews | `requests` + `reviews` in DuckDB, `POST /v1/reviews` + `DELETE` undo, `make stats` (p50/p95/errors/cost) | done |
| 3 | 4c | UI shell | React + Vite + daisyUI: field chips, drop zone, sample tiles, analyze card (stage pill, row reveal, Issue found / Passed), `make app` | done |
| 3 | 4c2 | PDF pane + highlights | UI split into `lib/`, `hooks/`, `features/`; react-pdf pane, quote boxes, evidence boxes in amber, click to scroll and pulse | done |
| 3 | 4c3 | review + e2e + demo | review card (Modify / Accept, undo), Passed, Copy JSON, fixtures from stored answers, one Playwright e2e, demo script | done |
| 4 (ext.) | 5a | local engine + model | take stock (GPU, build, sha256), quant names, KV memory math, first start, curl, one json_schema call, `make llm` with an engine check, why not Ollama/vLLM/SGLang | todo |
| 4 (ext.) | 5a2 | measure + decide | `evals/llm_probe.py`; thinking level, context size, KV cache type, MTP, slots, model file (Qwen3.8, or Qwen4-35B-A3B as a second candidate), from real calls on a short and the longest dev contract; dev run time estimate | todo |
| 4 (ext.) | 5b | client switch | local base URL + key from settings, no provider block, local cost rule, runner estimate, pilot, fake-server test | todo |
| 4 (ext.) | 5c | local run + E5 | comparison rule first, dev run, compare with OpenRouter Qwen3.8 and DeepSeek, bootstrap, chart, E5, README rows | todo |

---

## Phase 0: setup and understand the data

**Done when:** CUAD loaded in DuckDB, 12 fields chosen, doc subset and dev/test split fixed, data
card written (E0).

**Learning checkpoint:** explain what a CUAD label is, why these 12 fields, why a dev/test split,
and what "absent" labels mean for scoring.

> **0a Setup (read and run):** "The setup is already built (pyproject.toml, uv.lock,
> .python-version, Makefile, .env.example, src/docintel/__init__.py, tests/test_smoke.py). Write
> the doc as a reading-and-running part: what uv is (vs npm), virtual environments (vs
> node_modules), pyproject.toml line by line, ruff and pytest config, the Makefile targets,
> `uv run`. Each step: read the file, predict, run the checkpoint. Test: `make test` and
> `make lint` green."

> **0b Data loader:** "Have me delete src/docintel/data/, src/docintel/store/ and
> tests/test_data_load.py first, then scaffold evals/__init__.py, evals/store.py,
> evals/datasets.py. Teach: the CUAD zip layout and the SQuAD-style JSON (predict-then-reveal on
> answer_start slicing and on an absent label); why DuckDB; why two tables; why `labels` is long;
> why absent labels are rows; why offsets are kept; the messy-filename problem. Build datasets.py
> one function at a time with a real-data checkpoint after each. Last step: a small
> tests/test_data_load.py on a 2-contract fake CUAD. Test: `make data` prints 510 contracts,
> 28031 label rows; zero NULL pdf_path; `make test` green."

> **0c Explore:** "I create notebooks/00_explore.ipynb (DuckDB connection cell first) and answer
> 6 questions: contracts per type, contract length vs context window, presence rate per
> category, spans per contract, span length, related-contract families. For each: why it matters
> later, a query on a narrow slice with predict-then-run, then the full query and a Finding cell.
> Teach the SQL as it appears (GROUP BY, FILTER, CTEs, JOIN USING, quantiles) with lodash
> analogies in the companion."

> **0d Fields, subset, split (user decisions):** "From my 0c findings, choose the 12 fields and
> the ~100-doc subset (options + evidence, I decide, reference in `<details>`), and the split
> rules (stratify by type, related contracts on one side). Implement `make_splits(seed)` in
> evals/datasets.py writing `splits(doc_id, split)`, deterministic, with a small test. Finish
> with E0 in EXPERIMENTS.md."

---

## Phase 1: baseline extraction on clean text

**Why clean text first:** it isolates extraction errors from parsing errors.
**Done when:** per-field and per-group P/R table on dev with cost and latency, logged as E1.

**Learning checkpoint:** explain precision vs recall using a real FP and FN from the run; why the
scoring threshold; which fields are weakest and a hypothesis why.

> **1a Schema + LLM client:** "Schema is a user decision: each field = `value`, `quote`
> (verbatim), `found: bool`; options for list fields (Parties) and typed values (dates, bools).
> Then `src/docintel/core/llm.py` (+ `core/config.py`): a thin OpenRouter client on the openai
> SDK that takes messages + a Pydantic model, sends `response_format` json_schema with
> `require_parameters: true`, returns (raw_text, parsed_or_error, usage, cost_usd, latency_ms),
> retries only on network/429, logs every call to DuckDB `llm_calls`. Show how the json_schema is
> generated from the Pydantic model (compare to zod's toJSONSchema). Checkpoint: one live call on
> a tiny prompt."

> **1b Extract + score (user decisions):** "Prompt v1 is a user decision (system + user,
> versioned in files). Build `extract(text, model)` in domain/extract/ and run it on one dev
> contract; predict-then-reveal on a present field, an absent field and a list field. Then the
> scoring rules (user decisions): normalized exact match for dates/law, span overlap (token
> Jaccard >= threshold) for quotes, presence for yes/no; TP/FP/FN including absent cases.
> `evals/scorers.py`, checked on that one contract's real output, plus a small test of the rules."

> **1c Batch run:** "`src/docintel/evals/runner.py` CLI: `run --split dev --parser cuad_txt
> --model X --prompt-version v1`, stores `predictions(run_id, doc_id, field, value, quote, found,
> ...)`, calls `score(run_id)`, concurrency limit, resume if interrupted. Estimate cost before
> running. Results: P/R per field and per group, total cost, p50/p95 latency, bar chart per field.
> Experiment: E1 (baseline model `qwen/qwen3-235b-a22b-2507`). Then E1.1: same run with 2-3 newer
> open-weight models (e.g. a Qwen3.6/3.8 open model, DeepSeek V4 Flash; confirm open weights
> first), P/R vs cost per model; which model to keep is a user decision."

> **1d Scoring review (user decisions):** "Start from the kept E1.1 run (`20261102-200003`,
> deepseek/deepseek-v4-flash, prompt v1). Read a sample of its errors and sort each by cause:
> prompt, scoring, lawyer labels, or hard contract. Scoring first: change a rule only where a right
> answer is marked wrong, then rescore with no LLM calls and log E1.2; rescore the other E1.1 runs
> too, so all models use the same rule. One change at a time, and check both precision and recall.
> No schema change. Dev only."

> **1d2 Prompt v2 (user decisions):** "Needs E1.2 first. Start from the errors left on the kept run
> under the user's E1.2 rules, and the causes the user wrote down in 1d. Prompt v2 as a new folder,
> with specific rules for the weak fields; run it on dev with the same model and the E1.2 rules, and
> log E1.3. One change at a time, and check both precision and recall. Keep v2 only if it passes a
> rule the user writes before the run. No schema change. Dev only."

---

## Phase 2: trust layer (the agentic part)

**Done when:** before/after vs the final 1d run (kept model, prompt and scoring rules): validation
failure rate, hallucinated quotes caught, retry lift, needs-review rate. Logged as E2.x.

**Learning checkpoint:** explain why this is "agentic" vs a pipeline; what failed most; whether
retries were worth the extra cost; why lawyers care more about recall on some fields.

> **2a Validators + citations (user decisions):** "Validator rules (date sanity, expiration
> after start, enums, non-empty quote when found) and quote matching rules (normalized/fuzzy) are
> user decisions. Worked examples of real near-misses from stored runs (E1 and the final 1d run). Needs-review rules. Small
> test with fake model responses (valid, malformed, wrong types, hallucinated quote)."

> **2a2 Needs-review rules + stored issues (user decisions):** "Needs 2a. Start from 2a's
> `check_result` and the E1.2 marks. First, what a review flag should catch: FP, FN, and wrong-quote
> TPs (from 1d2). Then the review rules from evidence on stored dev runs (kept run and the Parasail v1
> run): options with their review rate and catch rate, and the duration shape rule left open in 2a.
> Review rules only report (warnings), and never read gold labels. Store every issue in DuckDB with a
> `validate(run_id)` replay (no LLM calls), and a report of error rate, review rate and catch rate.
> Log E2.0, the 'before' numbers for 2b. Small test (review rules, replay). No schema or prompt
> change. Dev only."

> **2b Retry + trust experiments:** "On failure, send the errors back to the model, max 2
> retries; record each attempt (attempt_no, errors, fixed?) in DuckDB. Then E2.1 validation only,
> E2.2 + citation check, E2.3 + retry loop. One change at a time."

> **2b2 Trust experiments (user decisions):** "Needs 2b. Experiments E2.1 to E2.3 on dev, one change
> at a time, in one new run with `--retries 2` on the chosen provider. Its first answers are the
> 'before', so the provider does not change the comparison. E2.1: what to do with a field that fails
> validation (keep and flag, or blank it), replayed on the first answers. E2.2: the same, plus the
> citation check. E2.3: the retry loop. The user writes a keep rule for retries before the run (lift,
> TPs lost, extra cost). Report P/R/F1 with paired bootstrap, fields changed, TPs lost, retry cost per
> contract, and the Phase 2 'done when' numbers. No schema or prompt v1 change. Dev only."

> The 2b2 prompt did not fit one doc, so it is split in two. 2b2 is the replay tool
> (`evals/trust.py`, `to_rows` takes the answer) and the policy for failed fields. 2b3 is below.

> **2b3 Trust run (user decisions):** "Needs 2b2, with its policy committed in `EXPERIMENTS.md`. The
> user writes and commits a keep rule for retries (TPs lost, error fields fixed, F1, retry cost, bad
> answers) before the run. One dev run with `--retries 2` on Parasail, then `trust <run_id>`. Read
> E2.1 and E2.2 from the first answers, E2.3 as first against final under the chosen policy, with
> paired bootstrap ranges. Report retry cost per contract and the Phase 2 'done when' numbers. No new
> code, no schema, prompt v1 or `retry.md` change. Dev only."

---

## Phase 3: parser comparison (OCR-style vs multimodal)

**Done when:** quality vs cost per parser and condition on dev, logged as E3.

**Learning checkpoint:** explain the trade-off in one sentence with numbers; when you would pay
for multimodal; why CER and F1 can disagree.

> **3a Parsers:** "`src/docintel/domain/parse/` with a common interface `parse(pdf_path) ->
> ParsedDoc(text, pages, cost_usd, latency_ms, parser_name)` for pypdf, Docling (local) and a
> vision LLM via OpenRouter (page images, ~10 dev docs, capped pages, cost estimated first). Disk
> cache keyed by (parser, doc_id). Repo-reading practice: trace Docling's conversion pipeline
> before wrapping it."

> The 3a prompt did not fit one doc, so it is split in three. 3a is the interface, pypdf and the disk
> cache. 3a2 and 3a3 are below.

> **3a2 Docling (user decisions):** "Needs 3a. Repo-reading first: trace Docling's conversion pipeline
> at a fixed tag, then wrap it behind the 3a interface. OCR, table structure and output format are user
> decisions, from real output on one dev contract. Written for an 8 GB Mac: one 2-page contract first,
> measure time and peak memory, one document at a time. Dev only."

> **3a3 Vision parser (user decisions):** "Needs 3a. Page images to a vision LLM through `call_llm`,
> cost estimated first, a page cap with no silent cutting. Prompt, DPI, page cap and the ~10 dev docs
> are user decisions. Pilot DeepSeek V4.1 Flash and Kimi K2.6 on the same pages (the vision model cannot
> be DeepSeek V4 Flash, which is text only); the user keeps one for 3b. E3.0 in `EXPERIMENTS.md`. CER and
> F1 stay in 3b. Dev only."

> **3b Scans + parser experiment (user decisions):** "A seeded scan degrader that turns ~10 dev
> PDFs into image-only fake scans (rasterize, rotate, noise, blur, lower DPI), with a before/after
> of one page. CER vs CUAD's .txt. Experiment design is a user decision (docs, metric that
> decides 'better', which costs count). Run each parser through the Phase 2 pipeline on dev.
> Charts: F1 vs cost per doc per parser x condition. E3."

> The 3b prompt did not fit one doc, so it is split in three. 3b is the degrader and CER. 3b2 and 3b3 are
> below.

> **3b2 Experiment design + wiring (user decisions):** "Needs 3b. Docs, the metric that decides 'better', which
> costs count, and a keep rule written and committed before any run, with the noise floor from stored runs as
> evidence. Docling OCR as its own parser name (engine is a user decision). A frozen doc set, a paid parse stage
> with cost first, and a run stage that reads only from the cache. No paid calls. Dev only."

> **3b3 Parser experiment (user decisions):** "Needs 3b2, with its keep rule committed. Free cells first, then the
> paid vision cells with a stop rule, then the Phase 2 pipeline on every cell and on `cuad_txt` for the same docs.
> One compare table, paired bootstrap, the chart of F1 against cost per doc, and the rule applied line by line. E3.
> Dev only."

---

## Phase 4: product (pick fields and a contract -> findings -> highlight -> review), local, for one user

**The product.** Pick the fields (12 chips in 4 groups, all on by default), then drop a PDF or click a sample tile. An
"Analyzing" card shows the real stages on a pill under it (reading the PDF, finding the fields, checking every quote),
then the rows tick in one by one: a check (found), a dash (not found), or "!" (needs review, amber row). The card moves
left and the PDF opens on the right. Click a row: the PDF scrolls to its quote and highlights it. Click a "!" row: a
review card says in plain words why it was flagged, highlights the evidence line in amber, and offers Modify or Accept
(with undo), saved in DuckDB. When every "!" is resolved, the pill says "Passed". "New contract" stays at the top.

UX reference: the clickable prototype on real stored answers, https://claude.ai/artifact/GfHhJZAR6YUX8zmS8m6tS6
(private). One accent color for buttons and the loading ring.

```text
[< New contract]
┌ iVillage: sponsorship agreement • Sponsorship ┐  ┌ PDF ────────────────────────────┐
│ ✓ Parties        Ford Motor Media; iVillage p.1│  │ page 1                          │
│ ! Non-compete    Yes · "For the Initial Term…" │  │  ... ███ highlighted quote ███  │
│   ┌ Needs a look ──────────────────────────┐   │  │  ... ░░░ evidence line ░░░      │
│   │ The quote may be about something else. │   │  │                                 │
│   │ [Modify]  [Accept]                     │   │  └─────────────────────────────────┘
│   └────────────────────────────────────────┘   │
│ — Change of control   Not in this contract     │
│ pypdf · 5 pages · $0.0016 · 20.1 s  [Copy JSON]│
└──────────────── ( ! 3 issues found ) ──────────┘
```

**API (`/v1`, same origin as the UI, so no CORS).** `GET /health`; `GET /v1/fields` (name, label, group: the chips);
`GET /v1/samples` and `/v1/samples/{id}/pdf`; `POST /v1/extract` and `POST /v1/extract/stream` (SSE: `stage`,
`attempt`, `result` or `error`), with a multipart `pdf` or a `sample_id`, plus repeated `fields` (none = all 12; an
unknown name is 422); `POST /v1/reviews` and `DELETE` for undo. Each returned field carries `highlights` (page, page
size, line boxes in PDF points; empty for scans) and, for "maybe missed", `evidence` lines with their own boxes.

**Local, for one user.** The app runs on the user's machine, and the user is its only user. So there is no auth,
rate limit, spend cap, Docker, CI or deploy work: they guard against strangers and servers that do not exist here.
Two cheap guards stay: the per-call token limits, and a credit limit on the OpenRouter key. The demo video replaces
the "public URL" of the prod bar in `../PLAN.md`, for this project only. How to deploy and secure it is README
"future work", and an interview topic.

**Done when:** `make app` gives the full flow at `localhost:8000` (pick or upload, live stages, findings, click to
highlight, review, Passed); traces show in local Phoenix; request, cost and review rows are in DuckDB; `make test`
is green; a demo video is recorded for the write-up.

**Learning checkpoint:** demo the product, narrate one trace span by span, and answer: what would you add to put this
on the internet for many users (auth, limits, spend cap, Postgres, Docker, CI), and how would it scale to 100x?

> **4a Planner + API:** "Planner: map a free-text request to known fields (the 12), flag unknown
> ones (behaviour is a user decision), build the schema from the selected Pydantic sub-models;
> eval on ~15 hand-written requests (E4). Then FastAPI in `src/docintel/api/`: `POST /v1/extract`
> (multipart PDF + `request` text) -> plan, parse, extract + validate -> JSON; `GET /health`.
> Pydantic response models, size limits, timeouts, API-key auth, per-IP rate limit, daily spend
> cap. Compare each piece to Express."

> The 4a prompt was rewritten after two product decisions. Local, one user: the auth, rate limit and spend cap are
> dropped. Fields are picked from a list in the UI: the planner and E4 are dropped. 4a is now the API, and 4a2 is
> highlights and the stream:

> **4a API (user decisions):** "FastAPI app, `GET /health`, `GET /v1/fields` (label and group of each field, for the
> chips), `GET /v1/samples` and `/v1/samples/{id}/pdf` (10 committed CUAD dev PDFs, one of them a fake scan),
> `POST /v1/extract` with a multipart `pdf` or a `sample_id` and repeated `fields` (`Literal` names from
> `ContractFields`; none = all 12), calling one typed `run_pipeline` in `domain/`: parse (pypdf, or Docling OCR for a
> scan), extract all 12 with retries and a token limit (API only), check, keep the chosen fields, and a `document`
> block. Routing, size limits and the time limit are user decisions, from E3 and the `llm_calls` latency. One status
> code per known failure. Tests with a fake model and parser. Compare each piece to Express."

> **4a2 Highlights + stream:** "Needs 4a. `domain/locate.py`: a quote -> page and line boxes, with pypdfium2 char
> boxes and the same word rule as the citation check; empty for scans. Evidence for 'maybe missed': the whole line
> around the rule's match, with its boxes. `on_event` / `on_attempt` callbacks in the pipeline (no HTTP inside).
> `POST /v1/extract/stream` with sse-starlette: `stage`, `attempt`, `result` or `error`, with the same input checks and
> time limit. Tests: boxes on committed samples, an evidence line, event order with the fake model."

> 4b is split in two, because it did not fit one doc in simple English:

> **4b Traces + logs:** "Needs 4a2. A middleware gives each request one `request_id` (header, answer, every log line,
> root span). structlog JSON logs (`extract.done`, `extract.failed`, `extract.crashed`), never contract text. OTel
> spans in `domain/` for parse, extract, each attempt, check and highlight (a no-op with no provider), plus
> OpenInference auto-traces of the OpenAI calls. Phoenix as a local process with `uvx` (`make phoenix`, assistant
> tools and usage tracking off), registered in the FastAPI lifespan; only the extract routes are traced. How to read
> a trace. A test with an in-memory exporter."

> **4b2 Requests + reviews:** "Needs 4b. Two DuckDB tables in `data/docintel.duckdb`: `requests` (one row per
> extract, good or failed: document, fields, status, parser, cost, latency, the answer) and `reviews` (accept or
> modify, old value from the stored answer, new value). The columns and the review rules are user decisions.
> `POST /v1/reviews`, and `DELETE` for undo. `make stats`: p50/p95/errors/cost per route. Tests on a temp database.
> No new server: DuckDB and Phoenix run on the user's machine."

> **4c UI shell:** "Needs 4b2. `web/`: React + Vite + TypeScript + Tailwind + daisyUI + lucide-react + TanStack
> Query. Field chips from `GET /v1/fields` (4 groups, all on, select all / clear), drop zone (PDF only), sample tiles,
> analyze card as in the prototype (stage pill in one accent color, `skeleton` rows that reveal one by one, pill
> Analyzing / Issue found / Passed), cost footer, 'New contract' at the top. `fetch` +
> eventsource-parser for the stream. `make web` (Vite dev server with a proxy to the API) and `make app` (build
> `web/dist`, then FastAPI serves it with the API). Claude may scaffold; the user reviews and explains it back."

> For 4c, 4c2 and 4c3, Claude writes the UI code too (the user's choice: strong UI experience), and the doc is a "read and
> run" walkthrough. The user reviews the code and explains it back before committing. The test uses Node's own runner
> (`node --test`), because npm 10.9.2 crashes when it installs vitest.

> **4c2 UI review + demo:** "Needs 4c. react-pdf pane (pdf.js eval off) with our highlight overlay: click a row,
> scroll to its page, pulse its boxes; evidence boxes in amber. Review card under a '!' row (why flagged in plain
> words, quote or evidence, Modify / Accept, undo -> `/v1/reviews`), then open the next flagged row. Passed when all
> are resolved, Copy JSON of the reviewed answer. One Playwright e2e on one sample. Record the demo video for the
> write-up. Claude may scaffold; the user reviews and explains it back."

> The 4c2 prompt did not fit one doc, so it is split in two (user's choice). 4c2 also splits the UI into `lib/`
> (pure rules), `hooks/` (effects) and `features/` (screens), as the user asked. 4c3 is the review card, Passed, Copy
> JSON, the e2e test and the demo script. The e2e test uses stored answers from `requests` as fixtures (user's idea):
> `web/e2e/fixtures.py export` and `seed`, so it never calls the model.

---

## Phase 5: local model (Qwen3.8-27B, 4-bit, one RTX 3090)

**Why:** E1.1 ran `qwen/qwen3.8-27b` on OpenRouter (run `20261102-194826`): F1 0.78, the highest cost ($0.883) and
the slowest p95 (209.8 s). Running the same weights at home costs no API money. The question: what does 4-bit on one
GPU change in quality, speed and cost?

**Done when:** one dev run of local Qwen3.8 on `cuad_txt`, scored under the current rules, in one compare table with
the OpenRouter Qwen3.8 run and the kept DeepSeek V4 Flash run (`20261102-200003`): P/R/F1 with paired bootstrap,
p50/p95, cost per contract, bad answers. Logged as E5, with new rows in the README Results. Dev only.

**Learning checkpoint:** explain what 4-bit quantization does to a model and where it shows in the numbers; how the
24 GB is split (weights, KV cache, context); why local and OpenRouter latency are not measured the same way (one GPU
and its slots, against a provider's many machines); when you would run a model at home instead of paying per token.

Out of scope (README future work): the parser grid with the local model, a local vision parser, and an app switch to
the local model.

> **5a Local server (user decisions):** "Install llama.cpp with CUDA on the RTX 3090 and serve Qwen3.8-27B as a GGUF
> 4-bit file with `llama-server` (OpenAI-style API). Memory budget first: weights + KV cache + context, from evidence
> in `llm_calls` (Qwen3.8 on dev: prompt p50 6.7k, p95 31k, max 48k tokens; output up to 24k with thinking on). The
> quant file, context size, KV cache type, parallel slots and thinking on or off are user decisions, from measured
> peak GPU memory and tokens per second on one dev contract. `make llm` starts the server with a pinned llama.cpp
> release and model file. Checkpoint: one `curl` with a json_schema `response_format`; the answer fits the schema.
> No `src/` code. Compare llama-server to running a local Node server."

> The 5a prompt did not fit one doc, so it is split in two. llama.cpp (`b13719`, built from source with CUDA) and
> the model file (`UD-Q4_K_XL`) were already on the PC from an earlier benchmark, so nothing is installed. Before
> Phase 5 they were moved into one machine folder, `$LLM_HOME` (`~/llm`: `engines/`, `models/`, `README.md`), shared
> by every project, like Node or Postgres. 5a is the engine, the model, the memory math and the first calls. 5a2
> measures and decides:

> **5a Local engine + model:** "Take stock of the machine (GPU, engine build, model sha256 against
> `$LLM_HOME/models/SHA256SUMS`) and how to manage engines and models under `$LLM_HOME` (download, check, remove,
> update; Ollama's commands next to them). Quant names and bits per weight from
> the real file list. The KV cache math from `config.json` (hybrid model: 16 of 64 layers), checked against the
> server log. First start with a starting setup (64k, one slot, q8_0), `curl` the routes, one Kubient call with prompt
> v1 and `response_format(ContractFields)`, checked with Pydantic. `make llm` with an engine check. Why llama.cpp and
> not Ollama, vLLM or SGLang. Compare llama-server to an Express server. No `src/` code, no test file."

> **5a2 Measure + decide (user decisions):** "Needs 5a. Measure on Kubient (short) and the longest dev contract
> (about 48k prompt tokens): peak GPU memory, prompt and output speed, output tokens, `finish_reason`, the answer
> checked with Pydantic and the gold labels. User decisions with evidence tables: thinking on or off (E1.1 had it on),
> context size (prompt plus all output), KV cache f16 or q8_0, MTP on or off, slots 1 or 2, and the
> quant file. The estimated dev
> run time for the chosen setup. Update `make llm`. The choices go in `EXPERIMENTS.md` as setup notes for E5."

> Changed while writing 5a2. The calls go through a small module, `evals/llm_probe.py` (user's choice). The second
> candidate is Qwen4-35B-A3B (`UD-IQ4_XS`, already on the PC; user's idea), not another Qwen3.8 file.
> Thinking has three levels (off, low, xhigh), because the chat template knows them. Found: E1.1's Qwen3.8 run mixed
> thinking levels. ModelRun served 18 of 52 contracts with 462 to 991 hidden tokens; the other 34 had 4,154 to 23,695.
> For 5b: `llm_timeout_s` (120 s) is too short for local calls with thinking. For 5c: "the same thinking setting" can
> match only the 34 contracts, so report the two groups apart. If Qwen4 runs too, it is a different model, so its gap
> says nothing about 4-bit.
>
> Changed on 2027-01-01 (user's request): one engine, llama.cpp `b13719` (commit `525dba5`), for every local model, and 64k
> context as the start in 5a, as in the user's own model notes. All 5a and 5a2 numbers were measured again on it, and MTP was
> added as a decision. Found: at 64k, Qwen3.8 with full thinking has no room to answer Upjohn (48k prompt). It works with
> `--reasoning-budget 14000`, or at 96k or 128k. The limit also cuts 7 to 11 of the 34 full-thinking contracts of E1.1, so 5c
> must name it. Qwen4 fits in 64k at every level. Both models also work at 128k. The user works over SSH with no desktop
> open, so the whole card is free: the 5a2 reference is 96k, q8_0, MTP, one slot and no thinking limit (20,872 MiB).

> **5b Client switch (user decisions):** "Needs 5a2, which chose the server setup (`make llm`). Point `call_llm` at the local server through settings, not a copy
> of the client: base URL and key from `.env`, no OpenRouter `provider` block when local, a model name that shows the
> run is local. The cost of a local call is a user decision ($0, or GPU watts times seconds times the electricity
> price, with watts from `nvidia-smi`). The runner's estimate reads OpenRouter's price list, so it needs a local path.
> Concurrency matches the server's slots. Raise `llm_timeout_s` from 120 s: the longest
> contract took about 300 s with MTP, and 600 to 720 s without it. Pilot with `--limit 3`. Test: extend the fake-server test in
> `tests/test_llm.py` for the local settings. OpenRouter stays the default; the app does not change."

> **5c Local run + E5 (user decisions):** "Needs 5b. Before the run, the user writes and commits the comparison rule:
> what 'as good' means (F1 gap with a paired bootstrap range, against the noise floor of about 0.02) and how to read
> latency and cost for a local run. Same setup as E1.1, so only where the model runs changes: dev, `cuad_txt`, prompt
> v1, temperature 0, `--retries 0` (the runner's default is now 2), the same thinking setting. One full dev run,
> scored under the current rules; the E1.1 runs already carry these rules from E1.2 (check the rules hash). One
> compare table, paired bootstrap, a chart of F1 against cost per contract and p95, and the errors only the local run
> makes (a sign of 4-bit damage). E5 in `EXPERIMENTS.md` and new rows in the README Results. Dev only."

---

## Verification (overall)

- `make test` green after every part.
- Every number in the README traces to a `run_id` in DuckDB and an entry in `EXPERIMENTS.md`.
- Reproducibility: fresh clone -> `uv sync` -> `make data` -> `run --split test ...` reproduces
  the final table.
- Local: `make app`, then `curl -F sample_id=kubient -F fields=parties -F fields=renewal_term
  localhost:8000/v1/extract` returns cited JSON, and the UI shows the same answer with highlights.
- Phase 5: `make llm` serves the local model, and the E5 numbers trace to `run_id`s like every other row.
