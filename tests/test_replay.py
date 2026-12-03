import json
from importlib.resources import files

from runledger.diff import close
from runledger.ledger import Ledger
from runledger.replay import replay
from runledger_demo import EXPERIMENT, run


class FixtureModel:
    def complete(self, request):
        trial = request["messages"][-1]["content"]
        depth = json.loads(trial)["trial"] + 2
        return {"model": "test-fixture", "choices": [{"message": {
            "role": "assistant", "content": json.dumps({"n_estimators": 8, "max_depth": depth})
        }}]}


def test_recorded_replay_detects_entropy_and_changed_dataset(tmp_path):
    source = tmp_path / "original.jsonl"
    config = {"experiment": EXPERIMENT, "provider": "fixture", "model": "test-fixture",
              "seed": 42, "temperature": 0.4, "llm_seed": None}
    with Ledger(source) as ledger:
        run(ledger, FixtureModel(), config)

    summary = replay(source, tmp_path / "recorded.jsonl", "recorded", 1e-9)
    assert summary["error"] is None
    assert summary["counts"] == {"identical": 17, "numerically-close": 0,
                                 "different": 1, "missing": 0}
    note = summary["steps"][-1]
    assert note["step"] == "write_note"
    assert "OS entropy" in note["cause"]

    source_data = files("sklearn.datasets.data").joinpath("breast_cancer.csv").read_bytes()
    changed = tmp_path / "changed.csv"
    changed.write_bytes(source_data.rstrip() + b"\n\n")
    summary = replay(source, tmp_path / "changed.jsonl", "recorded", 1e-9, changed)
    assert summary["error"] is None
    assert "data_hash" in summary["context_changes"]
    assert summary["steps"][0]["status"] == "different"
    assert "Dataset bytes changed" in summary["steps"][0]["cause"]
    assert summary["steps"][2]["status"] == "identical"


def test_numeric_tolerance_does_not_mask_integer_or_boolean_differences():
    assert close({"accuracy": 0.75}, {"accuracy": 0.751}, 0.01)
    assert not close(0.75, 0.751, 0.0001)
    assert not close(1, 2, 10)
    assert not close(1, True, 10)
