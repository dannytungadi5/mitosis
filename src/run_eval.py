"""CLI: run the agent over one split and print the evaluation as JSON."""
import argparse
import json

from agent import run
from evaluator import evaluate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--genome", default="genome.json")
    ap.add_argument("--memory", default="memory/memory.json")
    ap.add_argument("--memory-mode", default="inherited", choices=["inherited", "empty"])
    ap.add_argument("--cases", default="")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    cases = args.cases or ("out/cases-%s-%s.jsonl" % (args.split, args.memory_mode))
    rows = run(args.data, args.genome, args.memory, args.memory_mode, cases, args.split)
    result = evaluate(args.data, args.genome, args.split, args.memory, args.memory_mode)
    assert rows == result["rows"], (rows, result["rows"])
    text = json.dumps(result, sort_keys=True, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
