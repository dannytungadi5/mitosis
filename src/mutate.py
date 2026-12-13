"""Produce the four generation-2 descendants, one readable mutation each."""
import copy
import json
import os

MUTATIONS = [
    ("gen2-a", "threshold",
     "Ambang blokir diturunkan 0,89 -> 0,85: agent lebih cepat memblokir."),
    ("gen2-b", "rule_weight",
     "Bobot r03_windows_high_risk 0,546 -> 0,70: kombinasi Windows + risiko kredit tinggi lebih dipercaya."),
    ("gen2-c", "condition_value",
     "r05_housing_ba_high_risk: credit_risk_score > 250 -> > 220: ambang risiko kredit dilonggarkan."),
    ("gen2-d", "new_rule",
     "Rule baru r13_housing_ba_no_bank: housing_status=BA DAN bank_months_count<0, bobot 0,45."),
]


def main():
    base = json.load(open("genome.json"))
    os.makedirs("genomes", exist_ok=True)
    for name, kind, desc in MUTATIONS:
        g = copy.deepcopy(base)
        g["name"] = name
        g["parent"] = base["name"]
        if kind == "threshold":
            g["thresholds"]["block"] = 0.85
        elif kind == "rule_weight":
            for r in g["rules"]:
                if r["id"] == "r03_windows_high_risk":
                    r["weight"] = 0.70
        elif kind == "condition_value":
            for r in g["rules"]:
                if r["id"] == "r05_housing_ba_high_risk":
                    for c in r["all"]:
                        if c["feature"] == "credit_risk_score":
                            c["value"] = 220
        elif kind == "new_rule":
            g["rules"].append({
                "id": "r13_housing_ba_no_bank",
                "all": [
                    {"feature": "housing_status", "op": "eq", "value": "BA"},
                    {"feature": "bank_months_count", "op": "lt", "value": 0},
                ],
                "weight": 0.45,
            })
        g["mutation"] = {"kind": kind, "description": desc}
        path = "genomes/%s.json" % name
        json.dump(g, open(path, "w"), indent=2, sort_keys=True)
        open(path, "a").write("\n")
        print(path, kind, desc)


if __name__ == "__main__":
    main()
