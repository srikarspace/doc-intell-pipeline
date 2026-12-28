# Python for Phase 5a2

This file explains the new Python in Part 5a2: `llm_probe.py` and its test. Read one section when the main doc links to
it. Older topics: `try` / `finally` in 1c2 ([PY-2](./phase-1c2.md#py-2)), a lambda in 4a2 ([PY-2](./phase-4a2.md#py-2)),
`dict | dict` in 0b ([PY-6](./phase-0b.md#py-6)), and `read_only=True` in 4c3 ([PY-2](./phase-4c3.md#py-2)).

<a id="py-1"></a>
## PY-1. `extra_body`, and `model_dump` on a response

```python
resp = client.chat.completions.create(
    ...,
    temperature=0,
    extra_body={"cache_prompt": False, "chat_template_kwargs": template},
)
return resp.model_dump()
```

1. The `openai` library knows the settings of OpenAI's API, like `temperature`. It does not know `cache_prompt`, because
   only llama.cpp has it.
2. `extra_body` is a dict of extra keys. The library adds them to the JSON body as they are.
3. The answer has extra keys too: `timings` and `reasoning_content`. The library keeps them.
4. `model_dump()` turns the response object into a plain dict, with the extra keys inside. So we can write
   `resp["timings"]` and save it as JSON.

We already use `extra_body` in `llm.py`, for OpenRouter's `provider` block.

In JS: `fetch(url, { body: JSON.stringify({ ...known, ...extra }) })`, then `await res.json()`.

<a id="py-2"></a>
## PY-2. `subprocess.Popen`: a program that runs beside yours

```python
watcher = subprocess.Popen(cmd.split(), stdout=subprocess.PIPE, text=True)
...
watcher.terminate()
out, _ = watcher.communicate()
```

1. `Popen` starts another program and does **not** wait for it. `subprocess.run` would wait until it ends, and this
   `nvidia-smi` never ends by itself.
2. `cmd.split()` turns `"nvidia-smi --query-gpu=..."` into a list of words. Each word is one argument.
3. `stdout=subprocess.PIPE` keeps what the program prints, so we can read it. `text=True` gives strings, not bytes.
4. `terminate()` asks the program to stop.
5. `communicate()` waits for it to stop, and returns everything it printed: `(stdout, stderr)`. The name `_` means "I do
   not use this one".

In Node: `const watcher = spawn("nvidia-smi", [...])`, then `watcher.kill()`, and collect the `data` events of `stdout`.

<a id="py-3"></a>
## PY-3. A function as an argument, and `max` over printed lines

```python
def with_peak(call):
    ...
    result = call()
    ...
    return result, seconds, max(int(line) for line in out.split())

resp, seconds, peak = with_peak(lambda: ask(text, args.think))
```

1. `with_peak` gets a function, and decides when to run it. It must start the watcher first.
2. `lambda: ask(...)` is a small function with no arguments. Without `lambda:`, Python would run `ask` first, and give
   `with_peak` only the result. Then there is nothing left to watch.
3. `out` is text like `"20470\n20482\n"`. `out.split()` cuts it at the line ends: `["20470", "20482"]`.
4. `int(line) for line in ...` turns each one into a number, and `max` keeps the biggest.
5. The function returns three values as a tuple. `resp, seconds, peak = ...` gives each one a name.

In JS: `const [resp, seconds, peak] = await withPeak(() => ask(text, think))`, and
`Math.max(...out.trim().split("\n").map(Number))`.

<a id="py-4"></a>
## PY-4. `except ValidationError: return row`

```python
try:
    answer = ContractFields.model_validate_json(choice["message"]["content"] or "")
except ValidationError:
    return row
marks = score_doc(con, doc_id, answer)
return row | {"ok": True} | {k: sum(m[k] for m in marks) for k in ("tp", "fp", "fn")}
```

1. `row` starts as a bad row: `"ok": False`, and zeros for the marks.
2. `content` can be `None` or `""` when the model ran out of room. `None or ""` gives `""`, so the next step always gets
   a string.
3. An empty or half JSON raises `ValidationError`. We catch it, and return the bad row. The numbers in it are still true.
4. For a good answer, the last line makes a new dict. A later `|` wins, so `"ok": True` replaces `"ok": False`.
5. `{k: sum(...) for k in (...)}` is a dict comprehension: it adds up `tp`, then `fp`, then `fn`, over the 12 fields.

In JS: `return { ...row, ok: true, tp, fp, fn }`.

<a id="py-5"></a>
## PY-5. An optional word in `argparse`: `nargs="?"`

```python
parser.add_argument("contract", nargs="?", choices=list(CONTRACTS))
...
if args.contract is None:
    print_table()
    return
```

1. A name without `--` is normally required. `nargs="?"` means "zero or one", so you can leave it out.
2. Left out, the value is `None`. We use that for a second job: print the table.
3. `list(CONTRACTS)` on a dict gives its keys: `["kubient", "upjohn"]`. Any other word stops with a clear message.

In Node with `commander`: `program.argument("[contract]")`. Square brackets mean optional there.

<a id="py-6"></a>
## PY-6. Columns that line up: `ljust` and `max(a, *others)`

```python
widths = {k: max(len(k), *(len(str(r[k])) for r in rows)) for k in rows[0]}
print("  ".join(k.ljust(w) for k, w in widths.items()))
```

1. For each column `k`, we need the longest text in it: the title, or one of the values.
2. The `*` opens the values into separate arguments: `max(5, 7, 11)`. It is `...` in JS: `Math.max(5, ...others)`.
3. `"ok".ljust(6)` adds spaces on the right until the text is 6 long. In JS: `"ok".padEnd(6)`.
4. `"  ".join(...)` puts the cells in one line, with two spaces between them.
