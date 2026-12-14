"""Build a small sample sales database in DuckDB (synthetic data)."""
import random
from datetime import date, timedelta

import duckdb

SCHEMA = """
customers(customer_id INT, name TEXT, region TEXT, segment TEXT, signup_date DATE)
products(product_id INT, name TEXT, category TEXT, unit_price DECIMAL)
orders(order_id INT, customer_id INT, order_date DATE, status TEXT)   -- status: completed, cancelled, returned
order_items(order_id INT, product_id INT, quantity INT)
"""


def build(path: str = ":memory:") -> duckdb.DuckDBPyConnection:
    rng = random.Random(4)
    con = duckdb.connect(path)
    con.execute("create table customers(customer_id int, name text, region text, segment text, signup_date date)")
    con.execute("create table products(product_id int, name text, category text, unit_price decimal(10,2))")
    con.execute("create table orders(order_id int, customer_id int, order_date date, status text)")
    con.execute("create table order_items(order_id int, product_id int, quantity int)")
    regions, segs = ["East", "West", "South", "Central"], ["Consumer", "Small Business", "Enterprise"]
    con.executemany("insert into customers values (?,?,?,?,?)",
                    [(i, f"Customer {i}", rng.choice(regions), rng.choice(segs), date(2024, 1, 1) + timedelta(days=rng.randint(0, 700)))
                     for i in range(1, 501)])
    cats = {"Laptops": (600, 1800), "Monitors": (150, 600), "Accessories": (10, 120), "Software": (50, 400)}
    prods, pid = [], 0
    for c, (lo, hi) in cats.items():
        for k in range(8):
            pid += 1
            prods.append((pid, f"{c[:-1]} {k + 1}", c, round(rng.uniform(lo, hi), 2)))
    con.executemany("insert into products values (?,?,?,?)", prods)
    orders, items = [], []
    for o in range(1, 4001):
        orders.append((o, rng.randint(1, 500), date(2025, 1, 1) + timedelta(days=rng.randint(0, 364)),
                       rng.choices(["completed", "cancelled", "returned"], [88, 7, 5])[0]))
        for _ in range(rng.randint(1, 3)):
            items.append((o, rng.randint(1, pid), rng.choice([1, 1, 2, 3])))
    con.executemany("insert into orders values (?,?,?,?)", orders)
    con.executemany("insert into order_items values (?,?,?)", items)
    return con
