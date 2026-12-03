# 60-second recording script

Before recording, activate the environment, start Ollama and send a warm-up request by running a practice capture. Keep the generated HTML report open on the first recorded replay and another tab on its first live replay. If inference takes longer than the segment allows, cut the wait and show the real output.

| Time | On screen | Say |
| --- | --- | --- |
| 0–10 s | README and terminal | “A final score doesn’t tell me which model decisions, data or tool outputs produced it.” |
| 10–25 s | `runledger run demo-live.jsonl --temperature 0.7`, then `runledger verify demo-live.jsonl` | “Each model proposal and tool result goes into a hash-chained log. This experiment tries five random forests on a fixed validation split.” |
| 25–45 s | `runledger replay results/run-1.jsonl --output screen-recorded.json`, then the recorded report | “Recorded replay reuses the model’s replies and actually refits the forests. Seventeen steps matched here. The note ID changed because it comes from OS entropy.” |
| 45–60 s | Show `runledger replay results/run-1.jsonl --mode live --output screen-live.json` and expand the first changed proposal in the generated live report | “With live sampling, even the first proposal can change. Later prompts include earlier trial scores, so one change can carry downstream. This measures one experiment on one machine.” |

Pick unused output names for retakes. The trace should show 49 entries when the capture completes, and the verifier should print its SHA-256 head. Use the bundled measured report to show drift if the on-camera run takes longer.
