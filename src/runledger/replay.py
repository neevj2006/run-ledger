"""Rerun a verified experiment and compare its logical steps."""

from runledger_demo import EXPERIMENT, run

from .diff import compare
from .ledger import Ledger, read_verified
from .llm import ChatAPI, Recorded


def replay(source, destination, mode, tolerance, dataset=None):
    original = read_verified(source)
    start = original[0]
    if (start["event_type"] != "run_start" or start["payload"].get("experiment") != EXPERIMENT
            or original[-1]["event_type"] != "run_end"):
        raise ValueError("Replay requires a completed ledger for the supported experiment")
    config = start["payload"]
    client = Recorded(original) if mode == "recorded" else ChatAPI(config["provider"])
    error_message = None
    with Ledger(destination) as ledger:
        try:
            run(ledger, client, config, dataset)
        except (ValueError, OSError, KeyError, IndexError) as error:
            error_message = str(error)
            ledger.append("run_error", {"error": type(error).__name__})
    report = compare(original, read_verified(destination), tolerance)
    return {"mode": mode, "original_head": original[-1]["entry_hash"],
            "error": error_message, **report}
