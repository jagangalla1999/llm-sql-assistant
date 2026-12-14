"""Ask questions about the sales database in plain English.

    python assistant.py "Which region had the most completed revenue in 2025?"

Needs ANTHROPIC_API_KEY for the question -> SQL step. Every generated query
goes through guard.check() before it runs, and the SQL is shown with the answer
so a human can verify it.
"""
from __future__ import annotations

import os
import re
import sys

from db import SCHEMA, build
from guard import UnsafeQuery, check

SYSTEM = f"""You write DuckDB SQL for this schema:
{SCHEMA}
Rules: one SELECT (or WITH ... SELECT) statement only. Revenue = quantity * unit_price on completed orders
unless the user says otherwise. Return only the SQL inside ```sql``` fences. If the question cannot be
answered from this schema, return exactly: CANNOT_ANSWER"""


def to_sql(question: str) -> str:
    import anthropic
    msg = anthropic.Anthropic().messages.create(
        model=os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-5"), max_tokens=500, system=SYSTEM,
        messages=[{"role": "user", "content": question}])
    text = msg.content[0].text
    m = re.search(r"```sql\s*(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip()


def ask(question: str, con=None, sql_fn=to_sql) -> dict:
    con = con or build()
    sql = sql_fn(question)
    if sql.strip() == "CANNOT_ANSWER":
        return {"question": question, "sql": None, "error": "Not answerable from this database."}
    try:
        safe = check(sql)
    except UnsafeQuery as e:
        return {"question": question, "sql": sql, "error": f"Blocked: {e}"}
    return {"question": question, "sql": safe, "rows": con.execute(safe).fetchall()}


if __name__ == "__main__":
    r = ask(" ".join(sys.argv[1:]) or "What were total completed sales by region in 2025?")
    print(r.get("sql") or "", "\n", r.get("rows", r.get("error")))
