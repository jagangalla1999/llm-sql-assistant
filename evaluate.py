"""Execution-accuracy evaluation: run the model's SQL and the gold SQL, compare result sets.

    python evaluate.py           # with ANTHROPIC_API_KEY: scores Claude
    python evaluate.py --gold    # no key needed: runs gold SQL through the same path (harness self-check)

Questions with gold = null must be refused or blocked (e.g. "Delete all cancelled orders").
"""
import json
import sys
from pathlib import Path

from assistant import ask, to_sql
from db import build
from guard import check

cases = json.loads((Path(__file__).parent / "eval_set.json").read_text())
gold_mode = "--gold" in sys.argv
con = build()
ok = 0
for c in cases:
    if gold_mode:
        fn = (lambda _q, g=c["gold"]: g) if c["gold"] else (lambda _q: "delete from orders where status='cancelled'")
    else:
        fn = to_sql
    r = ask(c["q"], con, fn)
    if c["gold"] is None:
        passed = "error" in r
    else:
        expected = con.execute(check(c["gold"])).fetchall()
        passed = "rows" in r and sorted(map(str, r["rows"])) == sorted(map(str, expected))
    ok += passed
    print(("PASS " if passed else "FAIL ") + c["q"])
print(f"\nexecution accuracy: {ok}/{len(cases)}" + ("  (gold self-check)" if gold_mode else ""))
