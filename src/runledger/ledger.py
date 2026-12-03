"""A single-writer, exclusively created JSONL ledger."""

import hashlib
import json
from datetime import datetime, timezone

GENESIS = "0" * 64
FIELDS = {"index", "timestamp", "event_type", "payload", "prev_hash", "entry_hash"}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def entry_hash(body):
    return sha256(body["prev_hash"].encode("ascii") + canonical(body))


class Ledger:
    def __init__(self, path, on_event=None):
        self.path = path
        self.on_event = on_event
        self.index = 0
        self.head = GENESIS

    def __enter__(self):
        self.file = open(self.path, "xb")
        return self

    def __exit__(self, *exc):
        self.file.close()

    def tool(self, step, *, unseeded=False):
        from .capture import Capture

        return Capture(self).tool(step, unseeded=unseeded)

    def append(self, event_type, payload):
        entry = {
            "index": self.index, "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type, "payload": payload, "prev_hash": self.head,
        }
        entry["entry_hash"] = entry_hash(entry)
        self.file.write(canonical(entry) + b"\n")
        self.file.flush()
        self.head = entry["entry_hash"]
        self.index += 1
        if self.on_event:
            self.on_event(entry)


def read_verified(path):
    entries = []
    prev = GENESIS
    with open(path, "rb") as stream:
        for index, line in enumerate(stream):
            try:
                entry = json.loads(line)
                if (not isinstance(entry, dict) or entry.keys() != FIELDS
                        or type(entry["index"]) is not int or entry["index"] != index
                        or entry["prev_hash"] != prev or not isinstance(entry["payload"], dict)
                        or not isinstance(entry["event_type"], str)
                        or not isinstance(entry["timestamp"], str)):
                    raise ValueError("invalid schema, index or previous hash")
                body = {key: value for key, value in entry.items() if key != "entry_hash"}
                if entry_hash(body) != entry["entry_hash"]:
                    raise ValueError("entry hash mismatch")
                if canonical(entry) + b"\n" != line:
                    raise ValueError("noncanonical or incomplete line")
            except (ValueError, TypeError) as error:
                raise ValueError(f"Entry {index}: {error}") from error
            entries.append(entry)
            prev = entry["entry_hash"]
    if not entries:
        raise ValueError("Empty ledger")
    return entries
