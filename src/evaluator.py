"""Deterministic evaluator: precision, recall, F1, FP cost, escalation rate, fitness."""
import csv
import json

from agent import load_genome, load_memory, parse_row, score_and_decide


def evaluate(csv_path, genome_path, split, memory_path=None, memory_mode="inherited"):
    genome = load_genome(genome_path)
    memory = load_memory(memory_path) if memory_mode == "inherited" else {"patterns": {}}
    costs = genome["costs"]
    n = fraud = 0
    tp = fp = tn = fn = 0
    escalated = escalated_fraud = 0
    approved = approved_fraud = 0
    boosted = boosted_fraud = 0
    rule_hits = {}
    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            feats = parse_row(row)
            decision, _score, fired, boost = score_and_decide(feats, genome, memory)
            label = int(float(row["fraud_bool"]))
            n += 1
            fraud += label
            if boost:
                boosted += 1
                boosted_fraud += label
            for rid in fired:
                rule_hits[rid] = rule_hits.get(rid, 0) + 1
            if decision == "block":
                if label:
                    tp += 1
                else:
                    fp += 1
            elif decision == "escalate":
                escalated += 1
                escalated_fraud += label
            else:
                approved += 1
                if label:
                    approved_fraud += 1
                    fn += 1
                else:
                    tn += 1

    precision = (tp / (tp + fp)) if (tp + fp) else 0.0
    recall = (tp / fraud) if fraud else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    cost = (fn * float(costs["missed_fraud"])
            + fp * float(costs["false_positive"])
            + escalated * float(costs["escalation"]))
    cost_per_1k = (cost / n * 1000.0) if n else 0.0

    return {
        "split": split,
        "genome": genome["name"],
        "memory_mode": memory_mode,
        "rows": n,
        "frauds": fraud,
        "confusion": {
            "true_positive": tp, "false_positive": fp,
            "true_negative": tn, "false_negative": fn,
        },
        "decisions": {
            "block": tp + fp, "escalate": escalated,
            "escalate_fraud": escalated_fraud, "approve": approved,
            "approve_fraud": approved_fraud,
        },
        "memory": {"boosted_cases": boosted, "boosted_frauds": boosted_fraud},
        "metrics": {
            "precision": round(precision, 6),
            "recall": round(recall, 6),
            "f1": round(f1, 6),
            "false_positive_cost": round(fp * float(costs["false_positive"]), 6),
            "escalation_rate": round((escalated / n) if n else 0.0, 6),
            "cost_total": round(cost, 6),
            "cost_per_1k_rows": round(cost_per_1k, 6),
            "fitness": round(-cost_per_1k, 6),
        },
        "rule_hits": {k: rule_hits[k] for k in sorted(rule_hits)},
    }
