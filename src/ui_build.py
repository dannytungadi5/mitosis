"""Build the four-element Mitosis UI as static pages with embedded real data."""
import csv
import json
import os

from agent import load_genome, load_memory, parse_row, score_and_decide

OUT = "ui"
os.makedirs(OUT, exist_ok=True)

CSS = """
:root { --ink:#111827; --muted:#6b7280; --line:#e5e7eb; --bg:#ffffff;
        --accent:#b45309; --ok:#047857; --bad:#b91c1c; --warn:#a16207; }
* { box-sizing:border-box; }
body { margin:0; padding:32px 40px 40px; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
       color:var(--ink); background:var(--bg); font-size:15px; line-height:1.45; }
h1 { font-size:26px; margin:0 0 4px; letter-spacing:-0.01em; }
h2 { font-size:19px; margin:26px 0 8px; }
.sub { color:var(--muted); font-size:13.5px; margin:0 0 20px; }
table { border-collapse:collapse; width:100%; font-variant-numeric:tabular-nums; }
th, td { text-align:left; padding:7px 10px; border-bottom:1px solid var(--line); }
th { font-size:12px; text-transform:uppercase; letter-spacing:0.04em; color:var(--muted); font-weight:600; }
td.num, th.num { text-align:right; }
.chip { display:inline-block; padding:2px 9px; border-radius:999px; font-size:12px; font-weight:600; }
.block { background:#fee2e2; color:var(--bad); }
.escalate { background:#fef3c7; color:var(--warn); }
.approve { background:#d1fae5; color:var(--ok); }
.fraud { color:var(--bad); font-weight:600; }
.legit { color:var(--muted); }
.mono { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12.5px; }
.card { border:1px solid var(--line); border-radius:12px; padding:18px 20px; margin-bottom:18px; }
.grid2 { display:grid; grid-template-columns:1fr 1fr; gap:22px; }
.grid3 { display:grid; grid-template-columns:repeat(3,1fr); gap:18px; }
.kpi { font-size:28px; font-weight:650; letter-spacing:-0.02em; }
.kpi small { display:block; font-size:12px; font-weight:500; color:var(--muted); letter-spacing:0; margin-top:2px; }
.tag { font-size:11.5px; color:var(--muted); text-transform:uppercase; letter-spacing:0.05em; }
.note { font-size:12.5px; color:var(--muted); }
.warnbox { border-left:3px solid var(--accent); padding:10px 14px; background:#fffbeb; font-size:13.5px; }
.tree { display:flex; flex-direction:column; gap:10px; }
.row { display:flex; gap:10px; align-items:center; flex-wrap:wrap; }
.node { border:1px solid var(--line); border-radius:10px; padding:8px 12px; font-size:13px; background:#fff; }
.node.gen0 { border-color:#94a3b8; background:#f8fafc; }
.node.win { border-color:var(--ok); background:#ecfdf5; }
.node.dead { border-style:dashed; color:var(--muted); }
.node.fossil { border-style:dotted; border-color:var(--accent); color:var(--accent); cursor:pointer; }
.arrow { color:var(--muted); }
.panel { border:1px solid var(--accent); border-radius:10px; padding:14px 16px; background:#fffbeb; margin-top:14px; }
button { font:inherit; padding:7px 14px; border-radius:8px; border:1px solid var(--accent); background:var(--accent); color:#fff; cursor:pointer; }
.footer { margin-top:26px; font-size:12px; color:var(--muted); }
"""


def page(title, subtitle, body, extra_js=""):
    return """<!doctype html><html lang="id"><head><meta charset="utf-8">
<title>%s</title><style>%s</style></head><body>
<h1>%s</h1><p class="sub">%s</p>
%s
<div class="footer">Mitosis · Archil Holiday Hackathon · data from the Archil run (see results/)</div>
<script>%s</script></body></html>""" % (title, CSS, title, subtitle, body, extra_js)


def load_ui_data():
    d = {}
    for f in os.listdir("ui-data"):
        d[f] = json.load(open("ui-data/" + f))
    return d


def chips(decision):
    return '<span class="chip %s">%s</span>' % (decision, decision.upper())


def build_stream(genome_path, other_path, page_title, subtitle, heading):
    """Render the month-6 stream for one genome, next to a second genome.

    Both stream pages show the same rows, chosen deterministically: the cases where the two
    genomes disagree (first in file order, frauds and legitimate cases separately) plus a few
    where they agree, so the two pages can be compared row by row without hand-picking.
    """
    from collections import Counter

    genome = load_genome(genome_path)
    other = load_genome(other_path)
    mem = load_memory("memory/memory.json")
    rows = []
    with open("data/validation.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            feats = parse_row(row)
            decision, score, fired, boost = score_and_decide(feats, genome, mem)
            other_decision = score_and_decide(feats, other, mem)[0]
            rows.append((row, decision, score, fired, boost, other_decision))

    diff = [r for r in rows if r[1] != r[5]]
    fraud_diff = [r for r in diff if r[0]["fraud_bool"] == "1"]
    legit_diff = [r for r in diff if r[0]["fraud_bool"] == "0"]
    fraud_same = [r for r in rows if r[0]["fraud_bool"] == "1" and r[1] == r[5]]
    legit_same = [r for r in rows if r[0]["fraud_bool"] == "0" and r[1] == r[5]]
    sample = fraud_diff[:6] + legit_diff[:6] + fraud_same[:4] + legit_same[:4]

    moves = Counter((r[0]["fraud_bool"], r[5], r[1]) for r in diff)
    legit_moves = sum(v for (f, _o, _d), v in moves.items() if f == "0")
    fraud_moves = sum(v for (f, _o, _d), v in moves.items() if f == "1")
    note = ("Each row is one application; the last column is what actually happened, known only "
            "afterwards. Rows shown: the first cases in file order where this genome and the other "
            "one disagree (%d fraud, %d legitimate shown) plus %d fraud and %d legitimate cases where "
            "they agree. On month 6 they disagree on %d of %d rows: %d legitimate and %d fraud. "
            "Highlighted rows are the ones that differ." % (
                min(6, len(fraud_diff)), min(6, len(legit_diff)), min(4, len(fraud_same)),
                min(4, len(legit_same)), len(diff), len(rows), legit_moves, fraud_moves))

    body = ['<div class="card"><h2 style="margin-top:0">%s</h2>' % heading,
            '<p class="note">%s</p>' % note,
            '<table><tr><th>#</th><th>housing</th><th>device</th><th>payment</th><th class="num">credit risk</th>'
            '<th class="num">score</th><th class="num">memory boost</th><th>fired rules</th><th>decision</th>'
            '<th>outcome</th><th>other genome</th></tr>']
    for i, (row, decision, score, fired, boost, other_decision) in enumerate(sample, 1):
        label = '<span class="fraud">fraud</span>' if row["fraud_bool"] == "1" else '<span class="legit">legit</span>'
        style = ' style="background:#fffbeb"' if decision != other_decision else ""
        body.append('<tr%s><td class="num">%d</td><td class="mono">%s</td><td class="mono">%s</td><td class="mono">%s</td>'
                    '<td class="num">%s</td><td class="num">%.3f</td><td class="num">%s</td><td class="mono">%s</td>'
                    '<td>%s</td><td>%s</td><td>%s</td></tr>' % (
                        style, i, row["housing_status"], row["device_os"], row["payment_type"],
                        row["credit_risk_score"], score,
                        ("+%.2f" % boost) if boost else "-", ", ".join(fired) or "-", chips(decision), label,
                        chips(other_decision)))
    body.append('</table></div>')
    return page(page_title, subtitle, "\n".join(body))


def build_tree(data):
    lin2 = data["lineage.json"]
    lin3 = data["lineage-gen3.json"]
    finals = {f["seed"]: f for f in data["lineage-gen3-seeds.json"]["finals"]}
    nodes = []
    nodes.append('<div class="row"><div class="node gen0">gen0<br><span class="tag">12 rules · block 0.89</span></div>'
                 '<span class="arrow">→</span><span class="tag">checkpoint gen2-parent</span></div>')
    row = ['<div class="row" style="margin-left:28px">']
    for d in lin2["descendants"]:
        cls = "win" if d["status"] == "alive" else "dead"
        row.append('<div class="node %s">%s<br><span class="tag">%s</span><br><span class="tag">%s</span></div>' % (
            cls, d["branch"], "winner" if d["status"] == "alive" else "extinct",
            d["mutation"]["kind"]))
        if d["status"] != "alive":
            row.append('<div class="node fossil" onclick="showFossil(\'%s\')">fossil<br><span class="tag">%s</span></div>' % (
                d["branch"], d["fossil_checkpoint"]))
    row.append('</div>')
    nodes.append("".join(row))
    nodes.append('<div class="row" style="margin-left:56px"><span class="arrow">↓</span><span class="tag">six generations, population 6, seeds 20261213/14/15</span></div>')
    gens = ['<div class="row" style="margin-left:56px">']
    med = data["out__gen3-p15-s20261215.json"]["generations"]
    for g in [{"gen": x["generation"], "genome": x["champion"]["genome"],
               "validation": x["champion"]["validation"]["fitness"]} for x in med]:
        cls = "win" if g["gen"] == 6 else ""
        gens.append('<div class="node %s">gen %d<br><span class="tag mono">%s</span><br><span class="tag">val %.0f</span></div>' % (
            cls, g["gen"], g["genome"][:18], g["validation"]))
    gens.append('</div>')
    nodes.append("".join(gens))
    nodes.append('<div class="row" style="margin-left:56px"><div class="node win">median champion<br><span class="tag">seed 20261215 · escalation 8.27%</span></div>'
                 '<div class="node">resurrect gen2-c<br><span class="tag">from fossil-gen2-c · identical hashes</span></div></div>')

    panel = ('<div class="panel" id="fossil-panel"><div class="tag">selected fossil</div>'
             '<h2 style="margin:6px 0 4px">gen2-c</h2>'
             '<p class="note" style="margin:0 0 8px">Won on selection (-3,608.57) but lost on validation (-4,776.67 vs parent -4,716.67). '
             'Cause of death: false positives up 285 to 312 for one extra fraud caught.</p>'
             '<p class="mono" style="margin:0 0 10px">checkpoint fossil-gen2-c · branch gen2-c</p>'
             '<button onclick="resurrect()">Resurrect fossil</button>'
             '<div id="resurrect-out" style="display:none; margin-top:12px" class="note">'
             '<b>Branch gen2-resurrect-c created from fossil-gen2-c.</b><br>'
             'The evaluator was run again on that branch:<br>'
             '<span class="mono">51bb8e1195d929806341b71671ca6d7949e1b6b4deab99f2944c6f0372ee3881  selection (original = resurrected)</span><br>'
             '<span class="mono">897d9e77bc9068bef0635cd8ad538055b81fbe523838158a04037fff0194d493  validation (original = resurrected)</span><br>'
             'Same decisions, same scores, same metrics. What was resurrected is not a copy of the numbers: it is the agent running again.</div></div>')
    js = """
function showFossil(name){document.getElementById('fossil-panel').style.display='block';}
function resurrect(){document.getElementById('resurrect-out').style.display='block';}
"""
    body = ('<div class="card"><h2 style="margin-top:0">Lineage tree</h2>'
            '<p class="note">Generation 2 is one parent and four first-generation candidates; the row below is the separate six-generation run. Dashed boxes are extinct lines, dotted orange boxes are fossils you can click.</p><div class="tree">%s</div>%s</div>' % ("".join(nodes), panel))
    return page("Lineage tree", "Element 2 - full lineage, with fossils you can click and resurrect.", body, js)


def build_curves(data):
    runs = [data["out__gen3-p15-s20261213.json"], data["out__gen3-p15-s20261214.json"],
            data["out__gen3-p15-s20261215.json"]]
    seeds = [r["seed"] for r in runs]

    def chart(split, w=520, h=260):
        vals = [[g["champion"][split]["fitness"] for g in r["generations"]] for r in runs]
        lo = min(min(v) for v in vals)
        hi = max(max(v) for v in vals)
        pad = (hi - lo) * 0.15 or 1
        lo -= pad
        hi += pad
        x = lambda i: 56 + i * ((w - 80) / 5.0)
        y = lambda v: h - 34 - (v - lo) / (hi - lo) * (h - 70)
        out = ['<svg width="%d" height="%d" viewBox="0 0 %d %d">' % (w, h, w, h)]
        for i in range(5):
            yy = 26 + i * ((h - 60) / 4.0)
            out.append('<line x1="52" y1="%.1f" x2="%d" y2="%.1f" stroke="#eef2f7"/>' % (yy, w - 16, yy))
        out.append('<polygon points="%s" fill="#fde68a" opacity="0.45"/>' % " ".join(
            ["%.1f,%.1f" % (x(i), y(max(v[i] for v in vals))) for i in range(6)] +
            ["%.1f,%.1f" % (x(i), y(min(v[i] for v in vals))) for i in range(5, -1, -1)]))
        colors = ["#b45309", "#047857", "#1d4ed8"]
        for k, v in enumerate(vals):
            pts = " ".join("%.1f,%.1f" % (x(i), y(val)) for i, val in enumerate(v))
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (pts, colors[k]))
            for i, val in enumerate(v):
                out.append('<circle cx="%.1f" cy="%.1f" r="3.4" fill="%s"/>' % (x(i), y(val), colors[k]))
        for i in range(6):
            out.append('<text x="%.1f" y="%d" font-size="11" fill="#6b7280" text-anchor="middle">gen %d</text>' % (x(i), h - 12, i + 1))
        out.append('<text x="6" y="%d" font-size="11" fill="#6b7280">%.0f</text>' % (y(hi) + 4, hi))
        out.append('<text x="6" y="%d" font-size="11" fill="#6b7280">%.0f</text>' % (y(lo) - 2, lo))
        out.append('</svg>')
        return "".join(out)

    legend = " ".join('<span class="chip" style="background:%s;color:#fff">seed %d</span>' % (c, s)
                      for c, s in zip(["#b45309", "#047857", "#1d4ed8"], seeds))
    body = ('<div class="card"><h2 style="margin-top:0">Fitness curves, three seeds, review price $15</h2>'
            '<p class="note">%s &nbsp; each line is one seed, the band is the min-max range across seeds. Not one smooth line.</p>'
            '<div class="grid2"><div><div class="tag">validation (month 6)</div>%s</div>'
            '<div><div class="tag">selection (months 4-5)</div>%s</div></div>'
            '<div class="grid3" style="margin-top:16px">'
            '<div class="card"><div class="kpi">-5.228<small>median validation, gen 6</small></div></div>'
            '<div class="card"><div class="kpi">-5.201<small>best seed (not used)</small></div></div>'
            '<div class="card"><div class="kpi">-5.344<small>worst seed, gen 6</small></div></div>'
            '</div></div>') % (legend, chart("validation"), chart("selection"))
    return page("Fitness curves", "Element 3 - three seeds on validation with a min-max band. Every seed improves, including the worst one.", body)


def build_diff(data):
    gen = load_genome("genome.json")
    mem = load_memory("memory/memory.json")
    empty = {"patterns": {}}
    changed = []
    with open("data/selection_eval.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            feats = parse_row(row)
            da, sa, _r, ba = score_and_decide(feats, gen, mem)
            db, sb, _r2, _bb = score_and_decide(feats, gen, empty)
            if da != db:
                changed.append((row, db, sb, da, sa, ba))
    def pick(pool, n):
        out, seen = [], set()
        for c in pool:
            k = (c[0]["housing_status"], c[0]["device_os"], c[0]["payment_type"], c[1], c[3])
            if k in seen:
                continue
            seen.add(k)
            out.append(c)
            if len(out) == n:
                break
        return out
    frauds = pick([c for c in changed if c[0]["fraud_bool"] == "1"], 4)
    legit = pick([c for c in changed if c[0]["fraud_bool"] == "0"], 4)
    sample = frauds + legit
    from collections import Counter
    trans = Counter((c[1], c[3]) for c in changed)
    nfraud = sum(1 for c in changed if c[0]["fraud_bool"] == "1")
    rows = []
    for row, db, sb, da, sa, ba in sample:
        rows.append('<tr><td class="mono">%s / %s / %s</td><td class="num">%s</td><td class="num">%.3f</td><td>%s</td>'
                    '<td class="num">+%.2f</td><td class="num">%.3f</td><td>%s</td><td>%s</td></tr>' % (
                        row["housing_status"], row["device_os"], row["payment_type"],
                        row["credit_risk_score"], sb, chips(db), ba, sa, chips(da),
                        '<span class="fraud">fraud</span>' if row["fraud_bool"] == "1" else '<span class="legit">legit</span>'))
    body = ('<div class="card"><h2 style="margin-top:0">Behaviour diff: parent without memory vs with inherited memory</h2>'
            '<p class="note">Same genome, same cases (months 4-5). %d decisions change: %d approve&rarr;escalate, %d escalate&rarr;block. '
            '%d of them are frauds, %d are legitimate. The examples below are %d fraud and %d legitimate cases whose decision moved, '
            'picked from different feature combinations.</p>'
            '<table><tr><th>housing / device / payment</th><th class="num">credit risk</th><th class="num">score, no memory</th>'
            '<th>decision</th><th class="num">boost</th><th class="num">score, with memory</th><th>decision</th><th>outcome</th></tr>'
            '%s</table>'
            '<div class="warnbox" style="margin-top:14px">Not just labels moving: selection fitness -4,136 (no memory) becomes -3,705 (with memory), '
            'recall 26.16%% becomes 27.33%%.</div></div>') % (len(changed), trans[("approve","escalate")],
        trans[("escalate","block")], nfraud, len(changed) - nfraud, len(frauds), len(legit), "".join(rows))
    return page("Behaviour diff", "Element 4 - proof that memory changes decisions, not just a file that gets read.", body)


def build_holdout(data):
    fin = data["lineage-final.json"]
    rec = data["out__recon-holdout.json"]
    rows = []
    for r in fin["table"]:
        hl = ' style="background:#fffbeb"' if r["split"] == "holdout" else ""
        rows.append('<tr%s><td>%s</td><td>%s</td><td class="num">%d</td><td class="num">%d</td><td class="num">%d</td>'
                    '<td class="num">%d</td><td class="num">%d</td><td class="num">%.2f%%</td><td class="num">%.2f%%</td>'
                    '<td class="num">%.2f%%</td><td class="num">%.4f</td><td class="num">$%.2f</td></tr>' % (
                        hl, {"induk gen0": "parent gen0", "juara median": "median champion"}.get(r["genome"], r["genome"]),
                        r["split"], r["rows"], r["tp"], r["fp"], r["fn"], r["escalate"],
                        100 * r["escalation_rate"], 100 * r["precision"], 100 * r["recall"], r["f1"], r["cost_per_1k"]))
    price = []
    med_last = data["out__gen3-p15-s20261215.json"]["generations"][-1]["champion"]
    for run in data["lineage-gen3.json"]["runs"]:
        usd = run["escalation_cost_usd"]
        if usd == 15:
            w, tag = med_last, "median 3 seed"
        else:
            w, tag = run["winner"], "1 seed"
        price.append('<tr%s><td class="num">$%d</td><td class="mono">%s</td><td>%s</td><td class="num">%.2f%%</td>'
                     '<td class="num">$%.2f</td><td class="num">$%.2f</td></tr>' % (
                         ' style="background:#fffbeb"' if usd == 15 else "",
                         usd, w["genome"], tag,
                         100 * w["selection"]["escalation_rate"],
                         w["selection"]["fitness"], w["validation"]["fitness"]))
    recon = []
    for key, label in (("empty_5", "no memory, $5"), ("empty_15", "no memory, $15"),
                       ("inherited_5", "inherited memory, $5"), ("inherited_15", "inherited memory, $15")):
        c = rec[key]
        recon.append('<tr><td>%s</td><td class="num">%d</td><td class="num">%d</td><td class="num">%d</td>'
                     '<td class="num">%d</td><td class="num">%.2f%%</td><td class="num">%.2f%%</td><td class="num">$%.2f</td></tr>' % (
                         label, c["tp"], c["fp"], c["fn"], c["esc"], 100 * c["precision"], 100 * c["recall"], c["cost_per_1k"]))
    d = rec["decomposition"]
    body = ('<div class="card"><h2 style="margin-top:0">Final holdout numbers (month 7), as they came out</h2>'
            '<p class="note">Review price $15. Holdout rows highlighted. The champion is cheaper and more precise, but it catches fewer frauds and blocks far fewer legitimate transactions.</p>'
            '<table><tr><th>genome</th><th>split</th><th class="num">rows</th><th class="num">tp</th><th class="num">fp</th>'
            '<th class="num">fn</th><th class="num">escalate</th><th class="num">escalate %%</th><th class="num">precision</th>'
            '<th class="num">recall</th><th class="num">f1</th><th class="num">cost/1k</th></tr>%s</table>'
            '<div class="grid3" style="margin-top:16px">'
            '<div class="card"><div class="kpi">-$133,89<small>cost per 1,000 rows, holdout</small></div></div>'
            '<div class="card"><div class="kpi">331 → 188<small>legit transactions blocked</small></div></div>'
            '<div class="card"><div class="kpi">25 → 20<small>frauds caught (down)</small></div></div>'
            '</div></div>'
            '<div class="card"><h2 style="margin-top:0">Review price sensitivity</h2>'
            '<p class="note">As review gets more expensive, evolution stops dumping cases into the queue: the escalation rate of the winner falls 9.92%% &rarr; 8.27%% &rarr; 5.81%%.</p>'
            '<table><tr><th class="num">price</th><th>winner genome</th><th>basis</th><th class="num">selection escalation</th>'
            '<th class="num">selection fitness</th><th class="num">validation fitness</th></tr>%s</table></div>'
            '<div class="card"><h2 style="margin-top:0">Baseline holdout reconciliation</h2>'
            '<p class="note">Two numbers that looked contradictory: $5,206.67 (stage 1) vs $5,383.33 (final run). Two factors plus one interaction explain all of it.</p>'
            '<table><tr><th>cell</th><th class="num">tp</th><th class="num">fp</th><th class="num">fn</th><th class="num">escalate</th>'
            '<th class="num">precision</th><th class="num">recall</th><th class="num">cost/1k</th></tr>%s</table>'
            '<div class="warnbox" style="margin-top:12px">%.2f (base) %+.2f (review price $5&rarr;$15) %+.2f (memory) %+.2f (interaction) = <b>%.2f</b>. '
            'Unexplained remainder: $0.00. Interaction = 93 extra escalations &times; $10 price difference.</div></div>') % (
        "".join(rows), "".join(price), "".join(recon),
        d["base"], d["price_effect"], d["memory_effect"], d["interaction"], d["result"])
    return page("Final numbers", "Element 5 - holdout table, review-price sensitivity, and the baseline reconciliation.", body)


def check_gen0(expected_paths=("results/out/gen0-validation.json", "out/gen0-validation.json")):
    """Recompute the parent genome on month 6 and compare with the recorded run.

    The generation-0 page is only usable on camera if it reproduces the numbers in the record, so
    this prints PASS/FAIL at build time instead of leaving it to the eye.
    """
    from evaluator import evaluate

    exp = None
    for p in expected_paths:
        if os.path.exists(p):
            exp = json.load(open(p))
            break
    if exp is None:
        print("gen0 check: SKIPPED (no recorded gen0-validation.json found)")
        return
    r = evaluate("data/validation.csv", "genome.json", "validation", "memory/memory.json", "inherited")
    c, m, d = r["confusion"], r["metrics"], r["decisions"]
    got = {"tp": c["true_positive"], "fp": c["false_positive"], "fn": c["false_negative"],
           "escalate": d["escalate"]}
    want = {"tp": exp["confusion"]["true_positive"], "fp": exp["confusion"]["false_positive"],
            "fn": exp["confusion"]["false_negative"], "escalate": exp["decisions"]["escalate"]}
    ok = got == want
    print("gen0 check: %s got %s want %s (precision %.2f%%, recall %.2f%%, $%.2f per 1k)" % (
        "PASS" if ok else "FAIL", got, want, 100 * m["precision"], 100 * m["recall"],
        m["cost_per_1k_rows"]))
    if not ok:
        raise SystemExit("gen0 page would not match the recorded run; refusing to build it")


def main():
    data = load_ui_data()
    check_gen0()
    pages = {
        "1-stream.html": build_stream(
            "ui-data/genomes__gen3__gen2-c-mf75b18-m049b6c-mc86a09.json", "genome.json",
            "Transaction stream",
            "Element 1 - the champion on the month-6 stream, with the memory inherited from its parent.",
            "Transaction stream - champion decisions (month 6)"),
        "1-stream-gen0.html": build_stream(
            "genome.json", "ui-data/genomes__gen3__gen2-c-mf75b18-m049b6c-mc86a09.json",
            "Transaction stream - generation 0",
            "Element 1, baseline - the parent genome on the same rows and the same memory.",
            "Transaction stream - parent (gen0) decisions (month 6)"),
        "2-tree.html": build_tree(data),
        "3-curves.html": build_curves(data),
        "4-diff.html": build_diff(data),
        "5-holdout.html": build_holdout(data),
    }
    for name, html in pages.items():
        open(os.path.join(OUT, name), "w", encoding="utf-8").write(html)
        print("wrote", name, len(html))


if __name__ == "__main__":
    main()
