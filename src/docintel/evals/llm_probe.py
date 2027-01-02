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
