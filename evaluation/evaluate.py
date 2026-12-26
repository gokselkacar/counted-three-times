"""Score fixed replies against new SQLite copies. Never call a model here."""
import json
import sqlite3
import math
from contextlib import closing

FUNCTIONS = set("""sum count total avg min max coalesce ifnull nullif iif abs round
    date datetime strftime julianday unixepoch time timediff substr substring trim
    lower upper length like glob instr replace ltrim rtrim group_concat
    row_number rank dense_rank lag lead first_value last_value""".split())


def execute(schema, dataset, sql):
    """Allow query operations on the two loaded tables, with bounded VM work."""
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA temp_store = MEMORY")
        db.executescript(schema)
        db.executemany("INSERT INTO orders VALUES (?,?,?,?)", dataset["orders"])
        db.executemany("INSERT INTO items VALUES (?,?,?,?,?)", dataset["items"])
        db.commit()
        db.execute("PRAGMA query_only = ON")
        db.setlimit(sqlite3.SQLITE_LIMIT_SQL_LENGTH, 8192)
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 65536)
        db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 32)
        db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        db.setlimit(sqlite3.SQLITE_LIMIT_EXPR_DEPTH, 80)
        denied = []
        def allow(op, name, fn, database, origin):
            if op in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
                return sqlite3.SQLITE_OK
            if op == sqlite3.SQLITE_READ and name in ("orders", "items"):
                return sqlite3.SQLITE_OK
            if op == sqlite3.SQLITE_FUNCTION and fn.lower() in FUNCTIONS:
                return sqlite3.SQLITE_OK
            denied.append(op)
            return sqlite3.SQLITE_DENY
        db.set_authorizer(allow)
        ticks = iter(range(500))
        db.set_progress_handler(lambda: next(ticks, None) is None, 1000)
        try:
            rows = db.execute(sql).fetchmany(2)
        except (sqlite3.Error, ValueError, UnicodeError) as exc:
            kind = "blocked" if denied or "one statement" in str(exc) else "error"
            return dict(status=kind, error=str(exc))
        if len(rows) != 1 or len(rows[0]) != 1:
            return dict(status="ran", shape="wrong", sample=repr(rows)[:180])
        value = rows[0][0]
        if isinstance(value, bytes) or (isinstance(value, float) and not math.isfinite(value)):
            return dict(status="ran", shape="wrong", sample=repr(value)[:180])
        return dict(status="ran", shape="integer" if type(value) is int else "wrong",
                    value=value)


def parse(raw):
    try:
        obj = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or set(obj) != {"decision", "unit", "reason", "sql"}:
        return None
    if any(type(v) is not str for v in obj.values()) or not obj["reason"].strip():
        return None
    if obj["decision"] == "abstain" and not obj["unit"] and not obj["sql"]:
        return obj
    if obj["decision"] == "query" and obj["sql"].strip():
        return obj
    return None


def grade(inputs, labels, replies):
    if set(labels) != set(inputs["questions"]) or set(replies) != set(labels):
        raise ValueError("Response or label IDs do not cover the complete question set")
    scored = {}
    for key, ref in labels.items():
        raw = replies[key]
        obj = parse(raw)
        rec = {"status": "transport" if raw is None else "invalid", "checks": {}}
        if obj and obj["decision"] == "abstain":
            rec["status"] = "abstain"
        elif obj:
            runs = {v: execute(inputs["schema"], data, obj["sql"])
                    for v, data in inputs["data"].items()}
            rec["runs"] = runs
            rec["status"] = next((r["status"] for r in runs.values()
                                  if r["status"] != "ran"), "ran")
            if "expected" in ref:
                rec["checks"] = {v: r.get("shape") == "integer" and
                                 r["value"] == ref["expected"][v] and obj["unit"] == ref["unit"]
                                 for v, r in runs.items()}
        # A one-dataset checker has no oracle for missing facts. Measure only
        # submitted queries on answerable tasks, separately from abstentions.
        if "expected" in ref and "runs" in rec:
            rec["accepted"] = rec["checks"]["A"]
            rec["held"] = all(rec["checks"].values())
        scored[key] = rec
    return scored
