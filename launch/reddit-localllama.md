# r/LocalLLaMA post

Title: I measured context compaction retention on 5 real fixtures — single scans are misleading

Body:

Sharing a small bench I built for context compaction in agent scaffolds: https://<link>

It splits scoring into (1) verbatim retention of gold evidence phrases and (2) gold-fact answer score, and records three denominators (material chars / compressed chars / request prompt tokens).

Numbers (5 de-identified fixtures, ~8–13k chars, single machine):

- One-shot at ~35% material budget: edge 0.5667, keyword 0.7633, LLM chunk summary 0.7033, production compaction-prompt replica 0.4167 retention.
- With the real pipeline and a live task: 0.6933 retention first run (0.8667 on the 4 cases actually compressed), 0.8333 answer facts.
- 4 runs: run means 0.6933 / 0.7333 / 0.6667 / 0.6. One code fixture 1.0 → 0.3333 across repeats. Quote repetitions, not a single scan.
- Pruner is a separate loss layer: c2 single feed → prunes 2, retention 0.4; split feeding → prunes 0, retention 0.8.
- Defaults (1M window, thresholdRatio 0.8) → 800k-token threshold; override to trigger.

Caveats: tiny n, one workspace, model-snapshot confound in the one-shot arms, lexical matching only. Directional only.

Repo (MIT code, CC BY 4.0 data): https://<link> — `python3 bench.py --selftest`, `python3 verify.py --selftest` (19 checks). Feedback and other-scaffold results welcome.
