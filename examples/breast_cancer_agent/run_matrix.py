"""Record three live runs, replay each twice, and generate aggregate artifacts."""

import argparse
import json
import subprocess
from pathlib import Path

STATUSES = ("identical", "numerically-close", "different", "missing")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--provider", choices=("ollama", "openai"), default="ollama")
    parser.add_argument("--model")
    args = parser.parse_args()
    args.output.mkdir()
    summaries = []
    rows = []
    for number, seed in enumerate((42, 43, 44), start=1):
        ledger = args.output / f"run-{number}.jsonl"
        command = ["runledger", "run", ledger, "--seed", str(seed), "--temperature", "0.7",
                   "--provider", args.provider]
        if args.model:
            command.extend(["--model", args.model])
        subprocess.run(command, check=True)
        subprocess.run(["runledger", "verify", ledger], check=True)
        for mode in ("recorded", "live"):
            summary = args.output / f"run-{number}-{mode}.json"
            subprocess.run(["runledger", "replay", ledger, "--mode", mode, "--output", summary],
                           check=True)
            counts = json.loads(summary.read_text(encoding="utf-8"))["counts"]
            rows.append(f"| {number} | {seed} | {mode} | "
                        + " | ".join(str(counts[status]) for status in STATUSES) + " |")
            summaries.append(summary)
    table = ["| Run | Seed | Mode | Identical | Numerically close | Different | Missing |",
             "| --- | --- | --- | ---: | ---: | ---: | ---: |", *rows]
    (args.output / "TABLE.md").write_text("\n".join(table) + "\n", encoding="utf-8")
    subprocess.run(["runledger", "report", *summaries, "--output", args.output / "report.html"],
                   check=True)


if __name__ == "__main__":
    main()
