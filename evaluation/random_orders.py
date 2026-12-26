"""Run every saved query on 3,000 random sets of fictional orders. Added after the test. No model is called.

The three sets in the test are small, so a wrong query could pass all of them by luck.
These sets add product codes in lower case, a PENCIL code, other years, repeated lines and empty tables.
"""
import json
import random
from pathlib import Path

from cases import QUESTIONS, SCHEMA
from evaluate import execute, parse
from reference import RULES, contributions

HERE = Path(__file__).resolve().parent
SETS, SEED = 3000, 20261224


def orders(rng):
    heads, lines = [], []
    for order in range(1, rng.randint(0, 8) + 1):
        day = rng.choice(["2026-02-27", "2026-02-28", "2026-03-01", "2025-02-28", "2026-01-28"])
        clock = rng.choice(["00:00:00", "23:59:59", "12:30:00"])
        heads.append((order, f"{day} {clock}", rng.choice(["paid", "paid", "void"]),
                      rng.choice([600, 825, 825, 950, rng.randint(1, 5000)])))
        for line in range(1, rng.randint(0, 4) + 1):
            sku = rng.choice(["PEN", "PEN", "BAG", "PAD", "pen", "PENCIL", "bag"])
            lines.append((order, line, sku, rng.randint(1, 4), rng.randint(50, 900)))
    return {"orders": heads, "items": lines}


def main():
    rng = random.Random(SEED)
    sets = [orders(rng) for _ in range(SETS)]
    keys = [k for k in QUESTIONS if k in RULES]
    wanted = {k: [sum(contributions(k, data).values()) for data in sets] for k in keys}
    recorded = json.loads((HERE / "recorded.json").read_text(encoding="utf-8"))
    replies = json.loads((HERE / "responses.json").read_text(encoding="utf-8"))
    report = {}
    for model, answers in replies.items():
        for k in keys:
            answer = parse(answers[k])
            if not answer or answer["decision"] != "query":
                continue
            runs = (execute(SCHEMA, data, answer["sql"]) for data in sets)
            right = sum(r.get("shape") == "integer" and r["value"] == want for r, want in zip(runs, wanted[k]))
            passed = bool(recorded[model]["outcomes"][k].get("held"))
            report[f"{model} {k}"] = {"passed_the_test": passed, "right": right, "of": SETS}
            print(f"{model:26}{k}  {'passed the test' if passed else 'failed the test':17}{right:>5} of {SETS}")
    credited = [r for r in report.values() if r["passed_the_test"]]
    held = sum(r["right"] == SETS for r in credited)
    print(f"\n{held} of the {len(credited)} queries that passed the test were right on all {SETS} random sets.")
    (HERE / "random_orders.json").write_text(json.dumps({"seed": SEED, "sets": SETS, "queries": report}, indent=1) + "\n")


if __name__ == "__main__":
    main()
