"""Safety checks run on every generated query BEFORE it touches the database.

A model can be wrong or be talked into something harmful (prompt injection
inside a question). The guard does not trust the model:
  - exactly one statement, and it must be a SELECT / WITH query
  - no write or admin keywords anywhere (DROP, DELETE, UPDATE, INSERT, ATTACH, COPY, PRAGMA, ...)
  - only tables on the allow-list may be referenced
  - a row LIMIT is enforced if the query has none
"""
from __future__ import annotations

import re

ALLOWED_TABLES = {"customers", "products", "orders", "order_items"}
BLOCKED = r"\b(insert|update|delete|drop|alter|create|replace|truncate|attach|detach|copy|export|import|pragma|install|load|call|set|grant)\b"
MAX_ROWS = 200


class UnsafeQuery(ValueError):
    pass


def strip_comments(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", " ", sql)
    return re.sub(r"/\*.*?\*/", " ", sql, flags=re.S)


def check(sql: str) -> str:
    s = strip_comments(sql).strip().rstrip(";").strip()
    if not s:
        raise UnsafeQuery("empty query")
    if ";" in s:
        raise UnsafeQuery("multiple statements are not allowed")
    if not re.match(r"^(select|with)\b", s, re.I):
        raise UnsafeQuery("only SELECT queries are allowed")
    if re.search(BLOCKED, s, re.I):
        raise UnsafeQuery("write/admin keyword found")
    if re.search(r"\b(read_csv\w*|read_parquet|read_json\w*|glob)\s*\(", s, re.I):
        raise UnsafeQuery("file access functions are not allowed")
    ctes = {m.lower() for m in re.findall(r"(\w+)\s+as\s*\(", s, re.I)}
    tables = {t.lower() for t in re.findall(r"\b(?:from|join)\s+([a-zA-Z_][\w.]*)", s, re.I)}
    unknown = tables - ALLOWED_TABLES - ctes
    if unknown:
        raise UnsafeQuery(f"table not allowed: {', '.join(sorted(unknown))}")
    if not re.search(r"\blimit\s+\d+\s*$", s, re.I):
        s = f"{s}\nlimit {MAX_ROWS}"
    return s
