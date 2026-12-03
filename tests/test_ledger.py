import json

import pytest

from runledger.ledger import Ledger, canonical, read_verified


def test_chain_detects_changed_payload(tmp_path):
    path = tmp_path / "trace.jsonl"
    with Ledger(path) as ledger:
        ledger.append("first", {"value": 1})
        ledger.append("second", {"value": 2})
    assert len(read_verified(path)) == 2
    first, second = path.read_bytes().splitlines()
    edited = json.loads(first)
    edited["payload"]["value"] = 99
    path.write_bytes(canonical(edited) + b"\n" + second + b"\n")
    with pytest.raises(ValueError, match="Entry 0: entry hash mismatch"):
        read_verified(path)


def test_writer_refuses_existing_file(tmp_path):
    path = tmp_path / "trace.jsonl"
    with Ledger(path) as ledger:
        ledger.append("marker", {})
    with pytest.raises(FileExistsError), Ledger(path):
        pass
    assert read_verified(path)[0]["event_type"] == "marker"
