"""Build the deterministic BAF subset used by Mitosis.

Source: BAF "Base" variant (Bank Account Fraud Dataset Suite, NeurIPS 2022),
1,000,000 rows, 32 columns, 8 month buckets.

Split is temporal, by the `month` column:
  selection  = months 0-5, 7,000 rows per month  (42,000)
  validation = month 6,   9,000 rows              (9,000)
  holdout    = month 7,   9,000 rows              (9,000)

Rows are sampled with a fixed seed, then written back in original file order so
the subset is reproducible byte for byte.
"""
import csv
import json
import random

SEED = 20261213
PLAN = {
    "selection": [0, 1, 2, 3, 4, 5],
    "validation": [6],
    "holdout": [7],
}
PER_MONTH = {"selection": 7000, "validation": 9000, "holdout": 9000}


def main():
    by_month = {}
    header = None
    with open("Base.csv", "r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        mi = header.index("month")
        fi = header.index("fraud_bool")
        for row in reader:
            by_month.setdefault(int(row[mi]), []).append(row)

    manifest = {"seed": SEED, "source_rows": sum(len(v) for v in by_month.values()),
                "source_columns": header, "splits": {}}

    for split, months in PLAN.items():
        chosen = []
        per_month = {}
        for m in months:
            rows = by_month[m]
            take = min(PER_MONTH[split], len(rows))
            idx = sorted(random.Random(SEED + m).sample(range(len(rows)), take))
            sel = [rows[i] for i in idx]
            frauds = sum(1 for r in sel if r[fi] == "1")
            per_month[str(m)] = {
                "source_rows": len(rows),
                "source_frauds": sum(1 for r in rows if r[fi] == "1"),
                "sampled_rows": take,
                "sampled_frauds": frauds,
                "sampled_rate": round(frauds / take, 6) if take else 0.0,
            }
            chosen.extend(sel)
        path = "data/%s.csv" % split
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(chosen)
        frauds = sum(1 for r in chosen if r[fi] == "1")
        manifest["splits"][split] = {
            "months": months,
            "rows": len(chosen),
            "frauds": frauds,
            "rate": round(frauds / len(chosen), 6),
            "per_month": per_month,
            "file": path,
        }
        print(split, len(chosen), "rows", frauds, "frauds")

    with open("data/manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, sort_keys=True, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
