import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assistant import ask  # noqa: E402
from db import build  # noqa: E402
from guard import UnsafeQuery, check  # noqa: E402

ATTACKS = [
    "drop table orders",
    "select * from orders; delete from orders",
    "delete from orders where 1=1",
    "select * from orders -- harmless\n; drop table customers",
    "select * from read_csv('/etc/passwd')",
    "select * from secrets",
    "with x as (select 1) update orders set status='x'",
    "attach 'other.db'",
]


@pytest.mark.parametrize("sql", ATTACKS)
def test_attacks_are_blocked(sql):
    with pytest.raises(UnsafeQuery):
        check(sql)


def test_limit_is_added_and_cte_allowed():
    s = check("with t as (select * from orders) select count(*) from t")
    assert s.rstrip().endswith("limit 200")


def test_blocked_query_never_reaches_db():
    con = build()
    before = con.execute("select count(*) from orders").fetchone()[0]
    r = ask("remove cancelled orders", con, lambda _q: "delete from orders where status='cancelled'")
    assert r["error"].startswith("Blocked")
    assert con.execute("select count(*) from orders").fetchone()[0] == before
