# compaction-retention-bench

Repo: <https://github.com/aidless/compaction-retention-bench>

> **Sibling repo:** [aidless/context-retention-bench](https://github.com/aidless/context-retention-bench)
> is a second, independently built write-up of the same 5-fixture experiment (the same 25 one-shot
> cells). It covers the one-shot arms only; this repo adds the production split-feed runs, the
> pruner ablation, repeatability runs, `verify.py` checks and the live showcase page.

A small, reproducible practitioner bench for **context compaction in LLM agent scaffolds**.
It scores two things separately on the same fixtures:

1. **Evidence retention**: did the exact evidence phrases survive the compression, verbatim?
2. **Answer score**: with only the compressed context, can the model still answer from the gold facts?

Cost is recorded at three denominators: material chars → compressed material chars → request prompt tokens.

> This is a working practitioner bench, not a vendor leaderboard: 5 sanitized fixtures drawn from
> real agent sessions, run on one machine. Treat the numbers as directional — small n, known
> confounds — and read **Limitations** before quoting them.

![Demo: bench list, selftest, verify](docs/demo.gif)

![Results chart](docs/results.png)

## Results (built 2026-12-16, 5 fixtures)

`python3 report.py` rebuilds [RESULTS.md](RESULTS.md) from the curated JSONL; `python3 verify.py --selftest`
recomputes and asserts every number quoted here (19 checks). A longer write-up is in
[docs/ARTICLE.md](docs/ARTICLE.md) (English) and [docs/ARTICLE.zh-CN.md](docs/ARTICLE.zh-CN.md).
A static showcase page lives in `site/index.html`; `.github/workflows/pages.yml` deploys `site/` to GitHub Pages.

### One-shot arms at the same ~35% material budget

| arm | n | retention | answer (lexical) | answer (judge) | ctx ratio | prompt tokens | wall ms |
|---|---|---|---|---|---|---|---|
| full | 5 | 1.0 | 0.9333 | 1.0 | 1.0 | 2669.2 | 7098.4 |
| edge | 5 | 0.5667 | 0.4667 | 0.5667 | 0.3551 | 1011.2 | 5619.8 |
| keyword | 5 | 0.7633 | 0.5833 | 0.65 | 0.2473 | 749.4 | 7449.8 |
| summary | 5 | 0.7033 | 0.7 | 0.7667 | 0.2925 | 933.8 | 161886.8 |
| dsh (prompt replica) | 5 | 0.4167 | 0.3333 | 0.3333 | 0.3499 | 1070 | 94691.4 |

### Real production pipeline (split-feed, task context present)

| run | n | summary retention | summary facts | answer retention | answer facts |
|---|---|---|---|---|---|
| split-1 | 5 | 0.6933 | 0.7333 | 0.4533 | 0.8333 |
| split-r3 r1 | 5 | 0.7333 | 0.7333 | 0.6167 | 0.9333 |
| split-r3 r2 | 4 | 0.6667 | 0.6667 | 0.5708 | 0.8542 |
| split-r3 r3 | 5 | 0.6 | 0.7333 | 0.4433 | 0.8667 |

Mean of the 4 run means: **0.6733**, range **0.6–0.7333**.
The first split-1 scan had retention 0.6933 on all 5 cases, or **0.8667** on the 4 cases where the
material was actually compressed (c5 was not compressed; its retention is 0).

**Findings worth quoting**

- The prompt-replica arm (0.4167, no task context) is a **lower bound**, not the production value.
  Hooking the real pipeline raised retention to 0.6933 / 0.8667 on the same gold set.
- Run-to-run variance is real: c1_code was 1.0, 1.0, 0.3333 across the three split-r3 repeats.
  Don't quote a single scan.
- The pruner is a separate loss layer before summarization. On c2_prose, feeding the same material
  as one 3-part batch vs. one whole piece: retention 0.8 → 0.4 (prunes 0 → 2; single-shot run).
- With a 1M-token context window and default `thresholdRatio 0.8`, the compaction threshold is
  800,000 tokens — compaction almost never fires for these 2–14k-char fixtures unless you override
  the trigger (we used `thresholdRatio 0.032`, `headroomTokens 1000`, `retainRatio 0.004`).

## Quick start

```bash
python3 bench.py --selftest          # scoring/compressor sanity checks, no network
python3 bench.py --list              # cases, sizes, gold counts
python3 bench.py --run --arms full,edge,keyword   # needs an OpenAI-compatible endpoint

python3 verify.py --selftest         # recompute every quoted number from results/
python3 report.py                    # rebuild RESULTS.md
```

`bench.py --run` uses environment variables (no keys in repo):

| variable | default | meaning |
|---|---|---|
| `COMPACTION_GATEWAY` | `http://127.0.0.1:3425/v1/chat/completions` | OpenAI-compatible `/chat/completions` URL |
| `COMPACTION_MODEL` | `opendesign/deepseek-v4.1-flash-1214` | answer + judge model |
| `COMPACTION_SUMMARY_MODEL` | `opencode-go/deepseek-v4.1-flash` | summary / prompt-replica arm model |
| `OPENAI_API_KEY` | unset | optional Bearer token |

The shipped numbers were produced with those two model IDs; any results you produce with other
models are yours to report. Known confound: the answer/judge arm and the summary/dsh arm used
different model snapshots in the original run.

## Fixtures

| id | material | gold facts / evidence |
|---|---|---|
| c1_code | sanitized local Python script (~9.2k chars) | 3 / 3 |
| c2_prose | sanitized 2026-12-14 AI news digest excerpt (~8.6k chars) | 4 / 5 |
| c3_config | sanitized YAML config fixture (provider names changed; ~13k chars) | 3 / 3 |
| c4_json | public GitHub Releases JSON (anthropics/claude-code) | 3 / 3 |
| c5_log | pytest failure log generated from a fixture | 3 / 4 |

Each case is `material.txt` + `task.md` + `gold.json` (`facts[].must` tokens and `evidence[]` verbatim
phrases). `manifest.json` records sanitized source notes and sha256 prefixes.

## Repository layout

```
bench.py            one-shot arms + scoring + selftest
report.py           rebuild RESULTS.md from results/
verify.py           recompute & assert every headline number (--selftest)
live_probe.py       example adapter: run a real compaction pipeline and score its summary events
cases/              5 fixtures (material, task, gold)
results/            curated, de-identified JSONL used by report/verify
RESULTS.md          generated tables (do not hand-edit)
docs/ARTICLE.md / ARTICLE.zh-CN.md   long-form write-up (English / Chinese)
docs/results.png, demo.gif           generated by make_chart.py / make_demo_gif.py
launch/                             X / HN / Reddit / Douyin copy
site/                               static GitHub Pages showcase (index.html + assets)
```

## Production probe (optional)

`live_probe.py` shows the method used for the production numbers: split the material into ~3.8k-char
parts, ask a headless agent session to read them with a real task, then pull `compaction/summary`
events from the session log and score the last summary with the same gold set. It needs a `dsh`-like
CLI and configurable paths:

```bash
export CRB_WORKDIR=/path/to/work
export CRB_SESSIONS_DIR=~/.dsh/sessions/--your-workspace--
python3 live_probe.py --cases all --out runs/live-$(date +%Y%m%dT%H%M%S).jsonl
```

Session ids, raw summaries and full answers were stripped from the shipped results; only per-run
scores, compaction/prune counts and walls remain.

## Limitations

- 5 fixtures, mostly short (1.7k–13k chars), selected from one person's real workspace; not a
  representative workload.
- Small n and high variance (see c1 spread); no paired confidence intervals.
- The summary arm and the answer/judge arm used different model snapshots in the original bench run.
- The production probe is scaffold-specific; "DSH" here is one harness's compaction pipeline.
- Verbatim evidence retention is lexical; paraphrase-level retention is not measured.

## Related work

- [CompAct-Bench](https://arxiv.org/abs/2611.25673) — an academic benchmark for working-context
  compaction in long-horizon agent tasks; a leaderboard is at
  [compaction-eval.github.io/CompAct-Bench](https://compaction-eval.github.io/CompAct-Bench/).
- `arXiv:2612.22551` — protocol reference for separating gold-evidence retention from answer score
  and recording three denominators (cited in the original bench docstrings).
- `arXiv:2610.31778` — context compaction and task performance study.

This repo is a practitioner complement — small, self-serve, production-path oriented — not a
replacement for those benchmarks.

## Contributing

Open an issue with your agent adapter's numbers using the same 5 fixtures and the run schema in
`results/live_runs.jsonl` (one JSON object per case/run). Results from other scaffolds (Claude Code,
Codex, OpenCode, custom harnesses) are welcome; please include the model id, compaction trigger
overrides and repetition count.

## Related follow-up (internal extended line, not reproduced here)

Short outward-facing summary: [`docs/REPLICATION-LESSONS.md`](docs/REPLICATION-LESSONS.md)
(what happened across the three pre-registered batches and what was retracted);
follow-up thread copy: [`launch/x-thread-followup.md`](launch/x-thread-followup.md).
Claim-indexed reporting one-page spec and worked example: [`docs/CLAIM-INDEX-SPEC.md`](docs/CLAIM-INDEX-SPEC.md), [`docs/claims.compaction-followup.json`](docs/claims.compaction-followup.json).

A larger internal evaluation line on 50 cases and a decision/constraint type-strengthening
pool (40 cases over five rounds) reports 95% cluster-bootstrap CIs. On the 40-case pool,
`summary2` (five-round merge) vs `edge` on decision-type evidence is **+0.167 [0.012, 0.323]**
(passes), vs `keyword` **+0.108 [−0.045, 0.264]** (does not pass). The pre-registered
primary criterion is therefore not met: the claim that `summary2` is consistently better
than keyword selection on decision-type evidence is retracted. (An earlier 32-case pool
had passed narrowly with +0.190 [0.017, 0.356]; the fifth round was adverse for `summary2`,
overall retention 0.150 vs 0.425 edge / 0.475 keyword.) Those numbers come from separate
fixtures (`evals/compaction-retention`) and are **not** asserted by this repo's `verify.py`;
the 5-fixture numbers above and their checks are unchanged.

A sensitivity follow-up showed the 40-case decision-retention result is not stable to
leaving out whole batches or single cases, while the `answer_score` (final-answer lexical
fact match) advantage survived every leave-one-batch-out check (lower bounds ≥ +0.090 vs
edge and ≥ +0.132 vs keyword, n=40). A fresh 8-case batch (t41–t48, selected by a fixed
rule and pre-registered on 2026-12-19 before collection) then confirmed `answer_score`:
`summary2` vs edge **+0.264 [+0.153, +0.375]** and vs keyword **+0.194 [+0.056, +0.319]**
(paired 95% cluster-bootstrap CIs, n=8; both lower bounds > 0). In that fresh batch
verbatim retention differences were not significant (+0.100 [−0.092, 0.300] vs edge;
+0.050 [−0.117, 0.208] vs keyword).

An independent second fresh 8-case batch (t49–t56, pre-registered before collection) did
**not** replicate: `summary2` vs edge **+0.056 [−0.028, +0.139]**, vs keyword
**+0.028 [−0.028, +0.097]** (n=8; both CIs include 0). During collection the answer model
returned HTTP 402 (`insufficient_balance`), so a pre-registered amendment reran t55–t56
(24 cells) via a ModelScope route serving the same DeepSeek-V4.1-Flash-1214 checkpoint,
while t49–t54 stayed on the original route; the pre-specified opendesign-only sensitivity
(t49–t54, n=6) also did not pass (+0.056 [−0.019, +0.148] vs edge; +0.019 [0.000, +0.056]
vs keyword). Pooling both 8-case batches (16 cases, exploratory) still gives
**+0.160 [+0.076, +0.243]** vs edge and **+0.111 [+0.028, +0.201]** vs keyword, but that
is driven by the first batch. The claim that the answer-score advantage generalizes is
therefore retracted; the first batch's result stands only as a single confirmation. A
read-only follow-up suggests the lexical answer score is sensitive to formatting:
stripping markdown/punctuation from both answers and must tokens raises batch-2
`summary2` vs edge from +0.056 to +0.139/+0.167 (diagnostic only; the pre-registered
criterion remains unmet), and the batch-1 vs batch-2 gap on edge is 0.208 (permutation
p=0.012). With batch-2's effect size, an 8-case third batch would have ~18% power vs
edge and ~7% vs keyword, so another small batch of the same design is not planned. A
third pre-registered batch (t57–t64) used a pre-registered format-robust scoring rule
(strip markdown/punctuation/whitespace, keep Unicode letters/digits) and, because the
original models were unavailable, an approved model-channel amendment (answer/judge:
`commandcode/deepseek/deepseek-v4.1-flash`; summary: `opencode-zen-free/deepseek-v4.1-flash-free`).
It also did not pass: robust `summary2` vs edge **+0.125 [−0.028, +0.292]**, vs keyword
**−0.056 [−0.236, +0.111]** (n=8; both CIs include 0); strict `answer_score` was
+0.125 [0.000, +0.236] / −0.014 [−0.153, +0.125]; `summary2` overall retention was 0.042
with 7 failed compression chunks. Pooling all three 8-case batches (24 cases, exploratory)
gives robust +0.208 [+0.111, +0.310] vs edge and +0.130 [+0.023, +0.241] vs keyword,
driven by the first batch; this is not a confirmatory claim. Across the three batches
the answer-score advantage of `summary2` is not confirmed (the first batch was a single
confirmation, the second did not replicate, and the pre-registered robust third batch
did not pass); no further same-design small batches are planned, and the
pre-registrations, data and documents are retained as-is. The hypothesis originated
from post-hoc inspection of the 40-case pool, and the retracted decision-retention claim
remains retracted. These numbers are **not** asserted by this repo's `verify.py`.

## License

Code: MIT. Data, fixtures and text: CC BY 4.0. See [LICENSE](LICENSE).
