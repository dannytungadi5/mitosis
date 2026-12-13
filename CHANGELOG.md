# Changelog

## v0.1.0 - 2026-12-13

First public version, published after the run finished. Everything here was produced before the
repository existed; the numbers are the run's own records, not a re-run for publication.

- Agent: rule genome + case memory, cost-based decisions (`approve` / `escalate` / `block`).
- Stage 1: genome seeded on the selection split, thresholds calibrated under a 5% block cap and a
  5% escalate cap, determinism gate (two separate execs, byte-identical output).
- Stage 2: one full generation on the disk with four branches, three fossil checkpoints and a
  resurrection branch that reproduced the original run's hashes.
- Stage 3: six generations, population 6, three seeds, three review prices ($5 / $15 / $40).
- Stage 3c: holdout opened only after the champion was locked; read twice, for the final table and the reconciliation. Champion chosen as the median seed at $15; the holdout was deleted and verified
  absent after each read.
- Stage 3d: baseline reconciliation, 2x2 on the holdout (memory on/off x price $5/$15), remainder
  $0.00.
- Stage 4: dataset provenance checked against the Kaggle original (identical sha256).
- Stage 5: five static UI pages built from the run's records.
- Known limits: single-month holdout (9,000 rows, 129 frauds), synthetic data only, UI is static
  and the resurrection button replays a recorded run, no automated tests.
