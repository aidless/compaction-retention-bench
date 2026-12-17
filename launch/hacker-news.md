# Show HN / Hacker News

Title: Show HN: A practitioner bench for agent context compaction (5 fixtures, 19 checks)

Body:

I wanted a small, self-serve way to answer: when an agent compresses its context, how much of the evidence survives, and where is it lost?

`compaction-retention-bench` scores two things separately — verbatim evidence retention and gold-fact answer score — and records cost at three denominators (material → compressed material → request prompt tokens).

What I found on 5 de-identified fixtures (details and caveats in README):

- One-shot arms at a ~35% material budget: edge 0.5667, keyword 0.7633, LLM chunk summary 0.7033, a production compaction-prompt replica 0.4167 retention.
- The prompt replica (no task context) is a lower bound. Hooking the real pipeline with a task in flight gave 0.6933 retention (0.8667 on the 4 cases actually compressed), 0.8333 answer facts.
- Run-to-run variance matters: 4 runs, run means 0.6933 / 0.7333 / 0.6667 / 0.6. One code case went 1.0 → 0.3333 across repeats.
- The pruner is a separate loss layer before summarization: same prose fixture, split feeding → 0 prunes, retention 0.8; whole feeding → 2 prunes, retention 0.4.
- Under a 1M-token window with thresholdRatio 0.8, the threshold is 800,000 tokens — compaction almost never fires on small fixtures unless overridden.

Caveats: 5 small fixtures from one workspace, small n, known model-snapshot confound in the one-shot arms, lexical retention only. This is not a vendor leaderboard. Related academic work exists (CompAct-Bench, arXiv:2611.25673) — this is a practitioner complement.

`python3 bench.py --selftest` runs offline; `python3 verify.py --selftest` recomputes the quoted numbers from the shipped results. Happy to take results from other scaffolds via the issue template.

Repo: <link>
