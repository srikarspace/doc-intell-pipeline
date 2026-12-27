# Python for Phase 5a

This file explains the new Python in Part 5a. Read one section when the main doc links to it. Comprehensions are in
0b ([PY-4](./phase-0b.md#py-4)), `read_text` and `write_text` in 1b ([PY-2](./phase-1b.md#py-2)), and
`json.dumps` and `json.loads` in 1c ([PY-3](./phase-1c.md#py-3)).

<a id="py-1"></a>
## PY-1. `uv run python -` with a heredoc

```sh
uv run python - <<'EOF'
from docintel.evals.store import connect
...
EOF
```

1. `python -` reads the program from the terminal input, not from a file.
2. `<<'EOF'` is a heredoc: the shell sends every line up to `EOF` as that input.
3. The quotes around `'EOF'` matter. Without them, the shell changes `$` words inside before Python sees them.
4. `uv run` starts it in the project's `.venv`, so `import docintel` works.

We use it for checks that must not live in `src/`. It is a script you run once, with no file to clean up.

In Node: `node - <<'EOF' ... EOF`, or `node -e "..."` for one line.

<a id="py-2"></a>
## PY-2. A dict to a JSON file

```python
body = {
    "model": "qwen3.8-27b-local",
    "messages": build_messages(text, "v1"),
    "response_format": response_format(ContractFields),
    "temperature": 0,
}
Path("/tmp/kubient-body.json").write_text(json.dumps(body))
```

1. `body` is a normal dict. The values are lists and dicts that our own functions return.
2. `json.dumps(body)` turns it into one JSON string.
3. `write_text` saves the string. `curl -d @/tmp/kubient-body.json` then sends the file as the request body.

We save to a file because the body is long (the whole contract plus the schema). It is too long to type in a
`curl` command.

In Node: `fs.writeFileSync('/tmp/kubient-body.json', JSON.stringify(body))`.

<a id="py-3"></a>
## PY-3. Looping over a Pydantic model

```python
answer = ContractFields.model_validate_json(msg["content"])
print("fits the schema. found:", [name for name, field in answer if field.found])
```

1. `model_validate_json` reads the JSON text and checks it against the model. It raises an error if it does not
   fit, so the next line runs only for a good answer.
2. `for name, field in answer` walks the model's fields in order. Each step gives a pair: the field name
   (`"parties"`) and its value (a `Names` object).
3. The comprehension keeps the names where `field.found` is `True`.

So the loop goes over the fields of the schema, not over the JSON text. A field can never be missing.

In JS: `Object.entries(answer).filter(([, f]) => f.found).map(([name]) => name)`.
