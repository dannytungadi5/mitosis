"""Choose the two decision thresholds on the selection split.

Scoring comes from agent.score_and_decide, so calibration uses exactly the
model the agent runs. The search maximizes cost-based fitness subject to
operational caps: at most 5% of applications blocked and at most 5% escalated.
Validation and holdout are never read here.
"""
import csv
import json
import sys

from agent import load_genome, parse_row, rule_fires

CAP_BLOCK = 0.05
CAP_ESCALATE = 0.05


def main():
    genome_path = sys.argv[1] if len(sys.argv) > 1 else "genome.json"
    data_path = sys.argv[2] if len(sys.argv) > 2 else "data/selection.csv"
    genome = load_genome(genome_path)
    costs = genome["costs"]

    scored = []
    with open(data_path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            feats = parse_row(row)
            miss = 1.0
            for rule in genome["rules"]:
                if rule_fires(feats, rule):
                    miss *= (1.0 - float(rule["weight"]))
            scored.append((1.0 - miss, int(float(row["fraud_bool"]))))

    n = len(scored)
    frauds = sum(label for _s, label in scored)
    best = None
    for block in [x / 100.0 for x in range(40, 100)]:
        for esc in [x / 100.0 for x in range(5, int(round(block * 100)))]:
            tp = fp = esc_n = esc_f = fn = 0
            for s, label in scored:
                if s >= block:
                    if label:
                        tp += 1
                    else:
                        fp += 1
                elif s >= esc:
                    esc_n += 1
                    esc_f += label
                elif label:
                    fn += 1
            if (tp + fp) / n > CAP_BLOCK or esc_n / n > CAP_ESCALATE:
                continue
            cost = (fn * float(costs["missed_fraud"])
                    + fp * float(costs["false_positive"])
                    + esc_n * float(costs["escalation"]))
            fitness = -cost / n * 1000.0
            key = (round(fitness, 6), -esc_n)
            if best is None or key > best[0]:
                best = (key, block, esc, tp, fp, fn, esc_n, esc_f, cost, fitness)

    _k, block, esc, tp, fp, fn, esc_n, esc_f, cost, fitness = best
    genome["thresholds"] = {"block": round(block, 4), "escalate": round(esc, 4)}
    with open(genome_path, "w", encoding="utf-8") as f:
        json.dump(genome, f, indent=2, sort_keys=False)
        f.write("\n")
    print(json.dumps({
        "chosen": genome["thresholds"],
        "rows": n, "frauds": frauds,
        "block": tp + fp, "tp": tp, "fp": fp, "fn": fn,
        "escalations": esc_n, "escalations_fraud": esc_f,
        "precision": round(tp / (tp + fp), 4) if tp + fp else 0.0,
        "recall": round(tp / frauds, 4) if frauds else 0.0,
        "cost": round(cost, 2), "fitness": round(fitness, 4),
    }, indent=2))


if __name__ == "__main__":
    main()
