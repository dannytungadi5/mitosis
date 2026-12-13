"""Build the agent's case memory from its past (warmup months 0-3).

The agent flags a case; later the outcome is known. Memory keeps, per
application shape (signature), how many flagged cases it saw and how many of
them turned out to be fraud. Patterns that keep coming back as fraud are what
the agent carries forward into its descendants.
"""
import csv
import json

from agent import load_genome, parse_row, score_and_decide, signature


def main():
    genome = load_genome("genome.json")
    patterns = {}
    cases = 0
    flagged = 0
    with open("data/warmup.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            feats = parse_row(row)
            decision, _score, _fired, _boost = score_and_decide(feats, genome, None)
            label = int(float(row["fraud_bool"]))
            cases += 1
            if decision == "approve":
                continue
            flagged += 1
            sig = signature(feats)
            p = patterns.setdefault(sig, {"seen": 0, "frauds": 0})
            p["seen"] += 1
            p["frauds"] += label
    memory = {
        "built_from": "warmup months 0-3",
        "cases_seen": cases,
        "cases_flagged": flagged,
        "patterns": {k: patterns[k] for k in sorted(patterns)},
    }
    with open("memory/memory.json", "w", encoding="utf-8") as f:
        json.dump(memory, f, sort_keys=True, indent=1)
        f.write("\n")
    strong = sum(1 for p in memory["patterns"].values()
                 if p["frauds"] >= 8 and p["seen"] and p["frauds"] / p["seen"] >= 0.6)
    medium = sum(1 for p in memory["patterns"].values()
                 if 3 <= p["frauds"] < 8 or (p["frauds"] >= 3 and p["seen"] and p["frauds"] / p["seen"] >= 0.4))
    print("patterns", len(memory["patterns"]), "flagged cases", flagged, "strong", strong, "medium-ish", medium)


if __name__ == "__main__":
    main()
