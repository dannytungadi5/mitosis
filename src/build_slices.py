"""Split the 60k subset into the stage-2 slices, by month.

  warmup        months 0-3  (28,000)  the agent's past: builds its case memory
  selection_eval months 4-5 (14,000)  evolution sees this
  validation    month 6     (9,000)   final pick only
  holdout       month 7     (9,000)   LOCKED: never uploaded to the disk
"""
import csv

SPLITS = {
    "warmup": {0, 1, 2, 3},
    "selection_eval": {4, 5},
    "validation": {6},
    "holdout": {7},
}


def main():
    rows = list(csv.reader(open("data/selection.csv")))
    header, body = rows[0], rows[1:]
    mi = header.index("month")
    val = list(csv.reader(open("data/validation.csv")))[1:]
    hold = list(csv.reader(open("data/holdout.csv")))[1:]
    for name, months in SPLITS.items():
        if name == "validation":
            out = val
        elif name == "holdout":
            out = hold
        else:
            out = [r for r in body if int(r[mi]) in months]
        with open("data/%s.csv" % name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(out)
        frauds = sum(1 for r in out if r[header.index("fraud_bool")] == "1")
        print(name, len(out), "rows", frauds, "frauds", round(100 * frauds / len(out), 3), "%")


if __name__ == "__main__":
    main()
