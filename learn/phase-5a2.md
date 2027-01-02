# Phase 5a2: measure, then decide

In this part, you build a small tool that sends one contract to the local server and prints one row of numbers. Then you
use it to make six decisions: thinking, context, cache type, MTP, slots, and the model file. Each step has a checkpoint.

This is part 2 of 2 for Phase 5a. It uses the server and the memory math from [5a](./phase-5a.md).

## Words used in this part

Read these first. Engine, GGUF, context, KV cache, slot and thinking are in 5a.

- **Probe**: one test call that we only measure. Example: send Kubient, write down the speed.
- **Setup**: one way to start the server. Example: 64k context, one slot, q8_0 cache.
- **Reasoning effort**: how much the model should think. Our two models both know `off`, `low` and `xhigh` ("extra high").
- **Chat template**: a small text program inside the model file. It turns our messages into the one long text that the
  model reads. The effort is one line in that text.
- **`finish_reason`**: why the model stopped. `stop` means it was done. `length` means it had no room left.
- **f16 and q8_0**: two ways to store the KV cache, with 16 or about 8 bits per number.
- **Peak memory**: the highest GPU memory seen during a call.
- **Total speed**: the tokens per second of all slots together. Example: 2 slots at 40 tok/s give 80 tok/s.
- **MTP (multi-token prediction)**: a small part of the model that guesses the next tokens, so writing is faster. Step 7
  explains it.
- **MoE (mixture of experts)**: a model made of many small parts, called experts. Each token uses only a few of them.
  Example: Qwen4 has 256 experts per layer, and uses 8 for each token.

## Objectives

By the end of this part you should be able to:

1. Measure one call to the local server: memory, speed, tokens, `finish_reason`, and marks against the gold labels.
2. Explain why a context must hold the prompt, all the thinking and the answer, with a real call that failed.
3. Say what a q8_0 cache saves and what it costs, with numbers.
4. Estimate how long a dev run takes, before you start it.
5. Explain what MTP does, and why it speeds up writing but not reading.
6. Defend your six choices with a row from a table.

## Dependencies

Nothing new to install. This part needs:

- **From 5a**: `$LLM_HOME`, llama.cpp `b13719`, and the Qwen3.8-27B file.
- **For the last decision**: `Qwen4-35B-A3B` (`UD-IQ4_XS`), which you already tested. It runs on the same engine.
- **From earlier parts**: `build_messages` (1b), `response_format` (1a), `cuad_txt` (1c) and `score_doc` (1b2).

## The big picture

After 5a, the server runs with a starting setup: 64k context, one slot, q8_0 cache. Nobody checked it on our contracts. It is
right for almost all of them, but the longest dev contract with full thinking runs out of room.

After this part:

- `make llm` starts a server with a setup that you chose from measured numbers.
- `EXPERIMENTS.md` has a setup note for E5, so anyone can repeat it.
- **5b** points our client at this server. **5c** runs all 52 dev contracts on it.

## Remember this

> The server reserves its memory when it starts, so you find out at once if a setup fits. But a call can still fail much
> later, when the thinking uses all the context. Then you waited minutes, and you have no answer at all. So measure with
> your longest document, not with a short one.
>
> **Size the context for the longest contract plus all its thinking.**

## Why

**A dev run takes hours, so a wrong setup is expensive.** With full thinking, Qwen3.8 needs about 5 hours for 52
contracts with the 5a setup. You want to find a problem in a 10 minute probe, not after a night.

**Short contracts hide problems.** Every setup in this part works on Kubient. Upjohn, the longest one, breaks the 64k setup.

**E5 must say what it measured.** "Qwen3.8 at home" is not enough. The thinking level, cache type and engine can all
change the answers.

## Design decisions

- **A small module, `evals/llm_probe.py`.** You run the same call about 25 times, so the numbers must come from the same
  code. Other option: a script in `/tmp`, as in 5a. Then nobody can repeat the numbers later.
- **It does not use `call_llm`.** `call_llm` drops two things we need here: `timings` and the thinking text. It also sends
  OpenRouter's `provider` block. 5b changes that. Other option: change `call_llm` now, which mixes two parts.
- **It is not an eval run.** No `run_id`, and no rows in DuckDB. It saves each answer as JSON in `data/llm_probe/`. Other
  option: store it in `runs`. Then two test contracts look like a real result.
- **Two contracts: a short one and the longest one.** Kubient (2,409 prompt tokens) shows the speed quickly.
  Upjohn (48,259) shows the limits. Other option: 10 contracts. That is better for quality, but quality is 5c's job.
- **`cache_prompt: false` on every call.** The server remembers the last prompt. A second call with the same contract would
  skip most of the reading, and the prompt speed would look much too high.
- **Thinking is a server flag, not part of the request.** `make llm` sets `--reasoning-effort`. So our client sends the
  same request to OpenRouter and to the local server. Only the probe sets it per call, to try all levels on one server.

## Worked example

Real numbers from this PC and from E1.1. Guess before you open each box.

### Round 1: did E1.1 really think?

E1.1 ran Qwen3.8 on OpenRouter with "default reasoning". Nine different providers served the 52 calls. One of them,
ModelRun, served 18 calls and never used more than 1,935 output tokens. The other 34 calls used 4,710 to 24,455. The JSON
answer itself is about 300 to 1,300 tokens. Guess: what happened at ModelRun?

<details><summary>Guess, then open</summary>

It thought very little. We counted the tokens of each JSON answer and took them away from the output tokens. ModelRun's
calls have only 462 to 991 hidden tokens. At the other providers, it is 4,154 to 23,695.

So E1.1 is a mix: 34 contracts with full thinking, and 18 with very short thinking. Three things follow:

1. No local setting is "the same as E1.1" for all 52 contracts.
2. 5a guessed 3.6 hours for a dev run from E1.1's p50. That p50 is a mix too, so the guess was too low for a server without MTP.
3. The short thinking did not clearly hurt. On those 18 contracts, F1 is 0.912, and DeepSeek V4 Flash has 0.925 on the
   same 18. On the other 34, it is 0.903 against 0.905.
</details>

### Round 2: one long contract, 64k context

Upjohn has 48,259 prompt tokens. You start the server with 65,536. Thinking is on. Guess: is there enough room?

<details><summary>Guess, then open</summary>

No. The model wrote 17,277 tokens, and 48,259 + 17,277 is exactly 65,536. All of them were thinking. So after 584 s there was
no answer at all: `finish: length`.

With more room, it needed 18,148 tokens at 96k, and 18,319 and 21,544 in two runs at 128k. The runs do not write the same
text, so the need changes each time. Step 5 shows two ways to fix it.
</details>

## Project setup

```sh
touch src/docintel/evals/llm_probe.py tests/test_llm_probe.py
```

You should now have:

```text
src/docintel/evals/
├── llm_probe.py          # new: one contract, one call, one row
├── runner.py             # we use cuad_txt from here
├── scorers.py            # we use score_doc from here
└── store.py              # we use DB_PATH from here
tests/
└── test_llm_probe.py     # new
data/llm_probe/           # made by the probe, not in git
```

## Step 1: look at the evidence you already have

**Why.** E1.1 already sent all 52 dev contracts to this model. Its token counts cost nothing to read.

```sh
uv run python - <<'PY'
import duckdb

con = duckdb.connect("data/docintel.duckdb", read_only=True)
print(con.sql("""
    SELECT provider = 'ModelRun' AS modelrun, count(*) AS calls,
        min(completion_tokens) AS out_min, round(avg(completion_tokens)) AS out_avg,
        max(completion_tokens) AS out_max, max(prompt_tokens) AS prompt_max,
        max(prompt_tokens + completion_tokens) AS total_max
    FROM llm_calls WHERE run_id = '20261102-194826' GROUP BY ALL ORDER BY modelrun
"""))
PY
```

```text
┌──────────┬───────┬─────────┬─────────┬─────────┬────────────┬───────────┐
│ modelrun │ calls │ out_min │ out_avg │ out_max │ prompt_max │ total_max │
│ boolean  │ int64 │  int32  │ double  │  int32  │   int32    │   int32   │
├──────────┼───────┼─────────┼─────────┼─────────┼────────────┼───────────┤
│ false    │    34 │    4710 │ 12718.0 │   24455 │      34567 │     50390 │
│ true     │    18 │     856 │  1402.0 │    1935 │      48259 │     49944 │
└──────────┴───────┴─────────┴─────────┴─────────┴────────────┴───────────┘
```

Here, read it like this:

1. **`total_max` is 50,390.** So 64k looks like enough. But the longest contract (48,259) is in the ModelRun row, with very
   short thinking. Its real need was never measured.
2. **`out_avg` is 12,718 with full thinking.** You use this number for the run time in Step 10.

## Step 2: the probe asks the server

**Why.** Every decision needs the same call, so you write it once.

Put this in `src/docintel/evals/llm_probe.py`:

```python
"""Probe the local model: one dev contract, one call, one row of numbers. Not an eval run."""

import argparse
import json
import subprocess
import time
from pathlib import Path

import duckdb
from openai import OpenAI
from pydantic import ValidationError

from docintel.core.llm import response_format
from docintel.domain.extract.extract import build_messages
from docintel.domain.schema.fields import ContractFields
from docintel.evals.runner import cuad_txt
from docintel.evals.scorers import score_doc
from docintel.evals.store import DB_PATH

BASE_URL = "http://127.0.0.1:8080/v1"
OUT_DIR = Path("data/llm_probe")
THINK = ["off", "low", "xhigh"]  # both models know these; "xhigh" is the default of Qwen3.8
CONTRACTS = {"kubient": "KUBIENT%Part2", "upjohn": "Upjohn%"}  # short, and the longest of dev


def find_doc(con: duckdb.DuckDBPyConnection, name: str) -> str:
    """The doc_id of a probe contract. Only dev, so a probe can never open the test split."""
    (doc_id,) = con.execute(
        "SELECT doc_id FROM splits WHERE split = 'dev' AND doc_id LIKE ?", [CONTRACTS[name]]
    ).fetchone()
    return doc_id


def ask(text: str, think: str) -> dict:
    """One call to the local server. Returns the whole response as a dict."""
    template = {"enable_thinking": think != "off"}
    if think != "off":
        template["reasoning_effort"] = think
    client = OpenAI(base_url=BASE_URL, api_key="local", timeout=3600, max_retries=0)
    resp = client.chat.completions.create(
        model=client.models.list().data[0].id,
        messages=build_messages(text, "v1"),
        response_format=response_format(ContractFields),
        temperature=0,
        extra_body={
            "cache_prompt": False,  # read the whole prompt every time, or the speed is fake
            "chat_template_kwargs": template,
        },
    )
    return resp.model_dump()
```

*Python here: [`extra_body` and `model_dump`](./py/phase-5a2.md#py-1).*

Here, we:

1. Look for the contract only in the dev split. A probe can never read a test contract.
2. Ask the server for its model name, so the same code works for Qwen3.8 and Qwen4.
3. Send the same messages, schema and temperature as an eval run.
4. Give the thinking level to the chat template. For `xhigh`, the template adds this line at the top of the prompt:
   "Reasoning effort is set to xhigh. Please think carefully through the task...". For `off`, it writes an empty thinking
   block, so the model starts with the answer.
5. Wait up to one hour. The 120 s limit in `core/config.py` is too short for these calls. Remember this for 5b.

Now start a server. Stop any old one first (Ctrl+C). Terminal 1 is for the server in this whole part:

```sh
Q38="$LLM_HOME/engines/llama.cpp-b13719/build/bin/llama-server
  -m $LLM_HOME/models/unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf --alias qwen3.8-27b-local
  --host 127.0.0.1 --port 8080 -ngl 99 -fa on"
Q8="-ctk q8_0 -ctv q8_0"
$Q38 -c 65536 -np 1 $Q8
```

`$Q38` holds the part that never changes, and `$Q8` the cache type. After them, you type only the setup. Wait for `listening on`.

Checkpoint, in terminal 2:

```sh
uv run python - <<'PY'
from docintel.evals.llm_probe import ask

for think in ("off", "low", "xhigh"):
    resp = ask("This Agreement is made between Acme Inc. and Beta LLC.", think)
    print(think, resp["usage"]["prompt_tokens"], resp["choices"][0]["finish_reason"], sorted(resp["timings"])[:2])
PY
```

```text
off 625 stop ['cache_n', 'predicted_ms']
low 649 stop ['cache_n', 'predicted_ms']
xhigh 661 stop ['cache_n', 'predicted_ms']
```

The three prompts have different sizes: the thinking level really changes the text that the model reads.

## Step 3: the probe gives one row

**Why.** A call returns a big JSON. You want one line that you can compare.

**First draft it yourself.** Write `summary(con, doc_id, resp) -> dict`. Decide two things:

- Which numbers from the response do you need for the six decisions?
- What should the row say when the answer is empty or cut off? It must not crash: a cut-off answer is a result.

Then compare. Add to the bottom of `src/docintel/evals/llm_probe.py`:

<details><summary>Reference for <code>summary</code> (open after you write yours)</summary>

```python
def summary(con: duckdb.DuckDBPyConnection, doc_id: str, resp: dict) -> dict:
    """The numbers of one answer. A cut-off or broken answer gives ok=False, never a crash."""
    choice, timings = resp["choices"][0], resp["timings"]
    row = {
        "finish": choice["finish_reason"],
        "prompt_tok": resp["usage"]["prompt_tokens"],
        "out_tok": resp["usage"]["completion_tokens"],
        "prompt_tps": round(timings["prompt_per_second"]),
        "out_tps": round(timings["predicted_per_second"], 1),
        "ok": False,
        "tp": 0,
        "fp": 0,
        "fn": 0,
    }
    try:
        answer = ContractFields.model_validate_json(choice["message"]["content"] or "")
    except ValidationError:
        return row
    marks = score_doc(con, doc_id, answer)
    return row | {"ok": True} | {k: sum(m[k] for m in marks) for k in ("tp", "fp", "fn")}
```

*Python here: [`except ValidationError: return row`](./py/phase-5a2.md#py-4).*

Here, we:

1. Start with a bad row (`ok: False`). The tokens and speeds are true for a bad answer too.
2. Check the answer with Pydantic, as our client does. Empty or half JSON returns the bad row.
3. Score a good answer against the lawyers' labels, with the same rules as every eval run.
</details>

Next, the peak memory. Add this above `summary`:

```python
def with_peak(call):
    """Run `call()`, and watch the GPU memory while it runs. Returns (result, seconds, peak MiB)."""
    cmd = "nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 500"
    watcher = subprocess.Popen(cmd.split(), stdout=subprocess.PIPE, text=True)
    start = time.perf_counter()
    try:
        result = call()
    finally:
        seconds = time.perf_counter() - start
        watcher.terminate()
        out, _ = watcher.communicate()
    return result, seconds, max(int(line) for line in out.split())
```

*Python here: [`subprocess.Popen`](./py/phase-5a2.md#py-2) · [a function as an argument](./py/phase-5a2.md#py-3).*

Here, we start `nvidia-smi` beside our call. It prints the used memory twice per second. When the call ends, we stop it and
keep the biggest number. `finally` stops it even if the call fails.

Last, the command line. This is boilerplate, so copy it. Add to the bottom:

<details><summary><code>print_table</code> and <code>main</code></summary>

```python
def print_table() -> None:
    """Every saved probe, one line each."""
    rows = [json.loads(p.read_text())["row"] for p in sorted(OUT_DIR.glob("*.json"))]
    if not rows:
        raise SystemExit(f"no probes in {OUT_DIR} yet")
    widths = {k: max(len(k), *(len(str(r[k])) for r in rows)) for k in rows[0]}
    print("  ".join(k.ljust(w) for k, w in widths.items()))
    for r in rows:
        print("  ".join(str(r[k]).ljust(w) for k, w in widths.items()))


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m docintel.evals.llm_probe")
    parser.add_argument("contract", nargs="?", choices=list(CONTRACTS))
    parser.add_argument("--think", choices=THINK, default="xhigh")
    parser.add_argument("--setup", default="try", help="a short name for the server setup")
    args = parser.parse_args()
    if args.contract is None:
        print_table()
        return
    with duckdb.connect(DB_PATH, read_only=True) as con:
        doc_id = find_doc(con, args.contract)
        text = cuad_txt(con, doc_id)
        resp, seconds, peak = with_peak(lambda: ask(text, args.think))
        row = {"setup": args.setup, "contract": args.contract, "think": args.think}
        row |= summary(con, doc_id, resp) | {"seconds": round(seconds), "peak_mib": peak}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{args.setup}-{args.contract}-{args.think}.json"
    path.write_text(json.dumps({"row": row, "response": resp}))
    print(" | ".join(f"{k} {v}" for k, v in row.items()))


if __name__ == "__main__":
    main()
```
</details>

*Python here: [an optional word in `argparse`](./py/phase-5a2.md#py-5) · [columns that line up](./py/phase-5a2.md#py-6).*

Here, `--setup` is only a name that you give. The probe cannot see the server's flags, so use the same name for the same
setup. With no contract, the command prints a table of all saved probes.

Checkpoint:

```sh
uv run python -m docintel.evals.llm_probe kubient --think off --setup q38-64k-q8
```

```text
setup q38-64k-q8 | contract kubient | think off | finish stop | prompt_tok 2373 | out_tok 476 | prompt_tps 1357 | out_tps 42.9 | ok True | tp 2 | fp 1 | fn 0 | seconds 13 | peak_mib 18912
```

13 seconds, against 196 with full thinking. We ran this over SSH, with no desktop open. With a desktop, `peak_mib` is 2,300 to
3,000 higher.

## Step 4: decision 1, how much thinking?

**Why.** This choice changes the run time the most.

Run the other five calls. The last one takes about 10 minutes:

```sh
for t in low xhigh; do uv run python -m docintel.evals.llm_probe kubient --think $t --setup q38-64k-q8; done
for t in off low xhigh; do uv run python -m docintel.evals.llm_probe upjohn --think $t --setup q38-64k-q8; done
```

The results on this PC (64k, q8_0, one slot). tp, fp and fn are right, made up and missed fields:

| Contract | Thinking | Output tokens | Seconds | finish | Fits the schema | tp / fp / fn |
|---|---|---|---|---|---|---|
| kubient | off | 476 | 13 | stop | yes | 2 / 1 / 0 |
| kubient | low | 1,043 | 26 | stop | yes | 2 / 0 / 0 |
| kubient | xhigh | 8,152 | 196 | stop | yes | 2 / 0 / 0 |
| upjohn | off | 1,052 | 72 | stop | yes | 8 / 1 / 0 |
| upjohn | low | 2,838 | 127 | stop | yes | 8 / 1 / 0 |
| upjohn | xhigh | 17,277 | 584 | **length** | **no** | no answer |

Here, read it like this:

1. **`low` uses about 6 to 8 times fewer tokens than `xhigh`.** On Kubient, where both gave an answer, the marks are the same.
2. **`off` made one more mistake.** It called this Kubient sentence a non-compete: "Customer agrees not to work with ... any
   Third-Party that Customer comes to know through disclosure by Kubient". The lawyers did not.
3. **Two contracts cannot measure quality.** One field more or less is noise. Use this table for time and tokens.

Your options:

| Option | Good | Bad |
|---|---|---|
| `xhigh` | the request is the same as in E1.1; 34 of its 52 calls thought this much | slowest; the longest contract needs more than 64k (decision 2) |
| `low` | fast; closest to the 18 ModelRun calls | a different setting than most of E1.1, so E5 changes two things |
| `off` | fastest | made one more mistake here; no E1.1 call was fully without thinking |

**Decide, and write it down with one reason.** Think about E5's question: what changes when the same model runs at home?

<details><summary>Reference decision</summary>

`xhigh` for Qwen3.8. E5 compares the same model in two places, so only the place should change. `xhigh` is what the model
does when a request says nothing about thinking, and E1.1 said nothing. The run is slow, but it can run at night, and
`--resume` continues it if it stops.

`low` is the better choice for a product. It is a good extra run after E5.
</details>

## Step 5: decision 2, how much context?

**Why.** The context must hold the prompt, all the thinking and the answer. 5a started with 64k. Here you learn when it is
enough, and what to do when it is not.

First, which sizes fit on the GPU? The server reserves everything at the start, so you only start it and look. For example,
in terminal 1, one after the other:

```sh
$Q38 -c 98304 -np 1 $Q8
$Q38 -c 131072 -np 1 $Q8
```

After each start, read the server's own memory in terminal 2. This line does not count the desktop:

```sh
nvidia-smi --query-compute-apps=process_name,used_memory --format=csv,noheader | grep llama-server
```

The card says 24,576 MiB, but programs can use only 24,112. You use this PC over SSH, with no desktop open, so the server can
have almost all of it. (An open desktop would take 2,300 to 3,000 MiB.) MTP is decision 4:

| Context | Cache | KV cache | Server memory | Server memory with MTP | Fits over SSH? |
|---|---|---|---|---|---|
| 32k | f16 | 2,048 MiB | 18,452 MiB | | yes, but Upjohn's prompt alone is 48k |
| 64k | q8_0 | 2,176 MiB | 18,862 MiB | 19,496 MiB | yes, both |
| 64k | f16 | 4,096 MiB | 20,532 MiB | 21,162 MiB | yes, both |
| 80k | f16 | 5,120 MiB | 21,572 MiB | | yes |
| 96k | f16 | 6,144 MiB | 22,612 MiB | not measured | yes; with MTP about 0.8 GiB is left, on paper |
| **96k** | **q8_0** | 3,264 MiB | **20,110 MiB** | **20,872 MiB** | **yes, both; 3.2 GiB is left with MTP** |
| 128k | q8_0 | 4,352 MiB | 21,358 MiB | 22,248 MiB | yes, both; 1.8 GiB is left with MTP |
| 128k | f16 | 8,192 MiB | does not start | | no (Break 2) |

Does 128k really work, or does it only start? We joined Upjohn and four more dev contracts into one prompt of 112,295 tokens,
and sent it with `low`. Qwen3.8 gave a full answer in 297 s, and in 200 s with MTP.

Now the need. These are the largest totals (prompt plus output) that we saw for Upjohn:

| Your thinking choice | Largest total seen | Smallest safe context |
|---|---|---|
| `off` | 49,275 | 64k |
| `low` | 52,278 | 64k |
| `xhigh` | 69,803 | 96k, or 64k with a thinking limit |

So 64k is enough for `off` and `low`. For `xhigh`, only the longest contract is a problem: every other dev contract stayed
under 50,500 in E1.1. There are two ways to fix it.

**Fix A: stay at 64k, and limit the thinking.** `--reasoning-budget 14000` stops the thinking after 14,000 tokens. Then the
model must write its answer. Why 14,000? After the prompt, 65,536 - 48,259 = 17,277 tokens are left. The answer needs about
1,100, and the rest is a margin.

```sh
$Q38 -c 65536 -np 1 $Q8 --reasoning-budget 14000
```

**Fix B: more room, 96k.**

```sh
$Q38 -c 98304 -np 1 $Q8
```

With the server of your fix running, send the call that failed:

```sh
uv run python -m docintel.evals.llm_probe upjohn --think xhigh --setup q38-64k-q8-limit
```

We measured both fixes with MTP on, so your call takes about twice as long:

| Upjohn, `xhigh`, MTP on | Output tokens | Seconds | finish | tp / fp / fn |
|---|---|---|---|---|
| 64k, no limit | 17,276 | 296 | **length** | half a JSON, so no marks |
| 64k, limit 14,000 (fix A) | 15,069 | 258 | stop | 8 / 0 / 0 |
| 96k, no limit (fix B) | 18,148 | 305 | stop | 8 / 1 / 0 |
| 128k, no limit | 18,319 | 305 | stop | 8 / 1 / 0 |

Each fix has a price:

- **Fix A also changes other contracts.** In E1.1, between 7 and 11 of the 34 contracts with full thinking thought for more than
  14,000 tokens. The limit would cut them too, so they no longer run with "the same thinking as E1.1".
- **Fix B needs 1.3 GiB more memory** (20,872 against 19,496 MiB, with MTP). Over SSH, that memory is free anyway.

**Decide, and write it down.** How much room is left after Upjohn's prompt in your choice?

<details><summary>Reference decision</summary>

96k, with no thinking limit. After Upjohn's 48,259 tokens, 50,045 are left. That is about double the longest output in E1.1
(24,455), and more than double the longest one we saw here (21,544). No contract is cut, so the thinking stays the same as in
E1.1. Over SSH, it leaves 3.2 GiB free, even with MTP.

Why not 128k? It fits too, but no dev contract needs it. Use it when you have a longer document.

Why not 64k? It is enough for `off` and `low`. With `xhigh` it needs the limit, and the limit changes other contracts.

If you open the desktop one day, 96k with MTP is tight (about 0.2 to 0.9 GiB free). Close some windows, or go back to 64k.
</details>

## Step 6: decision 3, f16 or q8_0 cache?

**Why.** q8_0 makes room for a long context. You should know its cost.

A reminder from [5a, Step 3](./phase-5a.md#what-f16-and-q8_0-mean): f16 stores each cache number in 16 bits. q8_0 rounds it
to 8 bits, with one shared scale for every 32 numbers. So it takes about half the memory, with small rounding errors.

Start the 64k server again, now with the f16 cache (the default), and repeat the short calls:

```sh
$Q38 -c 65536 -np 1
```

```sh
for c in kubient upjohn; do for t in off low; do uv run python -m docintel.evals.llm_probe $c --think $t --setup q38-64k-f16; done; done
```

| Call | Output speed f16 | Output speed q8_0 | Same answer text? | Marks f16 | Marks q8_0 |
|---|---|---|---|---|---|
| kubient, off | 43.5 tok/s | 42.9 tok/s | yes | 2 / 1 / 0 | 2 / 1 / 0 |
| kubient, low | 43.7 | 43.0 | yes | 2 / 0 / 0 | 2 / 0 / 0 |
| upjohn, off | 38.0 | 33.2 | yes | 8 / 1 / 0 | 8 / 1 / 0 |
| upjohn, low | 38.0 | 33.1 | no | 8 / 0 / 0 | 8 / 1 / 0 |

Here, read it like this:

1. **q8_0 saves 1.6 GiB at 64k.** Paper said 1.9 GiB (4,096 against 2,176 MiB). The q8_0 server also needs a bigger work
   buffer, so part of the saving is lost.
2. **It costs speed only when the cache is full.** About 13% slower on Upjohn, and 1 to 2% on Kubient.
3. **Three of four answers are the same, character for character.** The fourth has other words, and one more made-up field.
   One field on one contract is noise, so we cannot say that q8_0 hurts, and we cannot say that it does not.

**Decide, and write it down.**

<details><summary>Reference decision</summary>

q8_0. At 96k with MTP, it leaves 3.2 GiB free. f16 would leave only about 0.8 GiB, and that is paper math. The price is about
13% speed on the longest contracts, and most dev contracts are short, so they hardly lose any.

f16 is a fair choice too, if you want no rounding at all in E5. Then start it once with MTP, to check that it fits.
</details>

## Step 7: decision 4, MTP on or off?

**Why.** Writing takes most of the time. MTP makes the writing faster, with the same model file.

**MTP (multi-token prediction)** is a small extra part inside the model file. It guesses the next 3 tokens. Then the big model
checks all the guesses in one step. Good guesses are kept, and wrong ones are thrown away. So the big model still decides
every token. This is called **speculative decoding**.

It is like autocomplete: you read the suggestion and press Tab, which is faster than typing. You still decide.

```sh
MTP="--spec-type draft-mtp --spec-draft-n-max 3"
$Q38 -c 65536 -np 1 $Q8 $MTP
```

Guess: where does it help more, with the JSON answer or with the thinking?

```sh
for c in kubient upjohn; do for t in off low xhigh; do uv run python -m docintel.evals.llm_probe $c --think $t --setup q38-64k-q8-mtp; done; done
```

| Call | Speed without MTP | Speed with MTP | Guesses kept | Seconds without | Seconds with |
|---|---|---|---|---|---|
| kubient, off | 42.9 tok/s | 111.8 tok/s | 96% | 13 | 6 |
| kubient, low | 43.0 | 108.0 | 91% | 26 | 11 |
| kubient, xhigh | 42.0 | 89.2 | 70% | 196 | 76 |
| upjohn, off | 33.2 | 89.6 | 99% | 72 | 55 |
| upjohn, low | 33.1 | 81.8 | 87% | 127 | 93 |
| upjohn, xhigh | 31.9 | 68.5 | 71% | 584 (cut off) | 296 (cut off) |

"Guesses kept" comes from the server log: look for `draft acceptance`.

Here, read it like this:

1. **Writing is 2.1 to 2.7 times faster.** It helps most with JSON and quotes, because they are easy to guess. Thinking is free
   text, so more guesses are wrong.
2. **Reading the prompt is not faster.** So Upjohn with `off` only goes from 72 to 55 s: most of that call is reading.
3. **It costs about 0.6 GiB** at 64k (19,496 against 18,862 MiB).
4. **The answers stay almost the same.** With `off` and `low`, three of four answer texts are identical. In theory all of them
   should be. In practice, the GPU adds numbers in another order, and a long text can then go another way. The number of
   thinking tokens changes for the same reason: Kubient with `xhigh` used 8,152 without MTP, and 6,564 with it.

**Decide, and write it down.**

<details><summary>Reference decision</summary>

On. It cuts the dev run from about 5 hours to about 2.6 (Step 10), and the weights are the same. Write it in the E5 notes,
because it changes the speed numbers.
</details>

## Step 8: decision 5, one slot or two?

**Why.** Two slots answer two contracts at once. Is the total faster, and does it fit?

With `-np 2`, the server divides `-c` by 2. So two slots of 64k need `-c 131072`:

```sh
$Q38 -c 131072 -np 2 $Q8
```

Guess: two calls at the same time. Does each one get half the speed?

```sh
uv run python -m docintel.evals.llm_probe kubient --think low --setup q38-2x64k-q8-a &
uv run python -m docintel.evals.llm_probe kubient --think low --setup q38-2x64k-q8-b &
wait
```

| | One slot | Two slots | One slot, MTP | Two slots, MTP |
|---|---|---|---|---|
| Output speed of one call | 43 tok/s | 40 tok/s | 108 tok/s | 97 tok/s |
| Total output speed | 43 tok/s | 80 tok/s | 108 tok/s | 193 tok/s |
| Time for one call | 26 s | 29 s | 11 s | 14 to 15 s |
| Server memory, 64k per slot | 18,862 MiB | 21,444 MiB | 19,496 MiB | 22,348 MiB |
| Fits over SSH? | yes | yes | yes | yes, with 1.7 GiB left |

<details><summary>Why not half?</summary>

To write one token, the GPU reads all the weights from its memory. That reading takes most of the time. With two calls, it
reads the weights once and makes one token for each call. This is called **batching**. It is why vLLM and SGLang are so
fast with many users.
</details>

Two slots give about 1.8 times the total speed, and over SSH they fit together with MTP. But each slot has only 64k. Two slots
of 96k with MTP need at least 2,176 MiB more for the cache. That is about 24,500 MiB, so they do not fit. You must choose
between more speed and more room.

**Decide, and write it down.** Your choice must fit with decisions 2 and 4.

<details><summary>Reference decision</summary>

One slot of 96k, with MTP. With `xhigh`, Upjohn does not fit in a 64k slot without a limit. A cut-off answer counts as 12 empty
fields, and that would look like damage from 4-bit.

With `low`, choose two slots of 64k with MTP. The largest total there was 52,278, so it fits, and the run is the fastest.
</details>

## Step 9: decision 6, which model file?

**Why.** You have a second local model that you like. Here you measure it on the same calls.

First, the other files of Qwen3.8. You do not need to download them to reject them. With 96k, q8_0 and MTP, the server uses
20,872 MiB, and 15,814 of them are weights. So everything else is about 4.9 GiB:

- `UD-Q5_K_M` (18.5 GiB) would need about 22.8 GiB. Over SSH it just fits on paper, with about 0.7 GiB left. But it is a new
  20 GB download, and E5 asks what **4-bit** changes.
- `UD-IQ4_XS` and the other smaller files fit, but they have fewer bits. You have no memory problem to solve, so there is
  no reason to lose quality.

So `UD-Q4_K_XL` stays for Qwen3.8. The real question is Qwen4:

| | Qwen3.8-27B | Qwen4-35B-A3B |
|---|---|---|
| File | `UD-Q4_K_XL`, 17.66 GB | `UD-IQ4_XS`, 32.0 GB in 2 parts |
| Kind | every token uses all weights | MoE: every token uses 8 of 256 experts per layer |
| Weights on the GPU | 15,814 MiB | 18,656 MiB |
| In normal memory or on disk | 682 MiB | 11,320 MiB |
| Server memory, 64k, q8_0 | 18,862 MiB, or 19,496 with MTP | 20,162 MiB |
| Engine | llama.cpp `b13719` | the same |

Qwen4 has one table of 11 GB that does not have to be on the GPU. Three flags keep it on disk, and read only the rows that
are needed:

```sh
Q4="$LLM_HOME/engines/llama.cpp-b13719/build/bin/llama-server
  -m $LLM_HOME/models/unsloth/Qwen4-35B-A3B-GGUF/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf
  --alias qwen4-35b-local --host 127.0.0.1 --port 8080 -ngl 99 -fa on
  -lm mmap -lzm on -ot per_layer_token_embd=CPU"
$Q4 -c 65536 -np 1 $Q8
```

```sh
for c in kubient upjohn; do for t in off low xhigh; do uv run python -m docintel.evals.llm_probe $c --think $t --setup q4-64k-q8; done; done
```

Both models at 64k with q8_0, side by side. Qwen3.8 has MTP on, from Step 7:

| Contract | Thinking | Qwen3.8 output tokens | Qwen3.8 seconds | tp / fp / fn | Qwen4 output tokens | Qwen4 seconds | tp / fp / fn |
|---|---|---|---|---|---|---|---|
| kubient | off | 476 | 6 | 2 / 1 / 0 | 505 | 5 | 2 / 1 / 0 |
| kubient | low | 1,017 | 11 | 2 / 0 / 0 | 906 | 8 | 2 / 1 / 0 |
| kubient | xhigh | 6,564 | 76 | 2 / 0 / 0 | 1,113 | 10 | 2 / 1 / 0 |
| upjohn | off | 1,052 | 55 | 8 / 1 / 0 | 649 | 18 | 8 / 1 / 0 |
| upjohn | low | 4,031 | 93 | 8 / 0 / 0 | 1,636 | 26 | 8 / 1 / 0 |
| upjohn | xhigh | 17,276 | 296 | cut off | 3,396 | 41 | 8 / 2 / 0 |

Here, read it like this:

1. **Qwen4 writes at about 120 tok/s without MTP**, against 32 to 43 for Qwen3.8. That is the MoE: less work per token. With
   MTP, Qwen3.8 comes close on short answers.
2. **It reads about 3 times faster**: 3,900 tok/s on Upjohn, against 1,135.
3. **It thinks much less at `xhigh`**: 3,396 tokens on Upjohn. So 64k is enough for it at every level, with no limit.
4. **It found every field that Qwen3.8 found.** It also said "non-compete" on Kubient at every thinking level, and the
   lawyers did not. Again: two contracts are not a quality test. 5c is.
5. **128k works for it too.** The server needs 21,198 MiB, so 2.8 GiB is left over SSH. The 112k prompt took 61 s.

Your options for 5c:

| Option | The question that E5 answers |
|---|---|
| Qwen3.8 only | "What does 4-bit at home change?" The same model, in two places |
| Qwen4 only | "Is a new local model good enough to replace a paid one?" We have no OpenRouter run of Qwen4 to compare |
| Both | both questions, in one table |

**Decide, and write it down.**

<details><summary>Reference decision</summary>

Both. Qwen3.8 stays the main run, because it is the only one with a partner on OpenRouter. Qwen4 is one more row in the
same table, and Step 10 shows that it costs very little time.

Keep the two questions apart in E5. A gap between Qwen4 and DeepSeek says nothing about 4-bit: the model is different too.
The engine, the context and the cache type are the same for both local models, so those cannot explain a gap between them.
</details>

## Step 10: the run time, and `make llm`

**Why.** Before you start a long run, you should know how long it is.

The rule: read all prompts, then write all answers. Dev has 559,505 prompt tokens in 52 contracts.

```text
time = 559,505 / prompt speed  +  52 x output tokens per contract / total output speed
```

For Qwen3.8 with `xhigh`, q8_0, MTP and one slot. The 12,718 comes from Step 1. We use 75 tok/s, between the short and the
long contract:

```text
559,505 / 1,150  +  52 x 12,718 / 75  =  487 s + 8,818 s  =  about 2.6 hours
```

The same rule for the other choices. For the rows marked *, the output per contract is only the average of our two probes, so
they are rough:

| Setup | Output per contract | Dev run |
|---|---|---|
| Qwen3.8, `xhigh`, no MTP | 12,718 (E1.1) | about 5 hours |
| **Qwen3.8, `xhigh`, MTP** | 12,718 (E1.1) | **about 2.6 hours** |
| Qwen3.8, `low`, no MTP * | 1,941 | about 50 minutes |
| Qwen3.8, `low`, MTP * | 2,524 | about 30 minutes |
| Qwen3.8, `low`, two slots, MTP * | 2,524 | about 20 minutes |
| Qwen3.8, `off`, MTP * | 764 | about 15 minutes |
| Qwen4, `xhigh` * | 2,255 | about 18 minutes |
| Qwen4, `low` * | 1,271 | about 11 minutes |

**Work out your own setup, and write the number down.** In 5c, you compare it with the real time.

Now update the `Makefile` with your choices:

1. Add `llm` to the `.PHONY` line. It is missing now, so a file named `llm` would stop the target from running.
2. Change `-c` to your context. For 96k, it is `-c 98304`. Check `-np`, `-ctk` and `-ctv`: they have the 5a values, one slot
   and q8_0. Add the MTP flags if you chose MTP.
3. Add the thinking level: `--reasoning on --reasoning-effort <level>`, or `--reasoning off`. Write it even if it is the
   default, so the file shows what E5 used. Add `--reasoning-budget` if you chose a limit.
4. If Qwen4 goes to 5c, add a second target. It uses the same engine, so the same check works.

<details><summary>Reference <code>Makefile</code> part (open after you write yours)</summary>

```make
LLM_HOME ?= $(HOME)/llm
LLAMA_TAG := b13719
LLAMA_COMMIT := 525dba5
LLAMA_SERVER ?= $(LLM_HOME)/engines/llama.cpp-$(LLAMA_TAG)/build/bin/llama-server
LLM_MODEL ?= $(LLM_HOME)/models/unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf
QWEN4_MODEL ?= $(LLM_HOME)/models/unsloth/Qwen4-35B-A3B-GGUF/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf
# chosen in 5a2, for both models: 96k context, one slot, q8_0 cache, full thinking
LLM_FLAGS := --host 127.0.0.1 --port 8080 -ngl 99 -fa on -c 98304 -np 1 -ctk q8_0 -ctv q8_0 \
  --reasoning on --reasoning-effort xhigh

llm-check:
	@$(LLAMA_SERVER) --version 2>&1 | grep -q "commit $(LLAMA_COMMIT)" || \
	  { echo "expected llama.cpp $(LLAMA_TAG) (commit $(LLAMA_COMMIT)) at $(LLAMA_SERVER)"; exit 1; }

llm: llm-check  ## serve Qwen3.8 on http://localhost:8080 (needs llama.cpp b13719 and the model file)
	$(LLAMA_SERVER) -m $(LLM_MODEL) --alias qwen3.8-27b-local $(LLM_FLAGS) \
	  --spec-type draft-mtp --spec-draft-n-max 3

llm-qwen4: llm-check  ## serve Qwen4 on http://localhost:8080 (stop `make llm` first)
	$(LLAMA_SERVER) -m $(QWEN4_MODEL) --alias qwen4-35b-local $(LLM_FLAGS) \
	  -lm mmap -lzm on -ot per_layer_token_embd=CPU
```

Here, we:

1. Keep the shared flags in `LLM_FLAGS`. Both models then run with the same engine and the same setup.
2. Put the engine check in its own target, `llm-check`. A name after the colon means "run this first", like `prestart` in
   `package.json`. Add `llm-check` and `llm-qwen4` to `.PHONY` too.
3. Give each model only what it needs: MTP for Qwen3.8, and the three disk flags for Qwen4.
4. Use the same port for both, so only one can run at a time. The GPU has no room for two.
</details>

Checkpoint. Start it with `make llm`, then send a call that says nothing about thinking. That is what our client will do:

<details><summary>The command</summary>

```sh
uv run python - <<'PY'
import duckdb
from openai import OpenAI

from docintel.domain.extract.extract import build_messages
from docintel.evals.llm_probe import BASE_URL, find_doc
from docintel.evals.runner import cuad_txt

con = duckdb.connect("data/docintel.duckdb", read_only=True)
messages = build_messages(cuad_txt(con, find_doc(con, "kubient")), "v1")
client = OpenAI(base_url=BASE_URL, api_key="local")
resp = client.chat.completions.create(model="any", messages=messages, temperature=0, max_tokens=5)
print("prompt tokens:", resp.usage.prompt_tokens)
PY
```
</details>

```text
prompt tokens: 2409
```

For Qwen3.8, the number shows the level: 2,373 is `off`, 2,397 is `low`, and 2,409 is `xhigh`. So the flag works, and the
request does not need to change.

## Step 11: a small test

**Why.** The probe must never hide a failed answer, and must never crash on one.

Put this in `tests/test_llm_probe.py`:

<details><summary>Full file: <code>tests/test_llm_probe.py</code></summary>

```python
"""A probe must report a broken answer as a bad row. No server, no GPU, no CUAD files."""

import json

from docintel.domain.schema.fields import CUAD_CATEGORY, ContractFields
from docintel.evals.llm_probe import summary
from docintel.evals.runner import empty_answer
from docintel.evals.store import connect


def response(content: str, finish: str = "stop") -> dict:
    """The parts of a llama-server response that `summary` reads."""
    return {
        "choices": [{"finish_reason": finish, "message": {"content": content}}],
        "usage": {"prompt_tokens": 2409, "completion_tokens": 1687},
        "timings": {"prompt_per_second": 1386.4, "predicted_per_second": 42.06},
    }


def gold(con) -> None:
    """One contract, "d1". The lawyers found only a non-compete."""
    con.execute("CREATE TABLE labels (doc_id TEXT, category TEXT, span_text TEXT, is_present BOOL)")
    con.execute("CREATE TABLE answers (doc_id TEXT, category TEXT, answer TEXT)")
    for category in CUAD_CATEGORY.values():
        present = category == CUAD_CATEGORY["non_compete"]
        span = "shall not compete" if present else None
        con.execute("INSERT INTO labels VALUES ('d1', ?, ?, ?)", [category, span, present])


def test_a_cut_off_answer_is_a_bad_row_not_a_crash():
    with connect(":memory:") as con:
        gold(con)
        for content in ("", '{"parties": {"quotes": ["Ac'):
            row = summary(con, "d1", response(content, finish="length"))
            assert (row["ok"], row["finish"], row["out_tok"]) == (False, "length", 1687)
            assert row["tp"] + row["fp"] + row["fn"] == 0


def test_a_good_answer_is_scored():
    answer = {field: empty_answer(field) for field in ContractFields.model_fields}
    answer["non_compete"] = {"quotes": ["shall not compete"], "found": True}
    answer["license_grant"] = {"quotes": ["grants a license"], "found": True}
    with connect(":memory:") as con:
        gold(con)
        row = summary(con, "d1", response(json.dumps(answer)))
    assert (row["ok"], row["tp"], row["fp"], row["fn"]) == (True, 1, 1, 0)
```
</details>

Here, the first test sends an empty answer and a half JSON, as in the 64k failure. Both must give `ok: False`, with the real
token count. The second test checks that a good answer gets its marks: one right, one made up.

```sh
uv run pytest tests/test_llm_probe.py -q
make lint
```

```text
..                                                                       [100%]
2 passed in 0.22s
```

<details><summary>Full file: <code>src/docintel/evals/llm_probe.py</code></summary>

```python
"""Probe the local model: one dev contract, one call, one row of numbers. Not an eval run."""

import argparse
import json
import subprocess
import time
from pathlib import Path

import duckdb
from openai import OpenAI
from pydantic import ValidationError

from docintel.core.llm import response_format
from docintel.domain.extract.extract import build_messages
from docintel.domain.schema.fields import ContractFields
from docintel.evals.runner import cuad_txt
from docintel.evals.scorers import score_doc
from docintel.evals.store import DB_PATH

BASE_URL = "http://127.0.0.1:8080/v1"
OUT_DIR = Path("data/llm_probe")
THINK = ["off", "low", "xhigh"]  # both models know these; "xhigh" is the default of Qwen3.8
CONTRACTS = {"kubient": "KUBIENT%Part2", "upjohn": "Upjohn%"}  # short, and the longest of dev


def find_doc(con: duckdb.DuckDBPyConnection, name: str) -> str:
    """The doc_id of a probe contract. Only dev, so a probe can never open the test split."""
    (doc_id,) = con.execute(
        "SELECT doc_id FROM splits WHERE split = 'dev' AND doc_id LIKE ?", [CONTRACTS[name]]
    ).fetchone()
    return doc_id


def ask(text: str, think: str) -> dict:
    """One call to the local server. Returns the whole response as a dict."""
    template = {"enable_thinking": think != "off"}
    if think != "off":
        template["reasoning_effort"] = think
    client = OpenAI(base_url=BASE_URL, api_key="local", timeout=3600, max_retries=0)
    resp = client.chat.completions.create(
        model=client.models.list().data[0].id,
        messages=build_messages(text, "v1"),
        response_format=response_format(ContractFields),
        temperature=0,
        extra_body={
            "cache_prompt": False,  # read the whole prompt every time, or the speed is fake
            "chat_template_kwargs": template,
        },
    )
    return resp.model_dump()


def with_peak(call):
    """Run `call()`, and watch the GPU memory while it runs. Returns (result, seconds, peak MiB)."""
    cmd = "nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 500"
    watcher = subprocess.Popen(cmd.split(), stdout=subprocess.PIPE, text=True)
    start = time.perf_counter()
    try:
        result = call()
    finally:
        seconds = time.perf_counter() - start
        watcher.terminate()
        out, _ = watcher.communicate()
    return result, seconds, max(int(line) for line in out.split())


def summary(con: duckdb.DuckDBPyConnection, doc_id: str, resp: dict) -> dict:
    """The numbers of one answer. A cut-off or broken answer gives ok=False, never a crash."""
    choice, timings = resp["choices"][0], resp["timings"]
    row = {
        "finish": choice["finish_reason"],
        "prompt_tok": resp["usage"]["prompt_tokens"],
        "out_tok": resp["usage"]["completion_tokens"],
        "prompt_tps": round(timings["prompt_per_second"]),
        "out_tps": round(timings["predicted_per_second"], 1),
        "ok": False,
        "tp": 0,
        "fp": 0,
        "fn": 0,
    }
    try:
        answer = ContractFields.model_validate_json(choice["message"]["content"] or "")
    except ValidationError:
        return row
    marks = score_doc(con, doc_id, answer)
    return row | {"ok": True} | {k: sum(m[k] for m in marks) for k in ("tp", "fp", "fn")}


def print_table() -> None:
    """Every saved probe, one line each."""
    rows = [json.loads(p.read_text())["row"] for p in sorted(OUT_DIR.glob("*.json"))]
    if not rows:
        raise SystemExit(f"no probes in {OUT_DIR} yet")
    widths = {k: max(len(k), *(len(str(r[k])) for r in rows)) for k in rows[0]}
    print("  ".join(k.ljust(w) for k, w in widths.items()))
    for r in rows:
        print("  ".join(str(r[k]).ljust(w) for k, w in widths.items()))


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m docintel.evals.llm_probe")
    parser.add_argument("contract", nargs="?", choices=list(CONTRACTS))
    parser.add_argument("--think", choices=THINK, default="xhigh")
    parser.add_argument("--setup", default="try", help="a short name for the server setup")
    args = parser.parse_args()
    if args.contract is None:
        print_table()
        return
    with duckdb.connect(DB_PATH, read_only=True) as con:
        doc_id = find_doc(con, args.contract)
        text = cuad_txt(con, doc_id)
        resp, seconds, peak = with_peak(lambda: ask(text, args.think))
        row = {"setup": args.setup, "contract": args.contract, "think": args.think}
        row |= summary(con, doc_id, resp) | {"seconds": round(seconds), "peak_mib": peak}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{args.setup}-{args.contract}-{args.think}.json"
    path.write_text(json.dumps({"row": row, "response": resp}))
    print(" | ".join(f"{k} {v}" for k, v in row.items()))


if __name__ == "__main__":
    main()
```
</details>

## Break it on purpose

**Break 1: half the context, with the longest contract.** Start `$Q38 -c 32768 -np 1 $Q8`, and send Upjohn with `--think off`. Guess:
does it fail at once, or after some minutes?

<details><summary>What you see</summary>

```text
openai.BadRequestError: Error code: 400 - {'error': {'code': 400, 'message': 'request (48223 tokens) exceeds the available context size (32768 tokens), try increasing it', 'type': 'exceed_context_size_error', 'n_prompt_tokens': 48223, 'n_ctx': 32768}}
```

At once, with a clear message. This is the good kind of failure. The bad kind is Round 2: the prompt fits, and the call
fails 10 minutes later with an empty answer.
</details>

**Break 2: a context that does not fit.** Start `$Q38 -c 131072 -np 1`, with the f16 cache. Guess: when do you find out?

<details><summary>What you see</summary>

```text
E ggml_backend_cuda_buffer_type_alloc_buffer: allocating 8192.00 MiB on device 0: cudaMalloc failed: out of memory
E llama_init_from_model: failed to initialize the context: failed to allocate buffer for kv cache
```

After about 2 seconds. The server asks for the whole cache at the start: 8,192 MiB, the exact number from 5a's table.
With q8_0, the same 128k needs only 4,352 MiB, and it starts.
</details>

## Experiment

This part makes no `run_id`: a probe is not an eval run. See all your probes in one table:

```sh
uv run python -m docintel.evals.llm_probe
```

You should see one line per probe, with the same columns as the checkpoint in Step 3. Then add this to `EXPERIMENTS.md`, and
fill in the `<...>` parts with your choices:

```markdown
## E5 setup notes: the local server
- **Date:**
- **Machine:** RTX 3090 (24 GB), one user, over SSH with no desktop open
- **Engine:** llama.cpp b13719 (commit 525dba5), the same for every local model
- **Model:** <Qwen3.8-27B UD-Q4_K_XL> <and / or Qwen4-35B-A3B UD-IQ4_XS>
- **Thinking:** <off / low / xhigh> <limit, if any>, because <...>
- **Context, cache, MTP, slots:** <...>, because <...>
- **Measured on:** Kubient Part2 and Upjohn (dev), saved in `data/llm_probe/`. Speed and memory only, not quality.
- **Expected dev run time:** <...>
- **Known limit:** in E1.1's Qwen3.8 run, provider ModelRun served 18 of 52 contracts with very short thinking (462 to 991
  hidden tokens). So the local thinking level matches only part of that run.
```

## Gotchas

- **Peak memory counts every program on the GPU.** Over SSH, that is only the server. With a desktop open, the number is higher
  and it moves. Use `--query-compute-apps` for the server alone.
- **A probe with the same names replaces the old file.** The file name is setup, contract and thinking level.
- **`llm_timeout_s` is 120 seconds.** With `xhigh`, Upjohn takes about 5 minutes on Qwen3.8 with MTP, and 10 to 12
  without it. 5b must change it.

## Explain back, then commit

Explain to Claude in a few sentences:

- `llm_probe.py`: why it sends `cache_prompt: false`, and why it does not use `call_llm`.
- `summary`: what happens with an empty answer, step by step.
- Your six choices, each with one number from a table.
- What MTP does, and why it cannot make the prompt faster.
- Why two slots are not half as fast each, and why you did or did not use them.
- What Qwen4 can and cannot tell you in E5.
- What was wrong with "E1.1 had thinking on".

Then:

```sh
git status
git add src/docintel/evals/llm_probe.py tests/test_llm_probe.py Makefile EXPERIMENTS.md PLAN.md learn/phase-5a2.md learn/py/phase-5a2.md
git commit -m "phase 5a2: measure the local setups and choose one"
```

## Conclusion

You have a tool that measures one local call, and a server setup with a reason for every flag. You also know how long the dev
run will take. Go back through the objectives and check each one without notes. Then answer:

1. A friend wants 128k context "to be safe". What do they lose on this GPU?
2. A call ends with `finish: length` and an empty answer. What are two ways to fix it, and what does each one cost?

Looking for more challenges? Try these (optional):

1. Start the server with `--reasoning-budget 8000`. Are Upjohn's marks still the same as with 14,000?
2. Start Qwen4 with two slots of 64k, and run two calls at once. Is the total speed also 1.8 times higher?

Checklist (`../PLAN.md`): **Cost and latency tracking** (tokens per second, run time and memory for each setup).
**Structured outputs** (every full answer fits the schema; a cut-off one is caught). Next: 5b.
