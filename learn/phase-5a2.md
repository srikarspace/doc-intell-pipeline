# Phase 5a2: measure, then decide

In this part, you build a small tool that sends one contract to the local server and prints one row of numbers. Then you
use it to make five decisions: thinking, context, cache type, slots, and the model file. Each step has a checkpoint.

This is part 2 of 2 for Phase 5a. It uses the server and the memory math from [5a](./phase-5a.md).

## Words used in this part

Read these first. Engine, GGUF, context, KV cache, slot and thinking are in 5a.

- **Probe**: one test call that we only measure. Example: send Kubient, write down the speed.
- **Setup**: one way to start the server. Example: 64k context, one slot, f16 cache.
- **Reasoning effort**: how much the model should think. Our two models both know `off`, `low` and `xhigh` ("extra high").
- **Chat template**: a small text program inside the model file. It turns our messages into the one long text that the
  model reads. The effort is one line in that text.
- **`finish_reason`**: why the model stopped. `stop` means it was done. `length` means it had no room left.
- **f16 and q8_0**: two ways to store the KV cache, with 16 or about 8 bits per number.
- **Peak memory**: the highest GPU memory seen during a call.
- **Total speed**: the tokens per second of all slots together. Example: 2 slots at 37 tok/s give 74 tok/s.
- **MoE (mixture of experts)**: a model made of many small parts, called experts. Each token uses only a few of them.
  Example: Qwen4 has 256 experts per layer, and uses 8 for each token.

## Objectives

By the end of this part you should be able to:

1. Measure one call to the local server: memory, speed, tokens, `finish_reason`, and marks against the gold labels.
2. Explain why a context must hold the prompt, all the thinking and the answer, with a real call that failed.
3. Say what a q8_0 cache saves and what it costs, with numbers.
4. Estimate how long a dev run takes, before you start it.
5. Defend your five choices with a row from a table.

## Dependencies

Nothing new to install. This part needs:

- **From 5a**: `$LLM_HOME`, llama.cpp build 12973, and the Qwen3.8-27B file.
- **For the last decision**: `Qwen4-35B-A3B` (`UD-IQ4_XS`), which you already tested. It needs its own, newer engine:
  `$LLM_HOME/engines/llama.cpp-b13719`. Build 12973 does not know this model.
- **From earlier parts**: `build_messages` (1b), `response_format` (1a), `cuad_txt` (1c) and `score_doc` (1b2).

## The big picture

After 5a, the server runs with a starting setup: 32k context, one slot, f16 cache. Nobody checked if it is right for our
contracts. It is not: the longest dev contract does not even fit.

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
contracts on one slot. You want to find a problem in a 10 minute probe, not after a night.

**Short contracts hide problems.** Every setup in this part works on Kubient. Upjohn, the longest one, breaks two of them.

**E5 must say what it measured.** "Qwen3.8 at home" is not enough. The thinking level, cache type and engine build can all
change the answers.

## Design decisions

- **A small module, `evals/llm_probe.py`.** You run the same call about 15 times, so the numbers must come from the same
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
2. 5a guessed 3.6 hours for a dev run from E1.1's p50. That p50 is a mix too, so the guess was too low.
3. The short thinking did not clearly hurt. On those 18 contracts, F1 is 0.912, and DeepSeek V4 Flash has 0.925 on the
   same 18. On the other 34, it is 0.903 against 0.905.
</details>

### Round 2: one long contract, 64k context

Upjohn has 48,259 prompt tokens. You start the server with 65,536. Thinking is on. Guess: is there enough room?

<details><summary>Guess, then open</summary>

No. The model wrote 17,277 tokens, and 48,259 + 17,277 is exactly 65,536. The last word of its thinking was "Done.", and
the next thing would have been the JSON. So after 534 s there was no answer at all: `finish: length`.

With more room (96k), it needed 16,938 tokens, so 65,197 in total. That would have fit in 64k with 339 tokens to spare.
The two runs do not write the same text, so the need changes a little each time. A limit this close is luck.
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
2. **`out_avg` is 12,718 with full thinking.** You use this number for the run time in Step 9.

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
Q38="$LLM_HOME/engines/llama.cpp-b12973/build/bin/llama-server
  -m $LLM_HOME/models/unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf --alias qwen3.8-27b-local
  --host 127.0.0.1 --port 8080 -ngl 99 -fa on"
$Q38 -c 65536 -np 1
```

`$Q38` holds the part that never changes. After it, you type only the setup. Wait for `listening on`.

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

- Which numbers from the response do you need for the five decisions?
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
uv run python -m docintel.evals.llm_probe kubient --think off --setup q38-64k-f16
```

```text
setup q38-64k-f16 | contract kubient | think off | finish stop | prompt_tok 2373 | out_tok 476 | prompt_tps 1328 | out_tps 41.9 | ok True | tp 2 | fp 1 | fn 0 | seconds 13 | peak_mib 22954
```

13 seconds, against 146 with full thinking.

## Step 4: decision 1, how much thinking?

**Why.** This choice changes the run time the most.

Run the other five calls. The last one takes about 9 minutes:

```sh
for t in low xhigh; do uv run python -m docintel.evals.llm_probe kubient --think $t --setup q38-64k-f16; done
for t in off low xhigh; do uv run python -m docintel.evals.llm_probe upjohn --think $t --setup q38-64k-f16; done
```

The results on this PC (64k, f16, one slot). tp, fp and fn are right, made up and missed fields:

| Contract | Thinking | Output tokens | Seconds | finish | Fits the schema | tp / fp / fn |
|---|---|---|---|---|---|---|
| kubient | off | 476 | 13 | stop | yes | 2 / 1 / 0 |
| kubient | low | 1,008 | 26 | stop | yes | 2 / 0 / 0 |
| kubient | xhigh | 6,019 | 146 | stop | yes | 2 / 0 / 0 |
| upjohn | off | 1,052 | 70 | stop | yes | 8 / 1 / 0 |
| upjohn | low | 3,202 | 129 | stop | yes | 8 / 1 / 0 |
| upjohn | xhigh | 17,277 | 534 | **length** | **no** | no answer |

Here, read it like this:

1. **`low` uses about 5 to 6 times fewer tokens than `xhigh`.** The marks are the same where both gave an answer.
2. **`off` made one more mistake.** It called this Kubient sentence a non-compete: "Customer agrees not to work with ... any
   Third-Party that Customer comes to know through disclosure by Kubient". The lawyers did not.
3. **Two contracts cannot measure quality.** One field more or less is noise. Use this table for time and tokens.

Your options:

| Option | Good | Bad |
|---|---|---|
| `xhigh` | the request is the same as in E1.1; 34 of its 52 calls thought this much | slowest; needs more than 64k (decision 2) |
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

**Why.** The context must hold the prompt, all the thinking and the answer.

First, which sizes fit on the GPU? The server reserves everything at the start, so you only start it and look. Try these in
terminal 1, one after the other:

```sh
$Q38 -c 81920 -np 1
$Q38 -c 98304 -np 1
$Q38 -c 98304 -np 1 -ctk q8_0 -ctv q8_0
```

After each start, read the server's own memory in terminal 2. This line does not count the desktop:

```sh
nvidia-smi --query-compute-apps=process_name,used_memory --format=csv,noheader | grep llama-server
```

| Context | Cache | KV cache | Server memory | Starts? |
|---|---|---|---|---|
| 32k | f16 | 2,048 MiB | 18,498 MiB (5a) | yes, but Upjohn's prompt alone is 48k |
| 64k | f16 | 4,096 MiB | 20,578 MiB | yes |
| 80k | f16 | 5,120 MiB | | **no**, `CUDA error: out of memory` |
| 96k | f16 | 6,144 MiB | | **no**, `failed to allocate buffer for kv cache` |
| 64k | q8_0 | 2,176 MiB | 18,880 MiB | yes |
| 96k | q8_0 | 3,264 MiB | 20,128 MiB | yes |
| 128k | q8_0 | 4,352 MiB | about 21,400 MiB | yes, with only about 0.2 GiB free |

The card says 24,576 MiB, but programs can use only 24,112. The desktop used 2.3 to 3 GiB of that during these tests. It
changes with your open windows, so leave about 1 GiB free.

Now the need. With the 96k q8_0 server running, send the call that failed. It takes about 10 minutes:

```sh
uv run python -m docintel.evals.llm_probe upjohn --think xhigh --setup q38-96k-q8
```

```text
setup q38-96k-q8 | contract upjohn | think xhigh | finish stop | prompt_tok 48259 | out_tok 16938 | prompt_tps 1162 | out_tps 30.5 | ok True | tp 8 | fp 1 | fn 0 | seconds 597 | peak_mib 22707
```

The same request now ends with `stop`, and the marks are the same as with `low`. Here is the need for each choice:

| Your thinking choice | Largest total seen | Smallest safe context |
|---|---|---|
| `off` | 49,275 | 64k |
| `low` | 51,555 | 64k |
| `xhigh` | 65,536 (cut off) | 96k |

**Decide, and write it down.** The longest thinking in E1.1 was 24,455 output tokens. How much room is left after Upjohn's
prompt in your choice?

<details><summary>Reference decision</summary>

96k, because the thinking choice is `xhigh`. After Upjohn's 48,259 tokens, 50,045 are left. That is about double the
longest output in E1.1. 128k also starts, but it leaves too little memory for the desktop, and no contract needs it.
</details>

## Step 6: decision 3, f16 or q8_0 cache?

**Why.** q8_0 makes 96k possible. You should know its cost.

Start the 64k server again, now with q8_0, and repeat the short calls:

```sh
$Q38 -c 65536 -np 1 -ctk q8_0 -ctv q8_0
```

```sh
for c in kubient upjohn; do for t in off low; do uv run python -m docintel.evals.llm_probe $c --think $t --setup q38-64k-q8; done; done
```

| Call | Output speed f16 | Output speed q8_0 | Same answer text? | Same marks? |
|---|---|---|---|---|
| kubient, off | 41.9 tok/s | 41.5 tok/s | yes | yes |
| kubient, low | 41.7 | 41.5 | yes | yes |
| upjohn, off | 36.6 | 32.2 | yes | yes |
| upjohn, low | 36.5 | 31.9 | no | yes |

Here, read it like this:

1. **q8_0 saves 1.7 GiB at 64k.** Paper said 1.9 GiB (4,096 against 2,176 MiB). The q8_0 server also needs a bigger work
   buffer, so part of the saving is lost.
2. **It costs speed only when the cache is full.** About 12% slower on Upjohn, and 1% on Kubient.
3. **Three of four answers are the same, character for character.** The fourth has other words and the same marks. So q8_0
   changes the numbers inside the model a little, and we see no damage here.

**Decide, and write it down.** If you chose 96k, only one option fits.

<details><summary>Reference decision</summary>

q8_0. At 96k, f16 does not start. The cost is about 12% speed on the longest contracts, and most dev contracts are short.
</details>

## Step 7: decision 4, one slot or two?

**Why.** Two slots answer two contracts at once. Is the total faster, and does it fit?

With `-np 2`, the server divides `-c` by 2. So two slots of 64k need `-c 131072`:

```sh
$Q38 -c 131072 -np 2 -ctk q8_0 -ctv q8_0
```

Guess: two calls at the same time. Does each one get half the speed?

```sh
uv run python -m docintel.evals.llm_probe kubient --think low --setup q38-2x64k-q8-a &
uv run python -m docintel.evals.llm_probe kubient --think low --setup q38-2x64k-q8-b &
wait
```

| | One slot | Two slots |
|---|---|---|
| Output speed of one call | 41.5 tok/s | 37 tok/s |
| Total output speed | 41.5 tok/s | 74 tok/s |
| Time for one call | 26 s | 32 s |
| Server memory | 18,880 MiB (64k) | 21,460 MiB (2 slots of 64k) |
| Largest contract plus output | 64k, or 96k | 64k |

<details><summary>Why not half?</summary>

To write one token, the GPU reads all the weights from its memory. That reading takes most of the time. With two calls, it
reads the weights once and makes one token for each call. This is called **batching**. It is why vLLM and SGLang are so
fast with many users.
</details>

Two slots give about 1.8 times the total speed. But 2 slots of 96k need about 25.6 GiB with the desktop, on paper, so
they do not fit. You must choose between more speed and more room.

**Decide, and write it down.** Your choice must fit with decision 2.

<details><summary>Reference decision</summary>

One slot. With `xhigh`, Upjohn needs more than a 64k slot can safely give. A bad answer counts as 12 empty fields, and that
would look like damage from 4-bit.

With `low`, choose two slots of 64k. The largest total there was 51,555, so it fits, and the run is almost twice as fast.
</details>

## Step 8: decision 5, which model file?

**Why.** You have a second local model that you like. Here you measure it on the same calls.

First, the other files of Qwen3.8. You do not need to download them to reject them. With 96k and q8_0, the server uses
20,128 MiB, and 15,814 of them are weights. So everything else is about 4.3 GiB:

- `UD-Q5_K_M` (18.5 GiB) would need about 22 GiB, plus the desktop. It does not fit.
- `UD-IQ4_XS` and the other smaller files fit, but they have fewer bits. You have no memory problem to solve, so there is
  no reason to lose quality.

So `UD-Q4_K_XL` stays for Qwen3.8. The real question is Qwen4:

| | Qwen3.8-27B | Qwen4-35B-A3B |
|---|---|---|
| File | `UD-Q4_K_XL`, 17.66 GB | `UD-IQ4_XS`, 32.0 GB in 2 parts |
| Kind | every token uses all weights | MoE: every token uses 8 of 256 experts per layer |
| Weights on the GPU | 15,814 MiB | 18,656 MiB |
| In normal memory or on disk | 682 MiB | 11,320 MiB |
| Engine | build 12973 | tag b13719 |

Qwen4 has one table of 11 GB that does not have to be on the GPU. Three flags keep it on disk, and read only the rows that
are needed. They come from your own Qwen4 notes:

```sh
Q4="$LLM_HOME/engines/llama.cpp-b13719/build/bin/llama-server
  -m $LLM_HOME/models/unsloth/Qwen4-35B-A3B-GGUF/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf
  --alias qwen4-35b-local --host 127.0.0.1 --port 8080 -ngl 99 -fa on
  -lm mmap -lzm on -ot per_layer_token_embd=CPU"
$Q4 -c 65536 -np 1
```

```sh
for t in off low xhigh; do uv run python -m docintel.evals.llm_probe kubient --think $t --setup q4-64k-f16; done
for t in off low; do uv run python -m docintel.evals.llm_probe upjohn --think $t --setup q4-64k-f16; done
```

The last Qwen4 row below used `-c 98304`, to be sure that nothing is cut off. The Qwen3.8 numbers come from
Steps 4 and 5; its last row is the 96k q8_0 call. Both models, side by side:

| Contract | Thinking | Qwen3.8 output tokens | Qwen3.8 seconds | tp / fp / fn | Qwen4 output tokens | Qwen4 seconds | tp / fp / fn |
|---|---|---|---|---|---|---|---|
| kubient | off | 476 | 13 | 2 / 1 / 0 | 505 | 5 | 2 / 1 / 0 |
| kubient | low | 1,008 | 26 | 2 / 0 / 0 | 997 | 9 | 2 / 1 / 0 |
| kubient | xhigh | 6,019 | 146 | 2 / 0 / 0 | 1,210 | 11 | 2 / 1 / 0 |
| upjohn | off | 1,052 | 70 | 8 / 1 / 0 | 895 | 20 | 8 / 1 / 0 |
| upjohn | low | 3,202 | 129 | 8 / 1 / 0 | 2,696 | 36 | 8 / 2 / 0 |
| upjohn | xhigh | 16,938 | 597 | 8 / 1 / 0 | 4,115 | 47 | 8 / 1 / 0 |

Here, read it like this:

1. **Qwen4 writes about 3 times faster**: 119 to 124 tok/s, against 31 to 42. That is the MoE: less work per token.
2. **It also thinks much less at `xhigh`**: 4,115 tokens on Upjohn, against 16,938. So the call is more than 12 times faster.
3. **It found every field that Qwen3.8 found.** It also said "non-compete" on Kubient at every thinking level, and the
   lawyers did not. Again: two contracts are not a quality test. 5c is.
4. **Its memory is close to the limit.** At 64k with f16 the server needs 20,758 MiB. Once, it did not start here, because
   only 20,334 MiB was free. With q8_0, 96k needs 20,680 MiB.

Your options for 5c:

| Option | The question that E5 answers |
|---|---|
| Qwen3.8 only | "What does 4-bit at home change?" The same model, in two places |
| Qwen4 only | "Is a new local model good enough to replace a paid one?" We have no OpenRouter run of Qwen4 to compare |
| Both | both questions, in one table |

**Decide, and write it down.**

<details><summary>Reference decision</summary>

Both. Qwen3.8 stays the main run, because it is the only one with a partner on OpenRouter. Qwen4 is one more row in the
same table, and Step 9 shows that it costs very little time.

Keep the two questions apart in E5. A gap between Qwen4 and DeepSeek says nothing about 4-bit: the model is different too.
The engine build is different as well, so say that next to the speed numbers.
</details>

## Step 9: the run time, and `make llm`

**Why.** Before you start a long run, you should know how long it is.

The rule: read all prompts, then write all answers. Dev has 559,505 prompt tokens in 52 contracts.

```text
time = 559,505 / prompt speed  +  52 x output tokens per contract / total output speed
```

For Qwen3.8 with `xhigh`, q8_0 and one slot. The 12,718 comes from Step 1. We use 38 tok/s, between the short and the
long contract:

```text
559,505 / 1,200  +  52 x 12,718 / 38  =  466 s + 17,404 s  =  about 5 hours
```

The same rule for the other choices. For the rows marked *, the output per contract is only the average of our two probes, so
they are rough:

| Setup | Output per contract | Dev run |
|---|---|---|
| Qwen3.8, `xhigh`, one slot | 12,718 (E1.1) | about 5 hours |
| Qwen3.8, `low`, one slot * | 2,158 | about 1 hour |
| Qwen3.8, `low`, two slots * | 2,158 | about 35 minutes |
| Qwen3.8, `off`, one slot * | 764 | about 25 minutes |
| Qwen4, `xhigh`, one slot * | 2,663 | about 22 minutes |
| Qwen4, `low`, one slot * | 1,847 | about 16 minutes |

**Work out your own setup, and write the number down.** In 5c, you compare it with the real time.

Now update the `Makefile` with your choices:

1. Add `llm` to the `.PHONY` line. It is missing now, so a file named `llm` would stop the target from running.
2. Change `-c`, `-np`, `-ctk` and `-ctv`.
3. Add the thinking level: `--reasoning on --reasoning-effort <level>`, or `--reasoning off`. Write it even if it is the
   default, so the file shows what E5 used.
4. If Qwen4 goes to 5c, add a second target.

Watch out for the Qwen4 engine's version. That folder was downloaded without its git history, so it counts itself as build 1:

```sh
$LLM_HOME/engines/llama.cpp-b13719/build/bin/llama-server --version 2>&1 | head -1
```

```text
version: 1.2.0-dev (build 1, commit 525dba5)
```

So the check for Qwen4 must look for the commit, not for the build number.

<details><summary>Reference <code>Makefile</code> part (open after you write yours)</summary>

```make
LLM_HOME ?= $(HOME)/llm
LLAMA_BUILD := 12973
LLAMA_SERVER ?= $(LLM_HOME)/engines/llama.cpp-b$(LLAMA_BUILD)/build/bin/llama-server
LLM_MODEL ?= $(LLM_HOME)/models/unsloth/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q4_K_XL.gguf
# chosen in 5a2: 96k context, one slot, q8_0 cache, full thinking
LLM_FLAGS := --host 127.0.0.1 --port 8080 -ngl 99 -fa on -c 98304 -np 1 -ctk q8_0 -ctv q8_0 \
  --reasoning on --reasoning-effort xhigh

llm:  ## serve Qwen3.8 on http://localhost:8080 (needs llama.cpp build 12973 and the model file)
	@$(LLAMA_SERVER) --version 2>&1 | grep -q "build $(LLAMA_BUILD)" || \
	  { echo "expected llama.cpp build $(LLAMA_BUILD) at $(LLAMA_SERVER)"; exit 1; }
	$(LLAMA_SERVER) -m $(LLM_MODEL) --alias qwen3.8-27b-local $(LLM_FLAGS)

QWEN4_COMMIT := 525dba5
QWEN4_SERVER ?= $(LLM_HOME)/engines/llama.cpp-b13719/build/bin/llama-server
QWEN4_MODEL ?= $(LLM_HOME)/models/unsloth/Qwen4-35B-A3B-GGUF/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf

llm-qwen4:  ## serve Qwen4 on http://localhost:8080 (needs llama.cpp b13719; stop `make llm` first)
	@$(QWEN4_SERVER) --version 2>&1 | grep -q "commit $(QWEN4_COMMIT)" || \
	  { echo "expected llama.cpp commit $(QWEN4_COMMIT) at $(QWEN4_SERVER)"; exit 1; }
	$(QWEN4_SERVER) -m $(QWEN4_MODEL) --alias qwen4-35b-local $(LLM_FLAGS) \
	  -lm mmap -lzm on -ot per_layer_token_embd=CPU
```

Here, we:

1. Keep the shared flags in `LLM_FLAGS`. Both models then run with the same setup.
2. Check the version of each engine before the start.
3. Use the same port for both, so only one can run at a time. The GPU has no room for two.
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

## Step 10: a small test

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

**Break 1: the 5a setup with the longest contract.** Start `$Q38 -c 32768 -np 1`, and send Upjohn with `--think off`. Guess:
does it fail at once, or after some minutes?

<details><summary>What you see</summary>

```text
openai.BadRequestError: Error code: 400 - {'error': {'code': 400, 'message': 'request (48223 tokens) exceeds the available context size (32768 tokens), try increasing it', 'type': 'exceed_context_size_error', 'n_prompt_tokens': 48223, 'n_ctx': 32768}}
```

At once, with a clear message. This is the good kind of failure. The bad kind is Round 2: the prompt fits, and the call
fails 9 minutes later with an empty answer.
</details>

**Break 2: a context that does not fit.** Start `$Q38 -c 98304 -np 1`, with the f16 cache. Guess: when do you find out?

<details><summary>What you see</summary>

```text
E ggml_backend_cuda_buffer_type_alloc_buffer: allocating 6144.00 MiB on device 0: cudaMalloc failed: out of memory
E llama_init_from_model: failed to initialize the context: failed to allocate buffer for kv cache
```

After about 2 seconds. The server asks for the whole cache at the start: 6,144 MiB, the exact number from 5a's table.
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
- **Machine:** RTX 3090 (24 GB), one user, desktop running (2.3 to 3 GiB)
- **Model and engine:** <Qwen3.8-27B UD-Q4_K_XL, llama.cpp build 12973> <and / or Qwen4-35B-A3B UD-IQ4_XS, tag b13719>
- **Thinking:** <off / low / xhigh>, because <...>
- **Context, cache, slots:** <...>, because <...>
- **Measured on:** Kubient Part2 and Upjohn (dev), saved in `data/llm_probe/`. Speed and memory only, not quality.
- **Expected dev run time:** <...>
- **Known limit:** in E1.1's Qwen3.8 run, provider ModelRun served 18 of 52 contracts with very short thinking (462 to 991
  hidden tokens). So the local thinking level matches only part of that run.
```

## Gotchas

- **Peak memory counts the desktop too.** It moved by up to 0.9 GiB during our calls. When we measured the server alone, its
  memory stayed the same: it was the desktop. Use `--query-compute-apps` for the server alone.
- **A probe with the same names replaces the old file.** The file name is setup, contract and thinking level.
- **`llm_timeout_s` is 120 seconds.** With `xhigh`, both contracts took longer on Qwen3.8. 5b must change it.

## Explain back, then commit

Explain to Claude in a few sentences:

- `llm_probe.py`: why it sends `cache_prompt: false`, and why it does not use `call_llm`.
- `summary`: what happens with an empty answer, step by step.
- Your five choices, each with one number from a table.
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

1. Start the server with `--reasoning-budget 8000`. It stops the thinking after 8,000 tokens. What happens with Upjohn at 64k?
2. Qwen4 with two slots of 64k needs q8_0 (21,308 MiB). Run two calls at once. Is the total speed also 1.8 times higher?

Checklist (`../PLAN.md`): **Cost and latency tracking** (tokens per second, run time and memory for each setup).
**Structured outputs** (every full answer fits the schema; a cut-off one is caught). Next: 5b.
