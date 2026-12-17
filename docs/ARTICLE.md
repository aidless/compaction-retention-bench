# I checked what an agent's context compaction actually loses: 42% for a prompt replica, 69% with the real pipeline

> Data and code: `compaction-retention-bench` (5 sanitized fixtures, 2026-12-16). Every number below is
> asserted by `python3 verify.py --selftest` (19 checks).

## Why measure this

Long-running agents have to compress their context: when the conversation gets too long, earlier turns
are folded into a handoff summary and the agent keeps going. That is lossy by design. The question is
how much is lost, and where.

Academic benchmarks are starting to appear (for example
[CompAct-Bench, arXiv:2611.25673](https://arxiv.org/abs/2611.25673), November 2026). The practical
question is plainer: on the same material, how does a one-shot replay of a production compaction
prompt compare with hooking the real pipeline? And do repeated runs even agree?

I built 5 sanitized fixtures (a Python script, an AI news digest excerpt, a YAML config, a GitHub
Releases JSON, and a pytest failure log). Each has gold evidence phrases and gold facts, scored
separately:

- **Retention**: how many gold evidence phrases survive verbatim in the compressed context.
- **Answer score**: given only the compressed context, how many gold facts the model still answers.

## Five findings

**1) One-shot arms: edge 0.5667, keyword 0.7633, LLM summary 0.7033, production-prompt replica 0.4167.**
No compressor is lossless at the same ~35% material budget. The full (uncompressed) arm scores 1.0
retention and 0.9333 lexical answer score.

**2) 0.4167 is a lower bound, not the production value.**
Feeding the same gold set through the real compaction pipeline (split feeding, a live task in
context), the first run scored **0.6933** summary retention, **0.7333** summary facts, **0.8333**
answer facts. On the 4 fixtures that were actually compressed (c5 was not), retention was **0.8667**
and facts **0.9167**. The difference is whether the model knows which numbers matter.

**3) Single scans lie.**
Four runs on the same 5 fixtures gave run means 0.6933, 0.7333, 0.6667, 0.6 — mean of means
**0.6733**, range **0.6–0.7333**. One code fixture dropped from 1.0 to 0.3333 across repeats. Any
"87% retention" quoted from one scan, without repetitions or trigger settings, should not be trusted.

**4) The pruner is a separate loss layer before summarization.**
On the same prose fixture: feeding it in 3 parts (each under the 8,192-char pruning threshold) gave
0 prunes and retention **0.8**; feeding it whole gave 2 prunes and retention **0.4**. The loss you
blame on the summary may have happened earlier, when tool output was truncated.

**5) Under defaults, compaction almost never fires.**
A 1M-token window with default `thresholdRatio 0.8` puts the threshold at 800,000 tokens. Fixtures
this size (2–14k chars) never trigger it; we had to override (`thresholdRatio 0.032`,
`headroomTokens 1000`, `retainRatio 0.004`) to observe real compaction. If you are testing "1M
context" products, first check when they actually compact.

## Limitations (up front)

- 5 fixtures, mostly 1.7k–13k chars, from one person's workspace; not a representative workload.
- Small n, high variance, no paired confidence intervals.
- In the original one-shot bench the summary arm and the answer/judge arm used different model
  snapshots (known confound).
- The production probe is scaffold-specific (DSH's compaction pipeline).
- Retention is lexical only; paraphrase-level retention is not measured.

## How to use it

- `python3 bench.py --selftest`: offline sanity checks for compressors and scoring.
- Adapt your own scaffold on the same 5 fixtures and open an issue with the schema from
  `results/live_runs.jsonl`.
- Or take one rule away: **when you report compaction retention, report repetitions and trigger
  settings too. A single scan is not a result.**

Repo: `compaction-retention-bench` (code MIT, data and text CC BY 4.0).

---

Launch copy: `launch/x-thread.md`, `launch/hacker-news.md`, `launch/reddit-localllama.md`,
`launch/douyin-script.md` (Chinese video).
