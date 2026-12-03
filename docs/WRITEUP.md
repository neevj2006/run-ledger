# What replay tells me about an agent run

Long agent runs leave behind a mixture of prompts, tool outputs and changing runtime state. A final metric gives me little evidence about which decision or input changed between two runs. To diagnose a mismatch, I need to replay the decisions and observe the tools again under recorded conditions.

I built Run Ledger around five random forest trials on scikit-learn’s bundled Wisconsin diagnostic dataset. A local Qwen model served by Ollama proposes tree count and depth, then sees previous trial scores before its next proposal. A fixed, stratified validation split lets the program rank the trials. Every proposal, tool invocation and tool result becomes a JSONL entry linked to the previous hash. The capture includes package versions, seeds, original dataset bytes by digest and learned tree structure by digest. A replay either serves saved model responses or requests fresh ones. Both paths refit models and compare their steps by trial and operation.

| Run | Seed | Mode | Identical | Numerically close | Different | Missing |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | 42 | recorded | 17 | 0 | 1 | 0 |
| 1 | 42 | live | 3 | 0 | 15 | 0 |
| 2 | 43 | recorded | 17 | 0 | 1 | 0 |
| 2 | 43 | live | 1 | 0 | 17 | 0 |
| 3 | 44 | recorded | 17 | 0 | 1 | 0 |
| 3 | 44 | live | 3 | 0 | 15 | 0 |

Across three recorded replays, all 15 proposals and all 36 seeded or deterministic tool steps matched. The three note IDs differed because that step deliberately draws from OS entropy. The checker also detects a dataset-byte change in a test that adds a blank line while leaving parsed records intact. In all three live runs, the first prompt stayed the same and the model selected different initial hyperparameters. In run 2, for instance, the first depth moved from 5 to 6 with 40 trees in both cases. Later requests contain the evolving trial history, so the live difference counts span the entire trajectory. The experiment leaves model sampling enabled at temperature 0.7 and does not measure serving nondeterminism independently. Neither comparison mode detected a dependency, dataset or thread-pool change in the measured runs.

This is one experiment on one machine. Equal seeds and version strings cannot guarantee equal floating-point behavior across library builds or hardware. Hosted model updates and external APIs can also change behavior beyond the logger’s control. The integrity check covers a hash chain whose head can be saved separately. The study measures replay behavior and gives no estimate of out-of-sample model performance. I built the project independently and have no access to Qualia’s internals.

For longer runs, I would attach a content-addressed checkpoint to each expensive trial, store the execution image and data together, and publish the chain head to an independent location. That would let a reviewer replay from the first divergent decision without rerunning every completed trial.
