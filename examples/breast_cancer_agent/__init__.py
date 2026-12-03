"""Five random-forest trials on the Wisconsin diagnostic dataset."""

import json
import secrets
from importlib.resources import files
from io import BytesIO
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split
from threadpoolctl import threadpool_limits

from runledger.env import seed_all, snapshot
from runledger.ledger import canonical, sha256
from runledger.llm import propose

EXPERIMENT = "wisconsin-random-forest-v1"
SYSTEM = (
    'Propose one random forest variant. Return only a JSON object with integer keys '
    'n_estimators (8 to 64) and max_depth (2 to 12). Pick a pair absent from the trial history. '
    'Vary depth and number of trees to explore validation accuracy.'
)


class Variant(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    n_estimators: int = Field(ge=8, le=64)
    max_depth: int = Field(ge=2, le=12)


def run(ledger, client, config, dataset=None):
    with threadpool_limits(limits=1):
        return experiment(ledger, client, config, dataset)


def experiment(ledger, client, config, dataset):
    seed = config["seed"]
    ledger.append("run_start", config)
    ledger.append("env_snapshot", snapshot())
    seed_all(ledger, seed)

    @ledger.tool("load_data")
    def load_data():
        source = (Path(dataset) if dataset else
                  files("sklearn.datasets.data").joinpath("breast_cancer.csv"))
        raw = source.read_bytes()
        digest = sha256(raw)
        ledger.append("data_hash", {"step": "load_data", "sha256": digest})
        frame = pd.read_csv(BytesIO(raw), skiprows=1, header=None)
        features, labels = frame.iloc[:, :-1], frame.iloc[:, -1]
        split = train_test_split(features, labels, test_size=0.25, random_state=seed,
                                 stratify=labels)
        data.update(zip(("train_x", "val_x", "train_y", "val_y"), split))
        return {"sha256": digest, "rows": len(frame), "features": features.shape[1],
                "validation_rows": len(data["val_y"])}

    data = {}
    load_data()
    history = []
    for trial in range(1, 6):
        step = f"trial/{trial}"
        request = {
            "provider": config["provider"], "model": config["model"],
            "temperature": config["temperature"],
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": canonical({
                             "trial": trial, "of": 5, "history": history,
                             "dataset": "Wisconsin diagnostic breast cancer"
                         }).decode()}],
        }
        if config["provider"] == "ollama":
            schema = Variant.model_json_schema()
            used = {row["params"]["max_depth"] for row in history}
            schema["properties"]["max_depth"]["enum"] = [
                depth for depth in range(2, 13) if depth not in used
            ]
            request.pop("response_format")
            request.pop("temperature")
            request.update(format=schema, stream=False, options={
                "temperature": config["temperature"], "num_predict": 80, "num_ctx": 1024,
                "num_gpu": 0, "num_thread": 4,
            })
            if config.get("llm_seed") is not None:
                request["options"]["seed"] = config["llm_seed"]
        else:
            request["max_completion_tokens"] = 100
            if config["provider"] == "openai":
                request["store"] = False
            if config.get("llm_seed") is not None:
                request["seed"] = config["llm_seed"]
        variant = Variant.model_validate_json(
            propose(ledger, client, f"{step}/propose", request)
        ).model_dump()

        @ledger.tool(f"{step}/train_model")
        def train_model(params):
            nonlocal model
            model = RandomForestClassifier(**params, random_state=seed, n_jobs=1)
            model.fit(data["train_x"], data["train_y"])
            trees = [{name: getattr(tree.tree_, name).tolist() for name in
                      ("children_left", "children_right", "feature", "threshold", "value")}
                     for tree in model.estimators_]
            return {"params": params, "trees_sha256": sha256(canonical(trees))}

        @ledger.tool(f"{step}/evaluate")
        def evaluate(model_sha256):
            predictions = model.predict(data["val_x"])
            return {"accuracy": float(accuracy_score(data["val_y"], predictions)),
                    "predictions": predictions.tolist()}

        model = None
        trained = train_model(params=variant)
        # The evaluation input identifies the in-memory model without serializing it.
        scores = evaluate(model_sha256=trained["trees_sha256"])
        history.append({"trial": trial, "params": variant, "accuracy": scores["accuracy"]})

    @ledger.tool("select_best")
    def select_best(trials):
        return max(trials, key=lambda row: row["accuracy"])

    @ledger.tool("write_note", unseeded=True)
    def write_note(best):
        return {"best": best, "note_id": secrets.token_hex(16)}

    best = select_best(trials=history)
    write_note(best=best)
    ledger.append("run_end", {"best": best})
    return best
