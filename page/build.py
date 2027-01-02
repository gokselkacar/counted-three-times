"""Build index.html from the recorded files. Offline, no model, no network, no packages.

python3 -B page/build.py                      writes page/index.html
python3 -B page/build.py --site FOLDER        also writes FOLDER/index.html for the portfolio site

Reads evaluation/ and examples/proof.py. Every amount on the page comes from there.
The saved SQL runs again here in an in-memory SQLite database, only to list every
returned row and to confirm the recorded values. The page itself never runs SQL.
"""
import argparse
import base64
import hashlib
import json
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REPLAY = ROOT / "evaluation"
PORTFOLIO = "https://gokselkacar.github.io/"
FOCUS_MODEL, FOCUS_Q = "Qwen4 35B A3B", "12"
# Named after the orders that match the question on the first screen.
SETS = {"A": "One line, 3 pens", "B": "Several orders", "C": "One order, three lines"}
# Plain names for the 12 questions. The recorded wording is shown next to them.
NAMES = {
    "01": "Value of orders with a pen", "02": "Delivered within 48 hours",
    "03": "Pens sold", "04": "Orders with no item lines",
    "05": "What the goods cost to buy", "06": "Value of February 28 orders",
    "07": "Orders with two products", "08": "Repeat buyers",
    "09": "Value before adjustments", "10": "Orders with a pen, no bag",
    "11": "Value shipped to Toronto", "12": "Value of orders with three or more items"}

# One plain sentence for each wrong answer, shown under its verdict. tests/ checks them against the order rows.
MISTAKES = {
    "Qwen3.5 4B": {
        "01": "It added an order once for every pen line in it.",
        "02": "It counted every paid order. Nobody recorded when the orders arrived.",
        "05": "It added up what the goods sold for. Nobody recorded what they cost to buy.",
        "06": "It added an order once for every item line in it, and left out an order with no item lines.",
        "10": "It counted an order once for every pen line in it.",
        "12": "The code asked for a column that was not available, so the database gave no total."},
    "Qwen4 35B A3B": {
        "12": "The SQL added each order's full value once per receipt line. When several orders qualified, it returned a separate amount for each one instead of a single total."}}
WORDS = "No One Two Three Four Five Six Seven Eight".split()
# Without JavaScript only the summary, the finding, the scores and the limits have anything to show.
NOSCRIPT = ".sets,.stage,#h-how,#steps,#test,#others,#code,.told{display:none}"


def usd(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def need(ok, message):
    if not ok:
        sys.exit("Build stopped: " + message)


def load(name):
    return json.loads((REPLAY / name).read_text(encoding="utf-8"))


def database(schema, tables):
    db = sqlite3.connect(":memory:")
    db.executescript(schema)
    for table, rows in tables.items():
        db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' * len(rows[0]))})", rows)
    return db


def study():
    for line in (REPLAY / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        need(hashlib.sha256((REPLAY / name).read_bytes()).hexdigest() == digest, name + " changed")
    task, orders, reference = load("task.json"), load("orders.json"), load("reference.json")
    responses, recorded, reviews = load("responses.json"), load("recorded.json"), load("reviews.json")
    dbs = {s: database(task["schema"], orders[s]) for s in SETS}

    questions = []
    for q, wording in task["questions"].items():
        ref = reference[q]
        questions.append({"id": q, "name": NAMES[q], "text": wording, "unit": ref.get("unit"),
                          "rule": ref.get("rule"), "missing": ref.get("missing"),
                          "expected": ref.get("expected")})

    models, results, errors = [], 0, 0
    for name, replies in responses.items():
        counts = recorded[name]["counts"]
        answers = {}
        for q in task["questions"]:
            reply = json.loads(replies[q])
            outcome, review = recorded[name]["outcomes"][q], reviews[name][q]
            runs = {}
            for s, run in outcome.get("runs", {}).items():
                results += 1
                if run["status"] == "error":
                    errors += 1
                    runs[s] = {"error": run["error"]}
                    continue
                rows = [r[0] for r in dbs[s].execute(reply["sql"]).fetchall()]
                if run["shape"] == "integer":
                    need(rows == [run["value"]], f"{name} {q} {s} differs from the record")
                else:                            # the record keeps the first two rows only
                    need(repr([(v,) for v in rows[:2]]) == run["sample"], f"{name} {q} {s} rows differ")
                runs[s] = {"rows": rows}
                if "'now'" in reply["sql"]:      # the time check is always true, so the date changes nothing
                    for day in ("'1990-01-01'", "'2100-01-01'"):
                        old = [r[0] for r in dbs[s].execute(reply["sql"].replace("'now'", day)).fetchall()]
                        need(old == rows, f"{name} {q} {s} depends on the clock")
                    paid = dbs[s].execute("SELECT COUNT(*) FROM orders WHERE status = 'paid'").fetchone()[0]
                    need(rows == [paid], f"{name} {q} {s} is not the number of paid orders")
                    runs[s]["idle"] = True
            if questions[int(q) - 1]["missing"]:
                state = "declined" if q in counts["justified_abstentions"]["ids"] else "guessed"
            elif q in counts["full_credit"]["ids"]:
                state = "correct"
            else:
                state = "error" if outcome["status"] == "error" else "wrong"
            need(review["correct"] == (state in ("correct", "declined")), f"{name} {q} review disagrees with the result")
            answers[q] = {"sql": reply["sql"], "reason": reply["reason"], "note": review["note"],
                          "state": state, "runs": runs}
            plain = MISTAKES.get(name, {}).get(q)
            need(bool(plain) == (state not in ("correct", "declined")), f"{name} {q} plain explanation")
            if plain:
                answers[q]["plain"] = plain
        full, declined, slips = counts["full_credit"], counts["justified_abstentions"], counts["first_only"]["ids"]
        # What a check with the first orders alone would have let through: the correct queries and these wrong ones.
        accepted = [q for q, o in recorded[name]["outcomes"].items() if o.get("accepted")]
        need(sorted(accepted) == sorted(full["ids"] + slips), name + " accepted on the first orders")
        models.append({"name": name, "correct": [full["count"], full["of"]], "slips": slips,
                       "declined": [declined["count"], declined["of"]], "answers": answers})

    # The exhibit. Count how many item lines the recorded query matches with each order.
    focus = next(m for m in models if m["name"] == FOCUS_MODEL)["answers"][FOCUS_Q]
    trace, sets = ("SELECT o.order_id, o.total_cents, COUNT(*) FROM orders o JOIN items i "
                   "ON o.order_id = i.order_id WHERE o.status = 'paid' GROUP BY o.order_id "
                   "HAVING SUM(i.units) >= 3"), {}
    for s in SETS:
        lines, placed = {}, {o[0]: o[1] for o in orders[s]["orders"]}
        for order, _, sku, units, _ in orders[s]["items"]:
            lines.setdefault(order, []).append([units, sku.capitalize()])
        piles = [{"id": i, "cents": c, "n": n, "lines": lines[i], "placed": placed[i]}
                 for i, c, n in dbs[s].execute(trace)]
        need([p["cents"] * p["n"] for p in piles] == focus["runs"][s]["rows"], "exhibit trace " + s)
        need({str(p["id"]): p["cents"] for p in piles} == reference[FOCUS_Q]["contributions"][s], "exhibit key " + s)
        sets[s] = {"name": SETS[s], "piles": piles, "returned": focus["runs"][s]["rows"],
                   "expected": reference[FOCUS_Q]["expected"][s], "orders": len(orders[s]["orders"])}
    # Queries for answerable questions that failed, and those that the first orders alone would have accepted.
    failed = [o for m in recorded.values() for o in m["outcomes"].values() if "held" in o and not o["held"]]
    need(len(failed) == sum(a["state"] in ("wrong", "error") for m in models for a in m["answers"].values()), "failed queries")
    chance = load("random_orders.json")
    passed = [r for r in chance["queries"].values() if r["passed_the_test"]]
    need(len(passed) == sum(m["correct"][0] for m in models), "random check covers other queries")
    need(all(r["right"] == r["of"] == chance["sets"] for r in passed), "a passing query failed a random set")
    totals = {"failed": len(failed), "slipped": sum(o["accepted"] for o in failed),
              "passed": len(passed), "random": f"{chance['sets']:,}",
              "answers": sum(len(m["answers"]) for m in models), "models": len(models),
              "questions": len(questions), "results": results, "ran": results - errors, "errors": errors,
              "tried": len(chance["queries"]),
              "answerable": sum(not q["missing"] for q in questions),
              "missing": sum(bool(q["missing"]) for q in questions),
              "orders": sum(v["orders"] for v in sets.values())}
    wrong = sets["C"]
    totals.update(order=usd(wrong["piles"][0]["cents"]), said=usd(wrong["returned"][0]),
                  first=usd(sets["A"]["returned"][0]))
    guessed = sum(a["state"] == "guessed" for m in models for a in m["answers"].values())
    totals["guessed_word"], totals["writer"] = WORDS[guessed].lower(), FOCUS_MODEL.split(" ")[0]
    totals["failed_cap"], totals["slipped_word"] = WORDS[totals["failed"]], WORDS[totals["slipped"]].lower()
    totals["failed_word"], totals["models_word"] = totals["failed_cap"].lower(), WORDS[len(models)].lower()
    return {"told": {k: task[k] for k in ("instructions", "fields", "schema")}, "focus": {"model": FOCUS_MODEL, "q": FOCUS_Q}, "sets": sets,
            "questions": questions, "models": models, "totals": totals}


def examples():
    sys.path.insert(0, str(ROOT / "examples"))
    from proof import run
    data = json.loads(json.dumps(run()))
    schema = ("CREATE TABLE orders(order_id INTEGER, placed TEXT, total INTEGER);"
              "CREATE TABLE items(order_id INTEGER, line INTEGER, kind TEXT);")
    for name, example in data.items():
        db = database(schema, {"orders": example["orders"], "items": example["lines"]})
        need(example["check"]["once"] == sum(r[1] for r in example["check"]["rows"]), name + " key")
        for key, case in example["cases"].items():
            need(db.execute(case["sql"]).fetchone()[0] == case["cents"], f"{name} {key} total")
            need([list(r) for r in db.execute(case["trace_sql"])] == case["rows"], f"{name} {key} rows")
    return data


def scores(models):
    """One table row for each model. One small receipt for each question, the right answers first."""
    tick, cross = "M4 11l4 4 8-10", "M5 5l10 10M15 5L5 15"

    def cell(right, of):
        slips = "".join(f'<i class="m {"ok" if n < right else "bad"}"><svg viewBox="0 0 20 20"><path d="{tick if n < right else cross}"/></svg></i>'
                        for n in range(of))
        return f'<td><p><b>{right}</b> of {of}</p><span class="marks" aria-hidden="true">{slips}</span></td>'

    rows = []
    for m in models:
        name, version = m["name"].split(" ", 1)
        rows.append(f'<tr><th scope="row">{name} <small>{version}</small></th>{cell(*m["correct"])}{cell(*m["declined"])}</tr>')
    return "\n".join(rows)


def digest(text):
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"


def page(data, home):
    src = HERE / "src"
    css, js = (src / "style.css").read_text(encoding="utf-8"), "\n".join(
        (src / f).read_text(encoding="utf-8") for f in ("receipts.js", "app.js"))
    html = (src / "index.template.html").read_text(encoding="utf-8")
    csp = (f"default-src 'none'; style-src {digest(css)} {digest(NOSCRIPT)}; script-src {digest(js)}; "
           "img-src data:; base-uri 'none'; form-action 'none'")
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = re.sub(r"\{\{t\.(\w+)\}\}", lambda m: str(data["totals"][m[1]]), html)
    html = re.sub(r"\{\{s\.(\w)\}\}", lambda m: SETS[m[1]], html)
    for key, value in {"SCORES": scores(data["models"]), "HOME": home, "FILM": "data:image/webp;base64," + base64.b64encode((src / "film.webp").read_bytes()).decode(), "CSP": csp, "CSS": css, "NOSCRIPT": NOSCRIPT, "JS": js, "DATA": blob}.items():
        html = html.replace("{{" + key + "}}", value)
    need("{{" not in html, "a placeholder was left")
    return html


def write(folder, html):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(html, encoding="utf-8")
    print(f"{folder / 'index.html'}: {len(html.encode()):,} bytes")


def collect():
    data = study()
    data["examples"] = examples()
    return data


if __name__ == "__main__":
    options = argparse.ArgumentParser(description="Build the page from the recorded files.")
    options.add_argument("--site", type=Path, metavar="FOLDER", help="also write the portfolio site copy here")
    site = options.parse_args().site
    data = collect()
    write(HERE, page(data, PORTFOLIO))
    if site:
        write(site, page(data, PORTFOLIO))
