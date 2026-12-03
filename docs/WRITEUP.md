# What replay tells me about an agent run

A long agent run is a pile of prompts, tool outputs and runtime state. If two runs end with different metrics, the final number doesn't say which decision or input caused it. So I record the decisions, then replay them and rerun the tools under the recorded conditions.

I built Run Ledger around five random forest trials on scikit-learn's bundled Wisconsin diagnostic dataset. A local Qwen model served by Ollama proposes tree count and depth, then sees the earlier trial scores before its next proposal. A fixed, stratified validation split ranks the trials. Every proposal, tool call and tool result becomes a JSONL entry linked to the previous hash. The capture also includes package versions and seeds, plus hashes of the dataset file and the fitted tree structure. A replay either serves the saved model responses or asks for fresh ones. Both paths refit the models and compare steps by trial and operation.

| Run | Seed | Mode | Identical | Numerically close | Different | Missing |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | 42 | recorded | 17 | 0 | 1 | 0 |
| 1 | 42 | live | 3 | 0 | 15 | 0 |
| 2 | 43 | recorded | 17 | 0 | 1 | 0 |
| 2 | 43 | live | 1 | 0 | 17 | 0 |
| 3 | 44 | recorded | 17 | 0 | 1 | 0 |
| 3 | 44 | live | 3 | 0 | 15 | 0 |

Across the three recorded replays, all 15 proposals and all 36 seeded or deterministic tool steps matched. The three note IDs differed because that step draws from OS entropy on purpose. The checker also caught a dataset change in a test where I added a blank line and the parsed records stayed the same.

In all three live runs, the first prompt was identical and the model still picked different starting hyperparameters. In run 2, the first depth went from 5 to 6 with 40 trees both times. Later prompts include the growing trial history, so the live difference counts cover the whole trajectory. Sampling was on at temperature 0.7, and I didn't measure serving nondeterminism separately. None of the measured runs showed a dependency, dataset or thread-pool change.

This is one experiment on one machine. Equal seeds and version strings don't guarantee equal floating-point results across library builds or hardware. The hash chain only helps if its head is saved somewhere separate.

Next I'd checkpoint each trial so replay can start at the first divergence.