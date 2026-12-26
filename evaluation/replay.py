"""Replay 36 saved answers with Python and in-memory SQLite. No external services."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(filename):
    return json.loads((ROOT / filename).read_text(encoding="utf-8"))


def check_files():
    manifest = (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    for line in manifest:
        wanted, file = line.split("  ", 1)
        require(Path(file).name == file, "Unexpected file path")
        observed = hashlib.sha256((ROOT / file).read_bytes()).hexdigest()
        require(observed == wanted, f"File changed since the export: {file}")


def signature(runs):
    # SQLite versions may describe an error differently or return unordered groups.
    # Preserve the error class, result shape and value in every scalar comparison.
    output = {}
    for key, score in runs.items():
        result = {k: v for k, v in score.items() if k != "runs"}
        if "runs" in score:
            result["runs"] = {
                letter: {k: v for k, v in run.items() if k not in {"error", "sample"}}
                for letter, run in score["runs"].items()
            }
        output[key] = result
    return output


def main():
    require(sys.version_info >= (3, 11), "Use Python 3.11 or later")
    check_files()
    from cases import DATA, SCHEMA, QUESTIONS, DEFINITIONS, INSTRUCTION
    from reference import labels
    from evaluate import grade, parse, execute
    from counts import summarize

    task = read("task.json")
    require((SCHEMA, DEFINITIONS, INSTRUCTION, QUESTIONS) ==
            (task["schema"], task["fields"], task["instructions"], task["questions"]),
            "The exported task differs from the study")
    data = read("orders.json")
    require(data == json.loads(json.dumps(DATA)), "Order data changed")
    key = labels()
    require(key == read("reference.json"), "Independent reference calculation changed")
    answers, reviews, recorded = read("responses.json"), read("reviews.json"), read("recorded.json")
    require(set(answers) == set(reviews) == set(recorded) and len(answers) == 3, "Coverage mismatch")
    reverse = {name: {table: rows[::-1] for table, rows in tables.items()} for name, tables in data.items()}

    def score(rows, responses):
        return grade(dict(questions=QUESTIONS, schema=SCHEMA, data=rows), key, responses)

    count = 0
    print("Model                     Correct SQL   Justified declines   A alone would miss")
    for model, responses in answers.items():
        result = score(data, responses)
        require(signature(result) == signature(recorded[model]["outcomes"]), f"{model} outcomes differ")
        require(signature(result) == signature(score(reverse, responses)), f"{model} order sensitivity")
        counts = summarize(key, result, reviews[model])
        require(counts == recorded[model]["counts"], f"{model} scoring changed")
        count += sum(len(case.get("runs", {})) for case in result.values())
        correct = counts["full_credit"]["count"]
        declined = counts["justified_abstentions"]["count"]
        missed = ", ".join(counts["first_only"]["ids"]) or "none"
        print(f"{model:26}{correct}/8           {declined}/4                  {missed}")
    require(count == 78, "Unexpected number of recorded SQL outcomes")

    # Recount every group for the question shown in the walkthrough.
    query = parse(answers["Qwen4 35B A3B"]["12"])["sql"].rstrip().removesuffix(";")
    # This fixed response uses COALESCE, so every returned group has a non-null value.
    query_count = f"WITH ans(v) AS ({query}) SELECT COUNT(v) FROM ans"
    print("\nQuestion 12, Qwen4. All amounts below are in cents.")
    for letter, tables in data.items():
        reference = key["12"]["contributions"][letter]
        repeated = []
        for order, amount in reference.items():
            lines = sum(row[0] == int(order) for row in tables["items"])
            repeated.append(amount * lines)
        for source in (tables, reverse[letter]):
            def scalar(sql):
                row = execute(SCHEMA, source, sql)
                require(row.get("shape") == "integer", "Unexpected group result")
                return row["value"]
            require(scalar(query_count) == len(repeated), "Unexpected group count")
            for cents in set(repeated):
                require(scalar(query_count + f" WHERE v = {int(cents)}") == repeated.count(cents),
                        "Unexpected group value")
        print(f"{letter}: one total required, {sum(reference.values())}. Returned {repeated}.")
    print(f"\nMatched {count} SQL outcomes and their reverse-order replays.")
    print("Explanation judgments are recorded AI assessments. No new model was called.")


if __name__ == "__main__":
    main()
