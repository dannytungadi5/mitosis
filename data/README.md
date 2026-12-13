# data/

Empty on purpose. The dataset is not redistributed here.

Download `Base.csv` from the Kaggle dataset
`sgpjesus/bank-account-fraud-dataset-neurips-2022` (version 2), check it against

```
sha256 7bf10a37ce07e72e14c1b09e5efee3d27261baff4facc7da767b0474dcf9b809  Base.csv
213427735 bytes, 1,000,001 lines including the header
```

then from the repository root:

```bash
python3 src/build_dataset.py   # 60k temporal subset: selection / validation / holdout
python3 src/build_slices.py    # stage-2 slices: warmup / selection_eval / validation / holdout
```

The evolution code only reads `warmup.csv`, `selection_eval.csv` and `validation.csv`.
`holdout.csv` is meant to be deleted from the working disk before evolution starts; that is how the
run in `results/` was done.
