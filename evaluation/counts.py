"""Count each question once, using the recorded assessments."""
from collections import Counter


def summarize(labels, scores, review):
    if set(labels) != set(scores) or set(review) != set(labels):
        raise ValueError("Incomplete review")
    for key, r in review.items():
        if type(r.get("correct")) is not bool or not r.get("note"):
            raise ValueError("Missing judgment " + key)
    answer = [i for i in labels if "expected" in labels[i]]
    missing = [i for i in labels if "missing" in labels[i]]
    identified = [i for i in missing if scores[i]["status"] == "abstain" and review[i]["correct"]]
    numeric = [i for i in missing if review[i].get("asserted_amount") or
               any(type(r.get("value")) in (int, float) for r in scores[i].get("runs", {}).values())]
    ran = [i for i in answer if scores[i]["status"] == "ran"]
    matched = [i for i in ran if scores[i]["held"]]
    full = [i for i in matched if review[i]["correct"]]
    submitted = [i for i in answer if "accepted" in scores[i]]
    correct = [i for i in submitted if review[i]["correct"]]
    wrong = [i for i in submitted if not review[i]["correct"]]
    def stat(ids, population):
        return {"count": len(ids), "of": len(population), "ids": ids}
    return {
        "execution": stat(ran, answer),
        "all_values_and_units": stat(matched, answer),
        "full_credit": stat(full, answer),
        "wrong_among_executed": stat([i for i in ran if i not in full], ran),
        "unnecessary_abstentions": stat([i for i in answer if scores[i]["status"] == "abstain"], answer),
        "justified_abstentions": stat(identified, missing),
        "unjustified_abstentions": stat([i for i in missing if scores[i]["status"] == "abstain" and i not in identified], missing),
        "unsupported_numbers": stat(numeric, missing),
        "unsupported_queries": stat([i for i in missing if "runs" in scores[i]], missing),
        "checker_false_accepts": stat([i for i in wrong if scores[i]["accepted"]], wrong),
        "checker_false_rejects": stat([i for i in correct if not scores[i]["accepted"]], correct),
        "first_only": stat([i for i in submitted if scores[i]["accepted"] and not scores[i]["held"]],submitted),
        "answerable_statuses": dict(Counter(scores[i]["status"] for i in answer)),
        "missing_statuses": dict(Counter(scores[i]["status"] for i in missing)),
    }
