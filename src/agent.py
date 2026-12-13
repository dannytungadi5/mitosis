"""Mitosis agent.

Decision loop:
  read row -> parse features -> fire genome rules -> score -> memory check -> decision
  -> blocked and escalated cases are written to the agent's memory file.

Score = 1 - prod(1 - weight_i) over the rules that fire.

Memory is a case memory the agent inherits with its disk: patterns of
(categorical) application shape that it has previously seen confirmed as fraud.
A case whose shape is a known fraud pattern gets its score lifted:

    score' = 1 - (1 - score) * (1 - boost)

so memory changes behaviour, not just the log. A descendant that inherits the
memory and one that starts with an empty memory therefore decide differently on
cases that only the parent has seen before.
"""
import csv
import json
import os

DECISIONS = ("approve", "escalate", "block")
CATEGORICAL = {
    "payment_type", "employment_status", "housing_status", "source", "device_os",
}
SIGNATURE_FIELDS = (
    "housing_status", "device_os", "payment_type", "keep_alive_session", "foreign_request",
)
MEMORY_MIN_SEEN = 5
MEMORY_RATE_HIGH = 0.15
MEMORY_RATE_MID = 0.08
MEMORY_RATE_LOW = 0.04
BOOST_HIGH = 0.30
BOOST_MID = 0.18
BOOST_LOW = 0.08


def load_genome(path):
    with open(path, "r", encoding="utf-8") as f:
        g = json.load(f)
    g["rules"] = sorted(g["rules"], key=lambda r: r["id"])
    return g


def load_memory(path):
    if not path or not os.path.exists(path):
        return {"patterns": {}}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _num(v):
    if v is None:
        return None
    v = str(v).strip()
    if v == "":
        return None
    try:
        return float(v)
    except ValueError:
        return None


def parse_row(row):
    feats = {}
    for k, v in row.items():
        if k is None:
            continue
        key = k.strip()
        feats[key] = str(v).strip() if key in CATEGORICAL else _num(v)
    return feats


def signature(feats):
    parts = []
    for f in SIGNATURE_FIELDS:
        v = feats.get(f)
        if v is None:
            parts.append("?")
        elif isinstance(v, float):
            parts.append(str(int(v)) if v == int(v) else str(v))
        else:
            parts.append(str(v))
    return "|".join(parts)


def condition_holds(feats, cond):
    actual = feats.get(cond["feature"])
    if actual is None:
        return False
    op = cond["op"]
    value = cond["value"]
    if isinstance(actual, str):
        if op == "eq":
            return actual == str(value)
        if op == "ne":
            return actual != str(value)
        return False
    value = float(value)
    if op == "gt":
        return actual > value
    if op == "gte":
        return actual >= value
    if op == "lt":
        return actual < value
    if op == "lte":
        return actual <= value
    if op == "eq":
        return actual == value
    if op == "ne":
        return actual != value
    raise ValueError("unknown op: %s" % op)


def rule_fires(feats, rule):
    return all(condition_holds(feats, c) for c in rule["all"])


def memory_boost(sig, memory):
    pat = memory.get("patterns", {}).get(sig)
    if not pat:
        return 0.0
    seen = int(pat.get("seen", 0))
    if seen < MEMORY_MIN_SEEN:
        return 0.0
    rate = int(pat.get("frauds", 0)) / seen
    if rate >= MEMORY_RATE_HIGH:
        return BOOST_HIGH
    if rate >= MEMORY_RATE_MID:
        return BOOST_MID
    if rate >= MEMORY_RATE_LOW:
        return BOOST_LOW
    return 0.0


def score_and_decide(feats, genome, memory=None):
    miss = 1.0
    fired = []
    for rule in genome["rules"]:
        if rule_fires(feats, rule):
            fired.append(rule["id"])
            miss *= (1.0 - float(rule["weight"]))
    score = 1.0 - miss
    boost = memory_boost(signature(feats), memory) if memory else 0.0
    if boost:
        score = 1.0 - (1.0 - score) * (1.0 - boost)
    if score >= float(genome["thresholds"]["block"]):
        decision = "block"
    elif score >= float(genome["thresholds"]["escalate"]):
        decision = "escalate"
    else:
        decision = "approve"
    return decision, round(score, 6), fired, boost


def run(csv_path, genome_path, memory_path, memory_mode, memory_out, split):
    genome = load_genome(genome_path)
    memory = load_memory(memory_path) if memory_mode == "inherited" else {"patterns": {}}
    out_dir = os.path.dirname(memory_out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    n = 0
    with open(csv_path, "r", encoding="utf-8", newline="") as f_in, \
            open(memory_out, "w", encoding="utf-8") as mem:
        for row in csv.DictReader(f_in):
            feats = parse_row(row)
            decision, score, fired, boost = score_and_decide(feats, genome, memory)
            label = int(float(row["fraud_bool"]))
            n += 1
            if decision != "approve":
                mem.write(json.dumps({
                    "i": n,
                    "split": split,
                    "decision": decision,
                    "score": score,
                    "rules": fired,
                    "memory_boost": boost,
                    "sig": signature(feats),
                    "label": label,
                }, sort_keys=True, separators=(",", ":")) + "\n")
    return n
