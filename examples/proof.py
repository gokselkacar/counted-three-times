"""Run the fixed SQLite examples. No database files or third-party packages."""
from collections import Counter
from contextlib import closing
from datetime import date, datetime
import json
import sqlite3
import sys

# Order ID, UTC timestamp, recorded total in cents. Line IDs are local to an order.
ORDERS = [(18, "2026-12-19 00:00:00", 4000),
          (19, "2026-12-19 13:30:00", 4000),
          (20, "2026-12-19 23:59:59", 2500)]
LINES = [(18, 1, "goods"), (18, 2, "goods"), (18, 3, "wrap"),
         (19, 1, "service"), (20, 1, "goods"), (20, 2, "wrap")]
DAY = date(2026, 12, 19)

# The trace and the aggregate share the same FROM and WHERE clauses.
BASE = "FROM orders"
JOIN = BASE + "\nJOIN items USING (order_id)"
WINDOW = "\nWHERE placed >= '2026-12-19 00:00:00'\n  AND placed <  '2026-12-20 00:00:00'"
INCLUSIVE = "\nWHERE placed BETWEEN\n  '2026-12-19 00:00:00' AND\n  '2026-12-20 00:00:00'"
GROUPED = """WITH buckets AS (
  SELECT SUM(total) AS subtotal
  FROM orders
  GROUP BY total
)
SELECT SUM(subtotal)
FROM buckets;"""


def load(db, orders, lines):
    db.executescript("""
        PRAGMA foreign_keys = ON;
        CREATE TABLE orders(order_id INTEGER PRIMARY KEY, placed TEXT, total INTEGER);
        CREATE TABLE items(order_id INTEGER REFERENCES orders, line INTEGER, kind TEXT,
                           PRIMARY KEY(order_id, line));
    """)
    db.executemany("INSERT INTO orders VALUES (?, ?, ?)", orders)
    db.executemany("INSERT INTO items VALUES (?, ?, ?)", lines)
    db.commit()
    db.execute("PRAGMA query_only = ON")


def check_inputs(orders, lines, day=None):
    """Reference calculation from input tuples only, without SQLite."""
    ids = {oid for oid, _, _ in orders}
    if len(ids) != len(orders) or any(oid not in ids for oid, _, _ in lines):
        raise ValueError("Invalid order identity")
    counts = Counter(oid for oid, _, _ in lines)
    included = [(oid, cents) for oid, placed, cents in orders
                if day is None or datetime.fromisoformat(placed).date() == day]
    once = sum(cents for _, cents in included)
    joined = sum(cents * counts[oid] for oid, cents in included)
    unique = sum({cents for oid, cents in included if counts[oid]})
    return dict(rows=included, once=once, joined=joined, distinct=unique)


def query(db, source, distinct=False, by_item=False):
    fields = "order_id, total" + (", line" if by_item else "")
    trace = f"SELECT {fields}\n{source}\nORDER BY 1" + (", 3;" if by_item else ";")
    sql = f"SELECT SUM({'DISTINCT ' if distinct else ''}total)\n{source};"
    amount = db.execute(sql).fetchone()[0]
    rows = db.execute(trace).fetchall()
    return dict(sql=sql, cents=amount, trace_sql=trace, rows=rows)


def screen(amount, parts, reference):
    # A deliberately limited heuristic. Neither test establishes order identity.
    return amount == reference["once"] and len(parts) == len(reference["rows"])


def examples(name, orders, lines):
    ref = check_inputs(orders, lines, DAY if name == "day" else None)
    with closing(sqlite3.connect(":memory:")) as db:
        load(db, orders, lines)
        if name == "day":
            cases = {"until": query(db, BASE + WINDOW), "through": query(db, BASE + INCLUSIVE)}
        elif name == "checker":
            bad = query(db, JOIN + "\nWHERE kind = 'goods'", by_item=True)
            trace = "SELECT total, SUM(total)\nFROM orders GROUP BY total ORDER BY total;"
            good = dict(sql=GROUPED, cents=db.execute(GROUPED).fetchone()[0], trace_sql=trace,
                        rows=db.execute(trace).fetchall())
            cases = {"goods": bad, "buckets": good}
            for case in cases.values():
                case["accepted"] = screen(case["cents"], case["rows"], ref)
        else:
            cases = {"orders": query(db, BASE), "join": query(db, JOIN, by_item=True),
                     "distinct": query(db, JOIN, distinct=True, by_item=True)}
            for key, expected in zip(cases, ("once", "joined", "distinct")):
                if cases[key]["cents"] != ref[expected]:
                    raise ValueError(f"{name}/{key} disagrees with input arithmetic")
    return dict(orders=orders, lines=lines, check=ref, cases=cases)


def run():
    changed = [(oid, stamp, cents + (1 if oid == 19 else 0)) for oid, stamp, cents in ORDERS]
    return {
        "base": examples("base", ORDERS, LINES),
        "extra": examples("extra", ORDERS, LINES + [(19, 2, "wrap")]),
        "empty": examples("empty", ORDERS + [(21, "2026-12-19 18:00:00", 1500)], LINES),
        "day": examples("day", ORDERS + [(22, "2026-12-20 00:00:00", 3000)],
                        LINES + [(22, 1, "goods")]),
        "checker": examples("checker", ORDERS, LINES),
        "penny": examples("checker", changed, LINES),
    }


if __name__ == "__main__":
    results = run()
    if "--json" in sys.argv:
        print(json.dumps(results, indent=2))
    else:
        print("SQLite", sqlite3.sqlite_version, "| Fictional orders | Integer cents")
        for label, sample in results.items():
            print(f"\n{label} | independent order check {sample['check']['rows']} = {sample['check']['once']}")
            for method, result in sample["cases"].items():
                status = ""
                if "accepted" in result:
                    status = " accepted" if result["accepted"] else " rejected"
                print(f"  {method}: {result['cents']}{status}  {result['rows']}")
        print("\nRefunds: unknown. Neither table records refunds.")
