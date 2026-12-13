"""Reconcile the stage-1 holdout baseline against the gen0 holdout run.

2x2 on the holdout split: memory on/off x review price $5/$15, all with the
parent genome. Reads the holdout once, prints the table and the decomposition,
then deletes the file from the disk.
"""
import json
import os

from evaluator import evaluate

GENOME = "genome.json"
DATA = "data/holdout.csv"
MEM = "memory/memory.json"


def run(memory_mode, cost):
    g = json.load(open(GENOME))
    g["costs"]["escalation"] = cost
    tmp = "/tmp/gen0-%s-%g.json" % (memory_mode, cost)
    json.dump(g, open(tmp, "w"), sort_keys=True)
    r = evaluate(DATA, tmp, "holdout", MEM, memory_mode)
    c, m, d = r["confusion"], r["metrics"], r["decisions"]
    return {"memory": memory_mode, "cost": cost, "tp": c["true_positive"], "fp": c["false_positive"],
            "fn": c["false_negative"], "esc": d["escalate"], "precision": m["precision"],
            "recall": m["recall"], "f1": m["f1"], "cost_per_1k": m["cost_per_1k_rows"]}


def main():
    cells = {}
    for mode in ("empty", "inherited"):
        for cost in (5.0, 15.0):
            cells[(mode, cost)] = run(mode, cost)
    print("%-10s %6s %4s %4s %4s %5s %9s %9s %9s %10s" % (
        "memori", "harga", "tp", "fp", "fn", "esc", "precision", "recall", "f1", "biaya/1k"))
    for k in (("empty", 5.0), ("empty", 15.0), ("inherited", 5.0), ("inherited", 15.0)):
        r = cells[k]
        print("%-10s %6.0f %4d %4d %4d %5d %9.4f %9.4f %9.4f %10.2f" % (
            "tanpa" if k[0] == "empty" else "warisan", k[1], r["tp"], r["fp"], r["fn"],
            r["esc"], r["precision"], r["recall"], r["f1"], r["cost_per_1k"]))

    base = cells[("empty", 5.0)]["cost_per_1k"]
    no_mem_15 = cells[("empty", 15.0)]["cost_per_1k"]
    mem_5 = cells[("inherited", 5.0)]["cost_per_1k"]
    mem_15 = cells[("inherited", 15.0)]["cost_per_1k"]
    price_effect = no_mem_15 - base
    mem_effect = mem_5 - base
    interaction = mem_15 - (base + price_effect + mem_effect)
    d_esc = cells[("inherited", 15.0)]["esc"] - cells[("empty", 15.0)]["esc"]
    print("\nDekomposisi biaya/1k di holdout")
    print("  dasar (tanpa memori, $5)        %10.2f" % base)
    print("  efek harga review ($5 -> $15)   %+10.2f" % price_effect)
    print("  efek memori (di harga $5)       %+10.2f" % mem_effect)
    print("  interaksi (memori x harga)      %+10.2f" % interaction)
    print("  hasil (memori, $15)             %10.2f" % mem_15)
    print("  cek: %.2f + %.2f + %.2f + %.2f = %.2f (harus sama dengan %.2f)" % (
        base, price_effect, mem_effect, interaction,
        base + price_effect + mem_effect + interaction, mem_15))
    print("  interaksi = selisih eskalasi x selisih harga / baris: %d x %.0f / 9000 x 1000 = %.2f" % (
        d_esc, 10.0, d_esc * 10.0 / 9000 * 1000))
    json.dump({"%s_%g" % k: v for k, v in cells.items()} | {
        "decomposition": {"base": base, "price_effect": price_effect,
                          "memory_effect": mem_effect, "interaction": interaction,
                          "result": mem_15, "escalation_delta": d_esc}},
        open("out/recon-holdout.json", "w"), indent=1, sort_keys=True)
    os.remove(DATA)
    print("HOLDOUT_DELETED_FROM_DISK")


if __name__ == "__main__":
    main()
