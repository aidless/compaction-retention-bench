# Show HN

**Title:** Show HN: A small practitioner bench for agent context compaction

**Body:**

When an agent compacts its context, how much of the evidence survives — and where does it get lost?

`compaction-retention-bench` scores two things separately (verbatim evidence retention, gold-fact answer score) and records cost at three denominators (material → compressed material → request prompt tokens). It ships with 5 sanitized fixtures, curated results, and a `verify.py --selftest` that recomputes every quoted number (19 checks).

Numbers from 5 small fixtures, one machine:

- One-shot at a ~35% material budget: head+tail 0.5667, keyword lines 0.7633, LLM chunk summary 0.7033, production compaction-prompt replica 0.4167 retention.
- The replica has no task context, so it is a lower bound. Hooking the real pipeline gave 0.6933 retention (0.8667 on the 4 fixtures actually compressed) and 0.8333 answer facts.
- Four runs gave run means 0.6933 / 0.7333 / 0.6667 / 0.6. One code fixture went 1.0 → 0.3333 across repeats — quote repetitions, not single scans.
- The pruner is a separate loss layer before summarization: same prose fixture, split feeding → 0 prunes, retention 0.8; whole feeding → 2 prunes, retention 0.4.
- With a 1M-token window and default thresholdRatio 0.8, the threshold is 800,000 tokens; compaction barely fires on small fixtures unless overridden.

Caveats: 5 fixtures (1.7k–13k chars) from one workspace, small n, known model-snapshot confound in the one-shot arms, lexical retention only. This is not a vendor leaderboard. Related academic work exists (CompAct-Bench, arXiv:2611.25673); this is a practitioner complement.

`python3 bench.py --selftest` runs offline. Issues with results from other scaffolds are welcome.

Repo: https://github.com/aidless/compaction-retention-bench
