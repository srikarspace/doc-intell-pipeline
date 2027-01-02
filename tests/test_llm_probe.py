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
