"""One-shot final evaluation: locked champion vs parent, three splits, $15 review cost.

Reads the holdout exactly once, then deletes it from the disk.
"""
import json
import os

from evaluator import evaluate

CHAMPION = "genomes/gen3/gen2-c-mf75b18-m049b6c-mc86a09.json"
PARENT = "genome.json"
SPLITS = [("selection", "data/selection_eval.csv"),
          ("validation", "data/validation.csv"),
          ("holdout", "data/holdout.csv")]
REVIEW_COST = 15.0


def with_cost(path, cost):
    g = json.load(open(path))
    g["costs"]["escalation"] = cost
    tmp = "/tmp/%s.cost.json" % os.path.basename(path)
    json.dump(g, open(tmp, "w"), sort_keys=True)
    return tmp


def main():
    rows = []
    for label, gpath in (("induk gen0", PARENT), ("juara median", CHAMPION)):
        gp = with_cost(gpath, REVIEW_COST)
        for split, data in SPLITS:
            r = evaluate(data, gp, split, "memory/memory.json", "inherited")
            m, c, d = r["metrics"], r["confusion"], r["decisions"]
            rows.append({
                "genome": label, "split": split, "rows": r["rows"], "frauds": r["frauds"],
                "tp": c["true_positive"], "fp": c["false_positive"], "fn": c["false_negative"],
                "escalate": d["escalate"], "escalation_rate": m["escalation_rate"],
                "precision": m["precision"], "recall": m["recall"], "f1": m["f1"],
                "cost_per_1k": m["cost_per_1k_rows"], "fitness": m["fitness"],
            })
    print("%-13s %-11s %6s %5s %4s %4s %4s %5s %7s %8s %8s %8s %9s" % (
        "genome", "split", "rows", "fraud", "tp", "fp", "fn", "esc", "esc%", "prec", "rec", "f1", "cost/1k"))
    for r in rows:
        print("%-13s %-11s %6d %5d %4d %4d %4d %5d %6.2f%% %8.4f %8.4f %8.4f %9.2f" % (
            r["genome"], r["split"], r["rows"], r["frauds"], r["tp"], r["fp"], r["fn"],
            r["escalate"], 100 * r["escalation_rate"], r["precision"], r["recall"], r["f1"],
            r["cost_per_1k"]))
    json.dump({"review_cost": REVIEW_COST, "rows": rows}, open("out/final-holdout.json", "w"),
              indent=1, sort_keys=True)
    champ = [r for r in rows if r["genome"] == "juara median" and r["split"] == "holdout"][0]
    parent = [r for r in rows if r["genome"] == "induk gen0" and r["split"] == "holdout"][0]
    print("\nHOLDOUT delta (juara vs induk), $15 review: cost/1k %.2f vs %.2f (%.2f lebih murah), "
          "precision %.4f vs %.4f, recall %.4f vs %.4f, eskalasi %.2f%% vs %.2f%%" % (
              champ["cost_per_1k"], parent["cost_per_1k"], parent["cost_per_1k"] - champ["cost_per_1k"],
              champ["precision"], parent["precision"], champ["recall"], parent["recall"],
              100 * champ["escalation_rate"], 100 * parent["escalation_rate"]))
    os.remove("data/holdout.csv")
    print("HOLDOUT_DELETED_FROM_DISK")


if __name__ == "__main__":
    main()
