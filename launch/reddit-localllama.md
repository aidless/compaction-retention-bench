# r/LocalLLaMA post

**Title:** Context compaction retained 0.69 of gold evidence in a real pipeline — and single scans are misleading

**Body:**

I built a small bench for context compaction in agent scaffolds: https://https://github.com/aidless/compaction-retention-bench

It separates verbatim evidence retention from gold-fact answer score and records three denominators (material chars / compressed chars / request prompt tokens). Repo has 5 sanitized fixtures, curated results, and a `verify.py --selftest` (19 checks).

What I measured (5 fixtures, ~8–13k chars, one machine):

- One-shot at ~35% material budget: head+tail 0.5667, keyword lines 0.7633, LLM chunk summary 0.7033, production compaction-prompt replica 0.4167.
- Real pipeline with a live task: 0.6933 retention on the first run (0.8667 on the 4 fixtures actually compressed), 0.8333 answer facts.
- 4 runs: run means 0.6933 / 0.7333 / 0.6667 / 0.6. One code fixture dropped 1.0 → 0.3333 across repeats.
- Pruner is a separate loss layer: c2 single feed → 2 prunes, retention 0.4; split feeding → 0 prunes, retention 0.8.
- Defaults (1M window, thresholdRatio 0.8) → 800k-token threshold; override to trigger.

Caveats: tiny n, one workspace, model-snapshot confound in the one-shot arms, lexical matching only. Directional, not a leaderboard.

Repo (MIT code, CC BY 4.0 data): https://https://github.com/aidless/compaction-retention-bench — `python3 bench.py --selftest`, `python3 verify.py --selftest`. Results from other scaffolds welcome via the issue template.
