"""Command-line entry points for capture, verification, replay and reporting."""

import argparse
import json
import math
from pathlib import Path

from runledger_demo import EXPERIMENT, run

from .ledger import Ledger, read_verified
from .llm import ChatAPI
from .replay import replay
from .report import render

MODELS = {"openai": "gpt-4o-mini", "ollama": "qwen2.5:1.5b-instruct-q4_K_M"}


def tolerance_value(value):
    number = float(value)
    if not math.isfinite(number) or number < 0:
        raise argparse.ArgumentTypeError("tolerance must be finite and nonnegative")
    return number


def uint32(value):
    number = int(value)
    if not 0 <= number < 2**32:
        raise argparse.ArgumentTypeError("seed must be an unsigned 32-bit integer")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(prog="runledger")
    commands = parser.add_subparsers(dest="command", required=True)
    record = commands.add_parser("run")
    record.add_argument("ledger", type=Path)
    record.add_argument("--provider", choices=MODELS, default="ollama")
    record.add_argument("--model")
    record.add_argument("--seed", type=uint32, default=42)
    record.add_argument("--llm-seed", type=int)
    record.add_argument("--temperature", type=tolerance_value, default=0.4)
    record.add_argument("--dataset", type=Path)
    verify = commands.add_parser("verify")
    verify.add_argument("ledger", type=Path)
    again = commands.add_parser("replay")
    again.add_argument("ledger", type=Path)
    again.add_argument("--mode", choices=("recorded", "live"), default="recorded")
    again.add_argument("--tolerance", type=tolerance_value, default=1e-9)
    again.add_argument("--dataset", type=Path)
    again.add_argument("--output", type=Path, required=True)
    html = commands.add_parser("report")
    html.add_argument("summaries", nargs="+", type=Path)
    html.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            config = {"experiment": EXPERIMENT, "provider": args.provider,
                      "model": args.model or MODELS[args.provider], "seed": args.seed,
                      "llm_seed": args.llm_seed, "temperature": args.temperature}
            client = ChatAPI(args.provider)

            def show(event):
                label = event["payload"].get("step", "")
                print(event["index"], event["event_type"], label, flush=True)

            with Ledger(args.ledger, on_event=show) as ledger:
                best = run(ledger, client, config, args.dataset)
            print("Selected trial", best["trial"], "with validation accuracy", best["accuracy"])
        elif args.command == "verify":
            entries = read_verified(args.ledger)
            print(f"Verified {len(entries)} entries. Head {entries[-1]['entry_hash']}")
            if entries[-1]["event_type"] != "run_end":
                print("No completed experiment marker.")
        elif args.command == "replay":
            trace = args.output.with_suffix(".jsonl")
            if args.output.suffix.lower() != ".json":
                raise ValueError("Replay summary output must end in .json")
            if args.output.exists():
                raise FileExistsError(args.output)
            summary = replay(args.ledger, trace, args.mode, args.tolerance, args.dataset)
            with args.output.open("x", encoding="utf-8") as result_file:
                json.dump(summary, result_file, indent=2, ensure_ascii=False)
                result_file.write("\n")
            print(json.dumps(summary["counts"]))
            if summary["error"]:
                parser.exit(1, f"Replay stopped: {summary['error']}\n")
        else:
            if any(args.output.resolve() == path.resolve() for path in args.summaries):
                raise ValueError("HTML output must be separate from the summaries")
            reports = [(path.stem, json.loads(path.read_text(encoding="utf-8")))
                       for path in args.summaries]
            with args.output.open("x", encoding="utf-8") as output:
                output.write(render(reports))
            print(args.output)
    except (ValueError, OSError, KeyError, IndexError) as error:
        parser.exit(1, f"runledger: {error}\n")
