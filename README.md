# Mitosis

An agent that evolves fraud-decision rules, keeps a lineage of every branch it tried on
[Archil](https://archil.com) disks, and reports its final numbers without dressing them up.

Built for the Archil Holiday Hackathon. The UI copy is in Indonesian; this README is in English.

## What it is

The agent scores a bank-account application with a **genome**: a list of rules (all conditions
must hold, each rule carries a weight), combined as `score = 1 - prod(1 - weight)` over the rules
that fire, plus a **memory boost** from what the agent saw in its own past. Two thresholds turn
the score into `approve` / `escalate` / `block`.

Evolution keeps a population of 6 for 6 generations. Children are mutations of the two strongest
individuals (threshold, rule weight, condition value, or a brand new rule) plus two crossovers.
Each genome gets its own branch on the Archil disk, every generation writes a checkpoint, the
losers are kept as **fossil** checkpoints, and one fossil is **resurrected** by re-running the
evaluator on a branch created from that checkpoint.

Fitness is money, not accuracy:

```
cost     = missed_fraud * 500 + false_positive * 25 + escalation * review_cost
fitness  = -cost / rows * 1000          (so: dollars per 1,000 applications)
```

`review_cost` is the price of a manual review. It is a knob, not a constant: the whole point of
the price sweep is that a more expensive review should teach the agent to escalate less.

## Results, as they came out

Review price locked at **$15**. Champion is the **median seed** of three, not the best one.

| genome | split | rows | tp | fp | fn | escalate | esc % | precision | recall | f1 | cost / 1k |
|---|---|---|---|---|---|---|---|---|---|---|---|
| parent gen0 | selection (m4-5) | 14,000 | 47 | 431 | 73 | 920 | 6.57% | 9.83% | 27.33% | 0.1446 | $4,362.50 |
| parent gen0 | validation (m6) | 9,000 | 24 | 285 | 65 | 565 | 6.28% | 7.77% | 21.43% | 0.1140 | $5,344.44 |
| parent gen0 | **holdout (m7)** | 9,000 | 25 | 331 | 64 | 545 | 6.06% | 7.02% | 19.38% | 0.1031 | $5,383.33 |
| champion | selection (m4-5) | 14,000 | 38 | 252 | 67 | 1,158 | 8.27% | 13.10% | 22.09% | 0.1645 | $4,083.57 |
| champion | validation (m6) | 9,000 | 20 | 160 | 64 | 737 | 8.19% | 11.11% | 17.86% | 0.1370 | $5,228.33 |
| champion | **holdout (m7)** | 9,000 | 20 | 188 | 64 | 703 | 7.81% | 9.62% | 15.50% | 0.1187 | $5,249.44 |

Champion genome: `gen2-c-mf75b18-m049b6c-mc86a09`, 11 rules, block 0.94, escalate 0.55, seed 20261215.

**How to read it.** The champion is $133.89 per 1,000 rows cheaper on holdout, and more precise.
It is **not** better at catching fraud: it catches 20 frauds where the parent catches 25, and its
recall drops from 19.38% to 15.50%. The gain comes from blocking far fewer legitimate
applications (331 -> 188) and pushing more borderline cases to review (6.06% -> 7.81%).
Holdout is one month, 9,000 rows, 129 frauds, so a 2.49% cost difference is well inside the noise.
The direction is what the numbers support; the exact delta is not.

Price sensitivity (three separate 6-generation runs, one seed each except $15 which is the median
of three):

| review cost | winner | winner escalation (selection) | fitness selection | fitness validation |
|---|---|---|---|---|
| $5 | `x-c04e1562-mcf7ee4` | 9.92% | -$3,342.50 | -$4,391.67 |
| $15 | `gen2-c-mf75b18-m049b6c-mc86a09` | 8.27% | -$4,083.57 | -$5,228.33 |
| $40 | `x-2df86e5b-m7b1f7b` | 5.81% | -$5,627.50 | -$6,835.56 |

As review gets more expensive the agent stops dumping cases into the queue. At $40 the validation
curve stops improving: selection fitness keeps rising while the month-6 number ends worse than
generation 1. That is in `results/lineage-gen3.json` and is not smoothed over.

Three seeds at $15, champion fitness per generation (validation): gen 1 -5,485.56 (all seeds
identical, they share the founders), gen 6 min -5,343.89 / median -5,228.33 / max -5,201.11.
Every seed improves both splits, and the worst seed's curve improves in every generation, so the
result is not one lucky line. Curves: `results/lineage-gen3-seeds.json`.

### The baseline reconciliation

Two holdout numbers looked contradictory: $5,206.67 (stage 1) and $5,383.33 (final run). They are
the same parent genome under two assumptions. A 2x2 on the holdout split explains all of it:

| cell | tp | fp | fn | escalate | precision | recall | cost / 1k |
|---|---|---|---|---|---|---|---|
| no memory, $5 | 22 | 324 | 73 | 452 | 6.36% | 17.05% | $5,206.67 |
| no memory, $15 | 22 | 324 | 73 | 452 | 6.36% | 17.05% | $5,708.89 |
| inherited memory, $5 | 25 | 331 | 64 | 545 | 7.02% | 19.38% | $4,777.78 |
| inherited memory, $15 | 25 | 331 | 64 | 545 | 7.02% | 19.38% | $5,383.33 |

```
  5,206.67  base
+   502.22  review price $5 -> $15        (452 escalations x $10 / 9,000 x 1,000)
-   428.89  inherited memory              (93 fewer escalations at $5)
+   103.33  interaction                   (those 93 escalations also pay the new price)
= 5,383.33  unexplained remainder: $0.00
```

Record: `results/out/recon-holdout.json`.

## How Archil is used

Everything that matters about the run happens on an Archil disk, not on the laptop.

- **Disk**: one disk, region `aws-us-east-1`, mounted at `/mnt/archil`. The dataset slices, the
  genome population, the checkpoints and the evaluator all live there. `src/run_exec.py` calls the
  control API to run a command on the disk and returns exit code, timing, stdout and stderr.
- **Serverless exec**: no VM is kept alive between steps. Each evaluation step is one exec; the
  disk is the only state that carries over.
- **Checkpoints**: `archil checkpoints create /mnt/archil <name>` after every generation
  (`gen3-p15-g1` ... `gen3-p15-g6`), plus one checkpoint per losing branch (`fossil-gen2-a`,
  `-b`, `-c`) and one per winning branch.
- **Branches**: every candidate genome is its own branch on the disk (`gen2-a` ... `gen2-d`,
  `gen2-resurrect-c`). A branch is a filesystem, so "what did this genome see" is answerable
  exactly, and a dead branch is still readable later.
- **Resurrection**: `gen2-resurrect-c` was created from `fossil-gen2-c` and the evaluator was run
  again there. The output hashes are identical to the original run
  (`51bb8e11...` selection, `897d9e77...` validation), which is the point: the fossil is a real
  agent that really ran again, not a saved JSON.
- **Determinism**: the whole $5 run was repeated on the disk and produced a byte-identical record
  (`sha256 out/gen3-p5.json = 3020b3925841b42f89938ba54f1e6b778a3e9a27ac318129eca3644bf773e3f7`).
- **Holdout lock**: `data/holdout.csv` was deleted from the disk before evolution started. The
  evolution code only ever opens `warmup.csv`, `selection_eval.csv` and `validation.csv`. The
  holdout was uploaded, read once, and deleted in the same exec, twice in total (final evaluation
  and the reconciliation above), and each time the disk was checked afterwards to confirm it was
  gone.

Getting results back: `src/fetch_results.cjs` (Node, `npm i disk`) pulls the JSON records off the
disk with the SDK; `ARCHIL_API_KEY` comes from the environment, `ARCHIL_DISK_ID` (or argv[2]) is
the disk.

### Credit usage

Read from the provider's own meter (`GET /api/billing/usage`) on 13 Dec 2026, window 6 Dec 00:00
to 14 Dec 00:00 UTC:

| meter | quantity | cost |
|---|---|---|
| serverless tool calls | 23 calls | $0.00 |
| active data | 0.000009223 GiB-months | $0.00 |
| data transfer | 0 GiB | $0.00 |
| sandbox memory | 0 GiB-hours | $0.00 |
| sandbox vCPU | 0 vCPU-hours | $0.00 |

Disk active data at the time: 10,236,661 bytes. Free-plan allowances we measured at the start of
the project: 5 disks, 1,000 serverless tool calls, 1 hour sandbox compute per month. One disk and
23 calls were used, so the whole run fit inside the free plan and the billed total was $0.00.
The count is the provider's own meter, read from `GET /api/billing/usage` on 2026-12-13 after the
last run; every call in the window fell on that day.

## Dataset

BAF **Base** variant of the Bank Account Fraud Dataset Suite (NeurIPS 2022, Feedzai).

- Upstream: <https://www.kaggle.com/datasets/sgpjesus/bank-account-fraud-dataset-neurips-2022>
  (dataset version 2, "Update 2023-11-29 - Remove relationship between index and label").
- File: `Base.csv`, 213,427,735 bytes, 1,000,000 rows, 30 features + `fraud_bool` + `month`.
- `sha256(Base.csv) = 7bf10a37ce07e72e14c1b09e5efee3d27261baff4facc7da767b0474dcf9b809`
- We did not ship the CSV. The copy used during the run came from the Hugging Face mirror
  `jAEhEEkIM/operationbench-baf-raw`, and before publishing we verified it byte-for-byte against
  the Kaggle original (same sha256, same size, same 1,000,001 lines including the header). How that
  check was done is in `docs/checksum-baf.txt`.
- License: CC BY-NC-SA 4.0. This repository is non-commercial research code.

Limits worth knowing before quoting any number here:

- BAF is **synthetic** (differentially private noise, feature encoding, CTGAN), built to look like
  a real fraud stream. It is not real customer data, and a model that wins here has not been shown
  to win on production traffic.
- Only the `Base` variant is used. Variants I-V change the fraud rate on purpose for fairness
  studies, so mixing them would make the numbers incomparable.
- The month column has real drift (fraud rate 1.133% in month 0 up to 1.475% in month 7), so all
  comparisons are within a month, never across months.
- The holdout is a single month: 9,000 rows, 129 frauds. Confidence intervals are wide. A 2.49%
  cost difference between two genomes is not a result; the direction is.

Splits (temporal, fixed seed 20261213, written back in original file order):

| slice | months | rows | used for |
|---|---|---|---|
| selection | 0-5, 7 | 42,000 | stage-1 genome seeding and threshold calibration |
| warmup | 0-3 | 28,000 | the agent's past: builds its case memory |
| selection_eval | 4-5 | 14,000 | everything evolution is allowed to see |
| validation | 6 | 9,000 | choosing the winner, reporting only |
| holdout | 7 | 9,000 | opened twice, deleted after each read |

## Running it from a clean clone

Python 3 standard library only. Node is needed only for the optional Archil fetch script.

```bash
git clone https://github.com/<your-account>/mitosis && cd mitosis

# 1. dataset: download Base.csv from Kaggle (see sha256 above) and put it here
ls -l Base.csv

# 2. build the subset and the slices
python3 src/build_dataset.py          # -> data/selection.csv, validation.csv, holdout.csv, manifest.json
python3 src/build_slices.py           # -> data/warmup.csv, selection_eval.csv, validation.csv, holdout.csv

# 3. workspace layout the scripts expect (genome, memory, ui-data)
python3 src/prepare_workspace.py

# 4. the agent's memory, built from its own past
python3 src/build_memory.py           # -> memory/memory.json

# 5. one evaluation, cost-based
python3 src/run_eval.py --split validation --data data/validation.csv \
  --genome genome.json --memory memory/memory.json --memory-mode inherited --out out/gen0-validation.json

# 6. evolution: 6 generations, population 6 (once per seed to match the three-seed curves)
python3 src/evolution.py --escalation-cost 15 --seed 20261213 --out out/gen3-p15-s20261213.json
python3 src/evolution.py --escalation-cost 15 --seed 20261214 --out out/gen3-p15-s20261214.json
python3 src/evolution.py --escalation-cost 15 --seed 20261215 --out out/gen3-p15-s20261215.json

# 7. the three-seed summary, the price sweep, the final table and the reconciliation
python3 src/summarize_seeds.py
python3 src/eval_final.py             # reads data/holdout.csv once, then deletes it
python3 src/recon.py                  # the 2x2 above, also deletes the holdout afterwards

# 8. the UI (static HTML, data baked in, no server)
python3 src/ui_build.py               # -> ui/*.html, open them in a browser
#    ui_build.py recomputes the generation-0 month-6 numbers first and refuses to build the
#    generation-0 page unless they match results/out/gen0-validation.json
```

To reproduce the run on Archil instead of a laptop, put the same tree on a disk and drive it with
`src/run_exec.py`:

```bash
printf '%s\n' 'python3 evolution.py --escalation-cost 15 --seed 20261215 --out out/gen3-p15-s20261215.json' > cmd.txt
ARCHIL_API_KEY=... python3 src/run_exec.py dsk-xxxxxxxxxxxx cmd.txt
```

`src/evolution.py` calls `archil checkpoints create /mnt/archil <prefix>-gN` after each generation,
so run it on the disk with the Archil CLI available if you want checkpoints.

## Repository layout

```
src/            agent, evaluator, evolution, calibration, the two holdout scripts, UI builder
ui/             six static pages: the transaction stream for the champion and for
                generation 0, lineage tree, fitness curves, behaviour diff, final numbers
results/        every number quoted above, as the run wrote it (genomes, lineage records,
                per-generation outputs, case-level traces, memory, reconciliation)
docs/NOTES.md   the working log, written while the run happened
docs/screenshots/  the five pages as rendered
data/           empty on purpose; rebuilt from Base.csv by the scripts
```

## What was not tested

- BAF only. No production traffic, no real institution's data.
- One holdout month. No repeated holdout, no cross-validation across months.
- The UI is static HTML with real run data baked in. The "resurrect fossil" button replays the
  recorded resurrection run; it does not start an evolution run. The live resurrection happened on
  the disk (`gen2-resurrect-c`) and its hashes are in `results/lineage.json`.
- No automated tests or CI. The evaluation scripts are run by hand.
- Credit figures are the provider meter for one billing period, not a cost model for a longer run.

## License

Code: MIT (see `LICENSE`). Dataset: CC BY-NC-SA 4.0, belongs to the BAF authors; not redistributed
here.
