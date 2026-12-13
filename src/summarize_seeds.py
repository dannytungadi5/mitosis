"""Summarise the three $15 seeds: per-generation spread and the median champion."""
import glob
import json
import statistics


def main():
    files = sorted(glob.glob("out/gen3-p15-s*.json"))
    runs = {}
    for f in files:
        d = json.load(open(f))
        runs[d["seed"]] = d
    seeds = sorted(runs)
    print("seeds:", seeds)

    print("\nper-generation champion fitness (min / median / max across seeds)")
    for split in ("selection", "validation"):
        print(" %s" % split)
        for i in range(len(runs[seeds[0]]["generations"])):
            vals = [runs[s]["generations"][i]["champion"][split]["fitness"] for s in seeds]
            print("  gen %d  min %9.2f  median %9.2f  max %9.2f   (%s)" % (
                i + 1, min(vals), statistics.median(vals), max(vals),
                ", ".join("%.0f" % v for v in vals)))

    print("\nfinal champion per seed")
    finals = []
    for s in seeds:
        w = runs[s]["winner"]
        finals.append((s, w["genome"], w["selection"]["fitness"], w["validation"]["fitness"],
                       w["selection"]["escalation_rate"], w["validation"]["escalation_rate"]))
        print("  seed %d  %-45s sel %9.2f  val %9.2f  esc %.4f / %.4f" % finals[-1])

    finals.sort(key=lambda t: t[3])
    med = finals[len(finals) // 2]
    print("\nmedian validation fitness %.2f -> seed %d, genome %s" % (med[3], med[0], med[1]))
    print("best  %d %s (%.2f)   worst %d %s (%.2f)" % (
        finals[-1][0], finals[-1][1], finals[-1][3], finals[0][0], finals[0][1], finals[0][3]))

    print("\nimprovement gen1 -> gen6 per seed")
    for s in seeds:
        sel = [g["champion"]["selection"]["fitness"] for g in runs[s]["generations"]]
        val = [g["champion"]["validation"]["fitness"] for g in runs[s]["generations"]]
        print("  seed %d  selection %+8.2f (%9.2f -> %9.2f)   validation %+8.2f (%9.2f -> %9.2f)" % (
            s, sel[-1] - sel[0], sel[0], sel[-1], val[-1] - val[0], val[0], val[-1]))

    print("\nmonotone-ish check (gen6 better than gen1 in both splits, every seed)")
    ok = all(
        runs[s]["generations"][-1]["champion"]["selection"]["fitness"] >
        runs[s]["generations"][0]["champion"]["selection"]["fitness"] and
        runs[s]["generations"][-1]["champion"]["validation"]["fitness"] >
        runs[s]["generations"][0]["champion"]["validation"]["fitness"] for s in seeds)
    print("  all three seeds improve in both splits:", ok)


if __name__ == "__main__":
    main()
