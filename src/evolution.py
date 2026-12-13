"""Mitosis stage 3: multi-generation evolution with crossover and diversity.

Population of 6 genomes per generation. Every individual is scored on the
selection slice (months 4-5). The next generation keeps the champion (elitism),
the individual most different from the champion (diversity), and fills the rest
with the best of the children and survivors. Children come from the two
strongest individuals: two mutations and two crossovers. Every drop records a
human-readable extinction reason.

Validation (month 6) is only read to report the curve, never to choose parents.
Holdout (month 7) is not on this disk at all.
"""
import argparse
import copy
import hashlib
import json
import os
import random
import subprocess

from evaluator import evaluate

POP = 6
GENERATIONS = 6
CANDIDATE_RULES = [
    {"id": "c1_employment_cc_high_risk",
     "all": [{"feature": "employment_status", "op": "eq", "value": "CC"},
             {"feature": "credit_risk_score", "op": "gt", "value": 250}], "weight": 0.45},
    {"id": "c2_windows_foreign",
     "all": [{"feature": "device_os", "op": "eq", "value": "windows"},
             {"feature": "foreign_request", "op": "eq", "value": 1}], "weight": 0.50},
    {"id": "c3_zip_high_risk",
     "all": [{"feature": "zip_count_4w", "op": "gt", "value": 4500},
             {"feature": "credit_risk_score", "op": "gt", "value": 250}], "weight": 0.45},
    {"id": "c4_old_home_invalid",
     "all": [{"feature": "customer_age", "op": "gt", "value": 60},
             {"feature": "phone_home_valid", "op": "eq", "value": 0}], "weight": 0.40},
    {"id": "c5_low_similarity_no_cards",
     "all": [{"feature": "name_email_similarity", "op": "lt", "value": 0.1},
             {"feature": "has_other_cards", "op": "eq", "value": 0}], "weight": 0.42},
]
NUMERIC_FEATURES = {
    "credit_risk_score", "zip_count_4w", "velocity_6h", "velocity_24h",
    "session_length_in_minutes", "name_email_similarity", "customer_age",
    "date_of_birth_distinct_emails_4w", "device_distinct_emails_8w",
    "bank_months_count", "intended_balcon_amount",
}


def genome_hash(g):
    core = {"rules": sorted(g["rules"], key=lambda r: r["id"]), "thresholds": g["thresholds"]}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]


def distance(a, b):
    ra = {r["id"]: json.dumps(r, sort_keys=True) for r in a["rules"]}
    rb = {r["id"]: json.dumps(r, sort_keys=True) for r in b["rules"]}
    ids = set(ra) | set(rb)
    return sum(1 for i in ids if ra.get(i) != rb.get(i))


def mutate(g, rng, parent_name):
    child = copy.deepcopy(g)
    ops = ["threshold", "weight", "condition", "add_rule", "remove_rule"]
    op = rng.choice(ops)
    desc = ""
    if op == "threshold":
        cur = float(child["thresholds"]["block"])
        new = max(0.50, min(0.95, round(cur + rng.choice([-0.05, -0.03, 0.03, 0.05]), 2)))
        child["thresholds"]["block"] = new
        desc = "ambang blokir %.2f -> %.2f" % (cur, new)
    elif op == "weight":
        rule = rng.choice(child["rules"])
        cur = float(rule["weight"])
        new = round(max(0.05, min(0.90, cur * rng.choice([0.8, 1.2, 1.3]))), 3)
        rule["weight"] = new
        desc = "bobot %s %.3f -> %.3f" % (rule["id"], cur, new)
    elif op == "condition":
        cands = [r for r in child["rules"] for c in r["all"] if c["feature"] in NUMERIC_FEATURES]
        if not cands:
            op = "weight"
            rule = rng.choice(child["rules"])
            cur = float(rule["weight"])
            rule["weight"] = round(cur * 1.2, 3)
            desc = "bobot %s %.3f -> %.3f" % (rule["id"], cur, rule["weight"])
        else:
            rule = rng.choice(cands)
            cond = rng.choice([c for c in rule["all"] if c["feature"] in NUMERIC_FEATURES])
            cur = float(cond["value"])
            new = round(cur * rng.choice([0.85, 1.15]), 3)
            cond["value"] = new
            desc = "%s: %s %s -> %s" % (rule["id"], cond["feature"], cur, new)
    elif op == "add_rule":
        present = {r["id"] for r in child["rules"]}
        pool = [r for r in CANDIDATE_RULES if r["id"] not in present]
        if not pool:
            op = "threshold"
            cur = float(child["thresholds"]["block"])
            child["thresholds"]["block"] = round(max(0.50, cur - 0.03), 2)
            desc = "ambang blokir %.2f -> %.2f" % (cur, child["thresholds"]["block"])
        else:
            rule = copy.deepcopy(rng.choice(pool))
            child["rules"].append(rule)
            desc = "tambah rule %s" % rule["id"]
    else:
        if len(child["rules"]) > 8:
            rule = child["rules"].pop(rng.randrange(len(child["rules"])))
            desc = "hapus rule %s" % rule["id"]
        else:
            op = "weight"
            rule = rng.choice(child["rules"])
            cur = float(rule["weight"])
            rule["weight"] = round(max(0.05, cur * 0.8), 3)
            desc = "bobot %s %.3f -> %.3f" % (rule["id"], cur, rule["weight"])
    child["rules"].sort(key=lambda r: r["id"])
    child["name"] = "%s-m%s" % (parent_name, genome_hash(child)[:6])
    child["origin"] = {"kind": "mutation", "parent": parent_name, "operation": op,
                       "description": desc}
    return child


def crossover(a, b, rng):
    child = copy.deepcopy(a)
    ra = {r["id"]: r for r in a["rules"]}
    rb = {r["id"]: r for r in b["rules"]}
    origin = {}
    rules = []
    for rid in sorted(set(ra) | set(rb)):
        src = a if (rid in ra and (rid not in rb or rng.random() < 0.5)) else b
        rules.append(copy.deepcopy(ra[rid] if src is a else rb[rid]))
        origin[rid] = src["name"]
    child["rules"] = rules
    child["thresholds"] = dict(a["thresholds"])
    child["name"] = "x-%s" % genome_hash(child)[:8]
    child["origin"] = {"kind": "crossover", "parents": [a["name"], b["name"]],
                       "rule_origin": origin,
                       "thresholds_from": a["name"]}
    return child


def extinction_reason(child_metrics, champion_metrics):
    d_fp = child_metrics["fp"] - champion_metrics["fp"]
    d_fn = child_metrics["fn"] - champion_metrics["fn"]
    d_esc = child_metrics["escalate"] - champion_metrics["escalate"]
    d_fit = champion_metrics["fitness"] - child_metrics["fitness"]
    if d_fp > 0 and d_fp >= abs(d_fn):
        return ("Kalah karena false positive: %+d transaksi sah diblokir, sementara fraud "
                "yang tertangkap %+d. Biaya lebih mahal $%.2f/1k." % (d_fp, -d_fn, d_fit))
    if d_fn > 0:
        return ("Kalah karena melewatkan fraud: %+d fraud lolos tanpa blokir, "
                "biaya lebih mahal $%.2f/1k." % (d_fn, d_fit))
    if d_esc > 0:
        return ("Kalah karena antrean eskalasi membengkak: %+d kasus tambahan dikirim ke "
                "review manusia, biaya lebih mahal $%.2f/1k." % (d_esc, d_fit))
    if d_fit <= 0:
        return "Tidak ada perbaikan yang terukur; kalah karena biayanya sama atau lebih buruk."
    return "Kalah karena biaya lebih mahal $%.2f/1k tanpa keunggulan yang jelas." % d_fit


def metrics_of(result):
    return {
        "fitness": result["metrics"]["fitness"],
        "fp": result["confusion"]["false_positive"],
        "fn": result["confusion"]["false_negative"],
        "tp": result["confusion"]["true_positive"],
        "escalate": result["decisions"]["escalate"],
        "escalation_rate": result["metrics"]["escalation_rate"],
        "precision": result["metrics"]["precision"],
        "recall": result["metrics"]["recall"],
        "f1": result["metrics"]["f1"],
        "cost_per_1k": result["metrics"]["cost_per_1k_rows"],
    }


def score(genome_path, split, data, escalation_cost):
    g = json.load(open(genome_path))
    g["costs"]["escalation"] = escalation_cost
    tmp = genome_path + ".tmp.json"
    json.dump(g, open(tmp, "w"), sort_keys=True)
    return evaluate(data, tmp, split, "memory/memory.json", "inherited")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--escalation-cost", type=float, required=True)
    ap.add_argument("--seed", type=int, default=20261213)
    ap.add_argument("--generations", type=int, default=GENERATIONS)
    ap.add_argument("--out", required=True)
    ap.add_argument("--checkpoint-prefix", default="")
    ap.add_argument("--state-dir", default="out")
    args = ap.parse_args()

    rng = random.Random(args.seed + int(args.escalation_cost * 100))
    cost = args.escalation_cost
    os.makedirs("genomes/gen3", exist_ok=True)

    founders = []
    for name in ["gen2-a", "gen2-b", "gen2-c", "gen2-d"]:
        g = json.load(open("genomes/%s.json" % name))
        g["costs"]["escalation"] = cost
        g["origin"] = {"kind": "founder", "from": name}
        founders.append(g)

    pop = founders
    for g in pop:
        g["name"] = g["origin"]["from"]
    record = {"escalation_cost": cost, "seed": args.seed, "generations": []}
    all_dead = []

    def write_genome(g):
        path = "genomes/gen3/%s.json" % g["name"].replace("/", "_")
        json.dump(g, open(path, "w"), indent=2, sort_keys=True)
        return path

    for gen in range(1, args.generations + 1):
        scored = []
        for g in pop:
            path = write_genome(g)
            res = score(path, "selection_eval", "data/selection_eval.csv", cost)
            scored.append((g, metrics_of(res)))
        scored.sort(key=lambda t: -t[1]["fitness"])
        champion, champ_m = scored[0]
        val = score(write_genome(champion), "validation", "data/validation.csv", cost)

        ranked = scored[1:]
        diverse = max(ranked, key=lambda t: (distance(champion, t[0]), t[1]["fitness"])) if ranked else scored[0]
        p0, p1 = scored[0][0], (scored[1][0] if len(scored) > 1 else scored[0][0])

        children = [
            mutate(p0, rng, p0["name"]),
            mutate(p1, rng, p1["name"]),
            crossover(p0, p1, rng),
        ]
        x = crossover(p0, p1, rng)
        children.append(mutate(x, rng, x["name"]))

        scored_children = []
        for g in children:
            path = write_genome(g)
            res = score(path, "selection_eval", "data/selection_eval.csv", cost)
            scored_children.append((g, metrics_of(res)))

        pool = scored + scored_children
        seen = {}
        for g, m in pool:
            seen.setdefault(genome_hash(g), (g, m))
        pool = list(seen.values())
        pool.sort(key=lambda t: -t[1]["fitness"])

        keep = [champion, diverse[0]]
        keep_hashes = {genome_hash(champion), genome_hash(diverse[0])}
        for g, m in pool:
            if len(keep) >= POP:
                break
            h = genome_hash(g)
            if h in keep_hashes:
                continue
            keep.append(g)
            keep_hashes.add(h)

        dead = [(g, m) for g, m in pool if genome_hash(g) not in keep_hashes]
        for g, m in dead:
            reason = extinction_reason(m, champ_m)
            all_dead.append({"generation": gen, "genome": g["name"],
                             "origin": g.get("origin", {}), "metrics": m, "reason": reason})

        record["generations"].append({
            "generation": gen,
            "champion": {"genome": champion["name"], "selection": champ_m,
                         "validation": metrics_of(val)},
            "population": [{"genome": g["name"], "selection": m,
                            "origin": g.get("origin", {})} for g, m in scored],
            "children": [{"genome": g["name"], "selection": m,
                          "origin": g.get("origin", {})} for g, m in scored_children],
            "diversity_kept": diverse[0]["name"],
            "distance_champion_vs_diverse": distance(champion, diverse[0]),
            "dead": [{"genome": g["name"], "reason": extinction_reason(m, champ_m)}
                     for g, m in dead],
            "crossover_example": next(
                ({"genome": g["name"], "parents": g["origin"].get("parents"),
                  "rule_origin": g["origin"].get("rule_origin"),
                  "thresholds_from": g["origin"].get("thresholds_from")}
                 for g, _m in scored_children if g["origin"].get("kind") == "crossover"), None),
        })

        pop = keep
        json.dump(record, open(args.out, "w"), indent=1, sort_keys=True)
        json.dump({"generation": gen, "population": [g["name"] for g in pop],
                   "champion": champion["name"],
                   "champion_selection_fitness": champ_m["fitness"],
                   "champion_validation_fitness": metrics_of(val)["fitness"]},
                  open(os.path.join(args.state_dir, "gen3-p%g-g%d.json" % (cost, gen)), "w"), indent=1)
        if args.checkpoint_prefix:
            subprocess.run(["archil", "checkpoints", "create", "/mnt/archil",
                            "%s-g%d" % (args.checkpoint_prefix, gen)], check=True,
                           stdout=subprocess.DEVNULL)

    record["dead_total"] = all_dead
    final = pop[0]
    record["winner"] = {
        "genome": final["name"],
        "selection": metrics_of(score(write_genome(final), "selection_eval", "data/selection_eval.csv", cost)),
        "validation": metrics_of(score(write_genome(final), "validation", "data/validation.csv", cost)),
    }
    json.dump(record, open(args.out, "w"), indent=1, sort_keys=True)
    print(json.dumps({"cost": cost, "winner": record["winner"],
                      "curve_sel": [g["champion"]["selection"]["fitness"] for g in record["generations"]],
                      "curve_val": [g["champion"]["validation"]["fitness"] for g in record["generations"]]},
                     sort_keys=True))


if __name__ == "__main__":
    main()
