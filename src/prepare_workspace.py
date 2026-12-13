"""Lay out the working directory the other scripts expect.

The scripts in this repository were written to run from the repository root, with the dataset and
the run records in fixed places. A clean clone has the records under results/, so this copies them
into place and builds ui-data/ for the UI builder.

    results/genome.json          -> ./genome.json
    results/memory/memory.json   -> ./memory/memory.json
    results/**/*.json            -> ./ui-data/<path with / replaced by __>.json

It only copies. Nothing in results/ is modified.
"""
import os
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")


def main():
    os.chdir(ROOT)
    shutil.copy(os.path.join(RESULTS, "genome.json"), "genome.json")
    os.makedirs("memory", exist_ok=True)
    shutil.copy(os.path.join(RESULTS, "memory", "memory.json"), os.path.join("memory", "memory.json"))
    os.makedirs("ui-data", exist_ok=True)
    n = 0
    for dirpath, _dirnames, filenames in os.walk(RESULTS):
        for name in sorted(filenames):
            if not name.endswith(".json"):
                continue
            src = os.path.join(dirpath, name)
            rel = os.path.relpath(src, RESULTS).replace(os.sep, "__")
            shutil.copy(src, os.path.join("ui-data", rel))
            n += 1
    print("wrote genome.json, memory/memory.json and %d files in ui-data/" % n)


if __name__ == "__main__":
    main()
