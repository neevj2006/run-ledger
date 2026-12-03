"""Compare logical steps, excluding transport metadata from LLM comparisons."""

import math

from .ledger import canonical
from .llm import response_message

STATUSES = ("identical", "numerically-close", "different", "missing")


def close(left, right, tolerance):
    if type(left) is not type(right):
        return False
    if isinstance(left, float):
        return math.isclose(left, right, rel_tol=0, abs_tol=tolerance)
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(
            close(left[key], right[key], tolerance) for key in left
        )
    if isinstance(left, list):
        return len(left) == len(right) and all(
            close(a, b, tolerance) for a, b in zip(left, right)
        )
    return left == right


def index(entries):
    steps = {}
    context = {}
    for event in entries:
        kind, payload = event["event_type"], event["payload"]
        if kind in {"env_snapshot", "seed_set", "data_hash"}:
            context[kind] = payload
        elif kind == "llm_call":
            message = response_message(payload["response"])
            steps[payload["step"]] = {"request": payload["request"], "message": message,
                                      "model": payload["response"].get("model")}
        elif kind == "llm_error":
            steps[payload["step"]] = {"request": payload["request"], "error": payload["error"]}
        elif kind == "tool_call":
            steps[payload["step"]] = {"tool": payload["name"], "arguments": payload["arguments"],
                                      "unseeded": payload["unseeded"]}
        elif kind in {"tool_result", "tool_error"}:
            steps[payload["step"]].update({key: value for key, value in payload.items()
                                           if key in {"result", "error"}})
    return steps, context


def compare(original, replayed, tolerance):
    expected, before = index(original)
    actual, after = index(replayed)
    changes = [name for name in before.keys() | after.keys() if before.get(name) != after.get(name)]
    rows = []
    for step in dict.fromkeys([*expected, *actual]):
        left, right = expected.get(step), actual.get(step)
        cause = ""
        if left is None or right is None or (
            "error" in left or "error" in right or
            ("tool" in left and ("result" not in left or "result" not in right))
        ):
            status, cause = "missing", "A completed step is absent from one trace"
        elif canonical(left) == canonical(right):
            status = "identical"
        else:
            status = "numerically-close" if close(left, right, tolerance) else "different"
            causes = []
            if "message" in left:
                if left["request"] != right["request"]:
                    causes.append("LLM request changed")
                if left["message"] != right["message"]:
                    causes.append("LLM response changed")
                if left["model"] != right["model"]:
                    causes.append("Reported model changed")
            else:
                if left.get("arguments") != right.get("arguments"):
                    causes.append("Tool arguments changed")
                if left.get("unseeded") and left["result"].get("note_id") != right["result"].get("note_id"):
                    causes.append("Note ID draws from OS entropy with no seed")
                if "data_hash" in changes:
                    causes.append("Dataset bytes changed")
            cause = "; ".join(causes) or "Cause undetermined"
        rows.append({"step": step, "status": status, "cause": cause,
                     "original": left, "replayed": right})
    return {"absolute_tolerance": tolerance, "context_changes": sorted(changes),
            "context": {"original": before, "replayed": after}, "steps": rows,
            "counts": {status: sum(row["status"] == status for row in rows)
                       for status in STATUSES}}
