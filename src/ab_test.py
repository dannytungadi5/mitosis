"""A/B: same genome, same cases, memory inherited vs empty."""
import csv
import json
from collections import Counter

from agent import load_genome, load_memory, parse_row, score_and_decide


def main():
    genome = load_genome("genome.json")
    mem = load_memory("memory/memory.json")
    empty = {"patterns": {}}
    n = 0
    transitions = Counter()
    changed_fraud = changed_legit = 0
    examples_fraud = []
    examples_legit = []
    with open("data/selection_eval.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            feats = parse_row(row)
            d_a, s_a, _r, b_a = score_and_decide(feats, genome, mem)
            d_b, s_b, _r2, b_b = score_and_decide(feats, genome, empty)
            n += 1
            if d_a == d_b:
                continue
            label = int(float(row["fraud_bool"]))
            transitions["%s->%s" % (d_b, d_a)] += 1
            if label:
                changed_fraud += 1
            else:
                changed_legit += 1
            ex = {
                "row": n,
                "label": label,
                "decision_without_memory": d_b,
                "decision_with_memory": d_a,
                "score_without_memory": s_b,
                "score_with_memory": s_a,
                "memory_boost": b_a,
                "shape": {
                    "housing_status": row["housing_status"],
                    "device_os": row["device_os"],
                    "payment_type": row["payment_type"],
                    "keep_alive_session": row["keep_alive_session"],
                    "foreign_request": row["foreign_request"],
                },
            }
            bucket = examples_fraud if label else examples_legit
            if len(bucket) < 3:
                bucket.append(ex)
    print(json.dumps({
        "rows": n,
        "decision_changed": changed_fraud + changed_legit,
        "changed_fraud_cases": changed_fraud,
        "changed_legit_cases": changed_legit,
        "transitions": dict(sorted(transitions.items())),
        "examples_fraud": examples_fraud,
        "examples_legit": examples_legit,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
