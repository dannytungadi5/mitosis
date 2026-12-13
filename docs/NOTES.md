# Mitosis stage 1 notes (working file, not a repo)

## Dataset
- Variant: BAF **Base** (Bank Account Fraud Dataset Suite, NeurIPS 2022, Feedzai).
  Base is the reference variant: 1,000,000 rows, 30 features + `fraud_bool` + `month`,
  overall fraud rate 1.1029%, and the documented month-by-month drift.
  Variants I-V change the fraud rate for fairness studies, so they are not used.
- Provenance: mirror `jAEhEEkIM/operationbench-baf-raw` on Hugging Face (file `Base.csv`,
  213,427,735 bytes, byte count and row count checked). Verified against the Kaggle original
  before publishing: same sha256 `7bf10a37...b809`, same size, same line count. See
  `docs/checksum-baf.txt`.
- Subset: 60,000 rows, temporal split by the `month` column, sampled with seed 20261213
  and written back in original file order.
  - selection = months 0-5, 7,000 rows each = 42,000 (410 frauds, 0.976%)
  - validation = month 6, 9,000 rows (112 frauds, 1.244%)
  - holdout = month 7, 9,000 rows (129 frauds, 1.433%)
- Full-dataset fraud rate per month: m0 1.133%, m1 0.939%, m2 0.875%, m3 0.922%,
  m4 1.137%, m5 1.183%, m6 1.341%, m7 1.475%. Drift is real and monotone-ish, so the
  split is temporal and no number is compared across months.

## Genome (`genome.json`, v1, "mitosis-gen0")
- A rule is a list of conditions that must all hold; a rule carries a weight in (0,1).
- Score = 1 - prod(1 - weight) over fired rules. Thresholds: block 0.89, escalate 0.55.
- Thresholds were chosen on the **selection** split only, by cost-based fitness, under
  two operational caps: at most 5% blocked and at most 5% escalated.
- Cost model: missed fraud $500, false positive $25, escalation $5.
  fitness = -(cost / rows * 1000).
- The 12 generation-0 rules were seeded from univariate/pairwise lift on the selection
  split. Evolution (stage 2-3) mutates them; nothing here is hand-tuned on validation
  or holdout.

## Files
- `agent.py` decision loop (deterministic), `evaluator.py` metrics, `run_eval.py` CLI,
  `calibrate.py` threshold search, `build_dataset.py` subset builder.
- `data/` the three splits + `manifest.json` with per-month counts.
- `out/` evaluation output and the agent's memory file per split per run.

## Determinism gate
Two separate `run_eval.py` invocations per split, in two separate serverless exec calls
of the same disk, produce byte-identical `*.json` and `*.jsonl` files. See the hashes
in the stage 1 report.

## Stage 2: one full generation (2026-12-13)
- Slices: warmup months 0-3 (28,000) builds memory; selection_eval months 4-5 (14,000);
  validation month 6 (9,000); holdout month 7 deleted from the disk.
- Memory: per application shape (housing_status|device_os|payment_type|keep_alive_session|
  foreign_request) the agent remembers how many flagged cases it saw and how many were
  fraud. Rates >= 4% / 8% / 15% lift the score by 0.08 / 0.18 / 0.30.
- A/B on selection_eval: 240 decisions changed (219 approve->escalate, 21 escalate->block),
  17 of them frauds, 223 legit.
- Parent checkpoint `gen2-parent` on main, four branches gen2-a..d, one readable mutation
  each, fossil checkpoints on the three losers, `gen2-resurrect-c` re-ran from
  `fossil-gen2-c` with byte-identical output.
- Winner: gen2-d (new rule housing_status=BA AND bank_months_count<0), chosen on validation.
- Full record in `lineage.json`.

## Stage 3: six generations, three escalation prices (2026-12-13)
- Population 6, founders gen2-a..d, seed 20261213, selection on months 4-5,
  validation month 6 read only for reporting. Holdout still absent from the disk.
- Children per generation: two mutations of the two strongest, two crossovers, and
  the population keeps the champion plus the individual furthest from it, so it does
  not collapse onto one line.
- Winner at $5 / $15 / $40 escalation cost: three different genomes, and the winner's
  escalation rate falls 9,9% -> 7,6% -> 5,8% as review gets more expensive.
- At $40 the validation curve does not improve: selection fitness rises while the
  month-6 number ends slightly worse than generation 1. Reported as is.
- Six checkpoints gen3-p5-g1..g6, one per generation of the $5 run.
- Repeat run of $5 produced a byte-identical record.
- Full record in `lineage-gen3.json`.

## Final numbers (holdout opened only after the champion was locked; read twice, for the final table and the reconciliation; 2026-12-13 02:51 UTC)
Champion `gen2-c-mf75b18-m049b6c-mc86a09` (median of three seeds at $15 review cost).
Holdout was uploaded, read once, and deleted from the disk in the same exec; verified absent.
Final table and the delta against the parent genome are in `lineage-final.json`.
The champion wins on cost and precision but catches fewer frauds than the parent on holdout
(20 vs 25); the gain comes from far fewer false positives (188 vs 331).
