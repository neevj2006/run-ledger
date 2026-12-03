# Run Ledger

Run Ledger is a Python library and CLI that records and replays a five-trial experiment driven by a language model.

Long agent runs combine model decisions, tool executions, data and runtime state. A final score leaves out the decisions and inputs that produced it. Replaying the steps and comparing their outputs helps locate the first observable divergence.

## Quick start

From the checkout root, use these PowerShell commands with [uv](https://docs.astral.sh/uv/):

```powershell
uv venv --python 3.11 --seed
uv pip install -e '.[test]'
.venv/Scripts/runledger verify results/run-1.jsonl
.venv/Scripts/runledger replay results/run-1.jsonl --output demo.json
.venv/Scripts/runledger report demo.json --output demo.html
```

Verification prints the entry count and chain head. On the measured machine, replay printed 17 identical steps and one difference at `write_note`. Open `demo.html` in a browser for step details. Each replay creates a JSON summary and a sibling JSONL trace. Choose new filenames for subsequent attempts. On macOS or Linux, use `.venv/bin/runledger`. Run tests with `.venv/Scripts/python -m pytest -q`.

The bundled trace contains responses from a real local Ollama run. Recorded replay needs neither Ollama nor an API key. The dataset is the Wisconsin diagnostic breast cancer CSV bundled with scikit-learn. The agent proposes two random forest hyperparameters per trial and sees earlier validation scores. Selection uses the highest score on a shared validation split, with ties going to the earliest trial. Those scores support trial selection and are unsuitable as estimates of final generalization. [Dataset documentation](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_breast_cancer.html)

## Live run

With Ollama running locally and `qwen2.5:1.5b-instruct-q4_K_M` installed, activate the Python environment and run:

```powershell
.venv/Scripts/Activate.ps1
runledger run live.jsonl --temperature 0.7
runledger replay live.jsonl --mode live --output live-diff.json
python examples/breast_cancer_agent/run_matrix.py new-results
```

The matrix script runs three new experiments at classifier seeds 42, 43 and 44, replays each in both modes, and writes a Markdown table and a self-contained HTML report. For the optional OpenAI adapter, set `OPENAI_API_KEY` in your shell and use `runledger run openai.jsonl --provider openai`. The adapter sends the demo prompt and validation history to OpenAI. The bundled study used localhost only. [Ollama chat API](https://docs.ollama.com/api/chat) · [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)

## Ledger format

Each line is a UTF-8 JSON object with a zero-based `index`, UTC `timestamp`, `event_type`, object `payload`, `prev_hash` and `entry_hash`. The initial previous hash is 64 ASCII zeroes. The hash is SHA-256 of the ASCII previous hash followed by the canonical UTF-8 JSON of the entry without `entry_hash`. Canonical JSON here uses Python’s sorted keys, compact separators, unescaped Unicode and finite numbers. Each serialized entry ends with one LF. The writer exclusively creates the file and flushes each line.

The trace includes run markers, Python and estimator seeds, environment and dependency fingerprints, trial prompts and full API responses, dataset-byte hashes, tool calls and results, and result hashes. `verify` checks the chain and reports whether the completion marker is present. A chain head saved independently can anchor later comparisons.

## Replay and results

Recorded mode reuses the original response for each proposal while all tools re-execute. Live mode calls the original provider again and follows the resulting trajectory. The report aligns logical step IDs, compares tool arguments and outputs, and compares LLM requests, reported model names and assistant messages. Transport fields such as API timings stay in the trace and are excluded from step equality. Float comparison uses absolute tolerance (default `1e-9`). Integers, strings, predictions and digests require exact equality.

[Generated table](results/TABLE.md) · [Interactive HTML report](results/report.html) · [One-page write-up](docs/WRITEUP.md) · [Recording script](docs/DEMO_SCRIPT.md)

| Run | Seed | Mode | Identical | Numerically close | Different | Missing |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | 42 | recorded | 17 | 0 | 1 | 0 |
| 1 | 42 | live | 3 | 0 | 15 | 0 |
| 2 | 43 | recorded | 17 | 0 | 1 | 0 |
| 2 | 43 | live | 1 | 0 | 17 | 0 |
| 3 | 44 | recorded | 17 | 0 | 1 | 0 |
| 3 | 44 | live | 3 | 0 | 15 | 0 |

## Limitations

- The measurements cover one small experiment on one machine. Seeds and package versions cannot guarantee bit-exact behavior across hardware or library builds.
- The logger records external model behavior. Repeating the request leaves sampling and serving behavior in the provider’s hands. The measured runs used a local model.
- Full prompts and responses are plain text. The trace contains metrics and model fingerprints. Replay still requires the experiment code, dependencies and dataset bytes. Save those separately for long-term recovery.
- Anyone who can replace the entire file can rebuild its hash chain. Protect an independently stored head if you need an integrity anchor.
- This project is independent of Quadrillion. I have no access to Qualia’s internals. [Quadrillion](https://quadrillion.ai/)

## Code map

| File | Role |
| --- | --- |
| `src/runledger/ledger.py` | Canonical JSON, exclusive append and hash-chain verification. |
| `src/runledger/capture.py` | Decorator implementation. Records arguments, results, result hashes and tool failures. |
| `src/runledger/env.py` | Captures runtime and thread pools. Seeds Python and NumPy and records the estimator seed. |
| `src/runledger/llm.py` | Ollama and OpenAI adapters. Captures raw responses and serves recorded responses by step ID. |
| `src/runledger/replay.py` | Verifies the original, runs a replay and sends both traces to the comparator. |
| `src/runledger/diff.py` | Aligns steps and classifies changes. Separately reports environmental differences. |
| `src/runledger/report.py` | Builds a static HTML comparison with expandable values. |
| `src/runledger/cli.py` | Defines the four CLI commands and dispatches to the library. |
| `src/runledger/__init__.py` | Identifies the library package. |
| `examples/breast_cancer_agent/__init__.py` | Loads the bundled CSV and runs five validated random forest trials. |
| `examples/breast_cancer_agent/run_matrix.py` | Runs the three-by-two experiment matrix and generates the results table. |
| `tests/test_ledger.py` | Tests payload tampering and exclusive creation. |
| `tests/test_replay.py` | Tests deterministic replay, injected entropy, changed source bytes and float comparison. |
| `pyproject.toml` | Declares Python 3.11, dependencies and the CLI entry point. |
