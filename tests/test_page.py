"""The page must show what the data says. The expected numbers here are worked out again from the order rows."""
import base64
import hashlib
import json
import re
import sqlite3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "page"))
import build  # noqa: E402

HTML = (ROOT / "page" / "index.html").read_text(encoding="utf-8")
SHOWN = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', HTML, re.S)[1])


def read(name):
    return json.loads((ROOT / "evaluation" / name).read_text(encoding="utf-8"))


def dollars(cents):
    return f"${cents // 100}.{cents % 100:02d}"


def answers(sql, tables):
    """Every row the saved query returns, or None if the database rejects it."""
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(read("task.json")["schema"])
        db.executemany("INSERT INTO orders VALUES (?,?,?,?)", tables["orders"])
        db.executemany("INSERT INTO items VALUES (?,?,?,?,?)", tables["items"])
        return [row[0] for row in db.execute(sql)]
    except sqlite3.Error:
        return None
    finally:
        db.close()


class Page(unittest.TestCase):
    def test_page_is_built_from_the_current_files(self):
        self.assertEqual(build.page(build.collect(), build.PORTFOLIO), HTML, "Run python3 -B page/build.py")

    def test_receipts_and_totals_match_the_order_rows(self):
        for key, tables in read("orders.json").items():
            items = {}
            for order, _, _, units, _ in tables["items"]:
                items.setdefault(order, []).append(units)
            wanted = {o: total for o, _, status, total in tables["orders"]
                      if status == "paid" and sum(items.get(o, [])) >= 3}
            shown = SHOWN["sets"][key]
            self.assertEqual({p["id"]: p["cents"] for p in shown["piles"]}, wanted)
            self.assertEqual({p["id"]: p["n"] for p in shown["piles"]}, {o: len(items[o]) for o in wanted})
            self.assertEqual(shown["expected"], sum(wanted.values()))
            self.assertEqual(shown["returned"], [cents * len(items[o]) for o, cents in wanted.items()])

    def test_names_of_the_three_groups_describe_the_matching_orders(self):
        lines = {s["name"]: [p["n"] for p in s["piles"]] for s in SHOWN["sets"].values()}
        self.assertEqual(lines["One line, 3 pens"], [1])
        self.assertEqual(SHOWN["sets"]["A"]["piles"][0]["lines"], [[3, "Pen"]])
        self.assertEqual(lines["One order, three lines"], [3])
        self.assertGreater(len(lines["Several orders"]), 1)

    def test_the_recorded_orders_expose_three_handwritten_mistakes(self):
        """Break a right query in three ways. No AI wrote these. The three groups of orders must expose each one."""
        good = ("SELECT COALESCE(SUM(total_cents), 0) FROM orders WHERE status = 'paid' AND order_id IN "
                "(SELECT order_id FROM items GROUP BY order_id HAVING SUM(units) >= 3)")
        def totals(sql):
            return [answers(sql, tables)[0] for tables in read("orders.json").values()]
        right = totals(good)
        self.assertEqual(right, [s["expected"] for s in SHOWN["sets"].values()])
        several_lines = totals("SELECT SUM(t) FROM (SELECT o.total_cents * COUNT(*) t FROM orders o JOIN items i USING (order_id) "
                               "WHERE status = 'paid' GROUP BY o.order_id HAVING SUM(units) >= 3)")
        same_item, cancelled = totals(good.replace("SUM(units)", "COUNT(*)")), totals(good.replace("status = 'paid' AND ", ""))
        for wrong in (several_lines, same_item, cancelled):
            self.assertNotEqual(wrong, right)

    def test_text_outside_the_script_shows_the_recorded_numbers(self):
        """The headline, the finding and the scores are plain HTML, so they also show without JavaScript."""
        text = re.sub(r"<[^>]+>", " ", re.search(r"<main>.*</main>", HTML, re.S)[0])
        text = " ".join(text.split())
        wrong, first = SHOWN["sets"]["C"], SHOWN["sets"]["A"]
        order, said = wrong["piles"][0]["cents"], wrong["returned"][0]
        self.assertIn(f"An AI's SQL counted one {dollars(order)} order three times", text)
        self.assertIn(f"The database added {dollars(order)} for each line on the receipt and returned {dollars(said)}.", text)
        self.assertIn(f'Try "{first["name"]}". The same SQL got that total right.', text)
        self.assertIn(f'In the first set, "{first["name"]}", only one paid order had at least 3 items. All 3 pens were on one line', text)
        self.assertEqual(first["returned"], [first["expected"]])
        self.assertIn(f"so the SQL counted {dollars(first['returned'][0])} once", text)
        self.assertEqual(SHOWN["focus"]["model"].split(" ")[0], "Qwen4")
        self.assertIn(f"Qwen4 wrote the SQL that counted the {dollars(order)} order three times", text)
        recorded = read("recorded.json")
        wrong_of = {k: sum(m["counts"][k]["of"] - m["counts"][k]["count"] for m in recorded.values()) for k in ("full_credit", "justified_abstentions")}
        self.assertEqual(wrong_of, {"full_credit": 5, "justified_abstentions": 2})
        self.assertEqual({m["counts"]["full_credit"]["of"] for m in recorded.values()}, {8})
        self.assertEqual(len(recorded), 3)
        self.assertIn("three AI models the same 12 questions about fictional orders. The records held enough information to answer 8 of them. I checked the 24 answers to those 8 questions on three sets of orders. Five answers were wrong. Testing only the first set would have missed three of those five mistakes.", text)
        self.assertIn("The table scores the 8 questions above separately from the other 4. Each of those 4 needed a fact the records didn't include. The right answer was to say what was missing. The models made two more mistakes on those questions.", text)
        runs = [r["status"] for m in recorded.values() for o in m["outcomes"].values() for r in o.get("runs", {}).values()]
        self.assertIn(f"Of {len(runs)} runs, {runs.count('ran')} returned a result and {runs.count('error')} ended in an error.", text)
        self.assertIn(f"I ran the {len(read('random_orders.json')['queries'])} queries for the 8 questions with enough information on 3,000 random sets", text)
        for name, model in recorded.items():
            right, told = model["counts"]["full_credit"], model["counts"]["justified_abstentions"]
            self.assertIn(f"{name} {right['count']} of {right['of']} {told['count']} of {told['of']}", text)
        body = re.search(r'<table class="scores">.*?</table>', HTML, re.S)[0]
        self.assertEqual(body.count('class="m ok"'), sum(m["counts"][k]["count"] for m in recorded.values() for k in ("full_credit", "justified_abstentions")))
        self.assertEqual(body.count('class="m bad"') + body.count('class="m ok"'), 36)

    def test_every_recorded_answer_is_shown_with_its_real_result(self):
        orders, replies = read("orders.json"), read("responses.json")
        for model in SHOWN["models"]:
            for q, answer in model["answers"].items():
                sql = json.loads(replies[model["name"]][q])["sql"]
                for key, run in answer["runs"].items():
                    self.assertEqual(run.get("rows"), answers(sql, orders[key]), f"{model['name']} {q} {key}")

    def test_queries_that_the_first_orders_alone_would_pass(self):
        """Run each saved query on the first orders and on all three groups, then compare with the independent totals."""
        orders, replies, reference = read("orders.json"), read("responses.json"), read("reference.json")
        slipped = {}
        for model in SHOWN["models"]:
            for q, ref in reference.items():
                reply = json.loads(replies[model["name"]][q])
                if "expected" not in ref or not reply["sql"]:
                    continue
                right = {s: answers(reply["sql"], orders[s]) == [ref["expected"][s]] for s in orders}
                if right["A"] and not all(right.values()):
                    slipped.setdefault(model["name"], []).append(q)
        self.assertEqual({m["name"]: m["slips"] for m in SHOWN["models"] if m["slips"]}, slipped)
        self.assertEqual(SHOWN["totals"]["slipped"], sum(map(len, slipped.values())))

    def test_the_plain_explanations_account_for_the_wrong_results(self):
        """Repeat orders the way each sentence says, by hand, and compare with what the query returned."""
        plain = {m["name"]: {q: a["plain"] for q, a in m["answers"].items() if "plain" in a} for m in SHOWN["models"]}
        self.assertEqual({name: sorted(texts) for name, texts in plain.items() if texts},
                         {"Qwen3.5 4B": ["01", "02", "05", "06", "10", "12"], "Qwen4 35B A3B": ["12"]})
        runs = {m["name"]: {q: a["runs"] for q, a in m["answers"].items()} for m in SHOWN["models"]}
        small, large = runs["Qwen3.5 4B"], runs["Qwen4 35B A3B"]
        for key, tables in read("orders.json").items():
            paid = [(o, day[:10], total) for o, day, status, total in tables["orders"] if status == "paid"]
            lines = {o: [row for row in tables["items"] if row[0] == o] for o, _, _ in paid}
            pens = {o: sum(row[2] == "PEN" for row in rows) for o, rows in lines.items()}
            bags = {o: any(row[2] == "BAG" for row in rows) for o, rows in lines.items()}
            self.assertEqual(small["01"][key]["rows"], [sum(total * pens[o] for o, _, total in paid)])
            self.assertEqual(small["02"][key]["rows"], [len(paid)])
            self.assertEqual(small["05"][key]["rows"], [sum(n * price for rows in lines.values() for *_, n, price in rows)])
            self.assertEqual(small["06"][key]["rows"], [sum(total * len(lines[o]) for o, day, total in paid if day == "2026-02-28")])
            self.assertEqual(small["10"][key]["rows"], [sum(pens[o] for o, _, _ in paid if not bags[o])])
            self.assertIn("no such column", small["12"][key]["error"])
            self.assertEqual(large["12"][key]["rows"], [total * len(lines[o]) for o, _, total in paid if sum(row[3] for row in lines[o]) >= 3])

    def test_the_browser_accepts_the_inline_style_and_script(self):
        """The security policy names both by hash. A stale hash would leave an empty page."""
        policy = re.search(r'Content-Security-Policy" content="([^"]+)"', HTML)[1]
        rules = dict(part.strip().split(" ", 1) for part in policy.split(";"))
        for tag, rule in (("style", "style-src"), ("script", "script-src")):
            for text in re.findall(rf"<{tag}>(.*?)</{tag}>", HTML, re.S):
                digest = base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()
                self.assertIn(f"'sha256-{digest}'", rules[rule])

    def test_homepage_card_shows_the_amounts_of_the_first_screen(self):
        card = (ROOT / "page" / "homepage-card.html").read_text(encoding="utf-8")
        shown, order = SHOWN["sets"]["C"], SHOWN["sets"]["C"]["piles"][0]
        amounts = re.findall(r"\$\d+\.\d\d", card)
        self.assertEqual(amounts, [dollars(order["cents"])] * order["n"]
                         + [dollars(shown["returned"][0]), dollars(shown["expected"])])
        self.assertEqual(card.count(f"Order {order['id']}"), order["n"])


if __name__ == "__main__":
    unittest.main()
