# What three pre-registered follow-up batches taught us about a "summary wins" claim

> Companion to the 5-fixture practitioner bench (`README.md`). This page is the short
> outward-facing version of an internal extended line (`evals/compaction-retention`,
> 50 cases + a 40-case type-strengthened pool + three fresh 8-case answer-score batches).
> Numbers here are **not** asserted by this repo's `verify.py`; they are recomputed by the
> internal scripts named in the full record.

## The claim we wanted to make

After an internal 50-case evaluation, a five-round type-strengthened pool (40 cases, 8 new
cases per round, all pre-registered) suggested that a five-round merged summary (`summary2`)
might beat edge/keyword selection on **decision-type** evidence retention. Round 4 even
narrowly passed its cumulative criterion (+0.190 [0.017, 0.356] vs keyword, n=32).

Round 5 was adverse (`summary2` overall retention 0.150 vs edge 0.425 / keyword 0.475).
On the full 40-case pool the pre-registered primary criterion was **not met**:

| comparison (decision-type verbatim retention, 40-case pool) | Δ | 95% CI | pass? |
|---|---:|---|---|
| summary2 − edge | +0.167 | [0.012, 0.323] | yes |
| summary2 − keyword | +0.108 | [−0.045, 0.264] | **no** |

→ claim retracted: *summary2 is not consistently better than keyword selection on
decision-type evidence*.

A leave-one-batch-out / leave-one-case sensitivity check made this worse: −keyword passed
in 0/40 leave-one-case checks; −edge passed in 24/40. The one thing that survived every
leave-one-batch-out check was the **lexical answer score** (final-answer fact match):
lower bounds ≥ +0.090 vs edge and ≥ +0.132 vs keyword (n=40).

## Then we tested that, on fresh pre-registered batches

Each batch: 8 brand-new cases selected by a fixed objective rule, 4 arms (full / edge /
keyword / summary2), 3 repeats = 96 cells, primary criterion = paired 95% cluster-bootstrap
lower bound > 0 on both comparisons.

| batch | scoring rule | summary2 − edge | summary2 − keyword | verdict |
|---|---|---:|---:|---|
| t41–t48 | lexical answer score | **+0.264 [0.153, 0.375]** | **+0.194 [0.056, 0.319]** | confirmed (one batch) |
| t49–t56 | lexical answer score | +0.056 [−0.028, 0.139] | +0.028 [−0.028, 0.097] | **not replicated** |
| t57–t64 | format-robust score | +0.125 [−0.028, 0.292] | −0.056 [−0.236, 0.111] | **not replicated** |

Pooling all three batches (24 cases, exploratory) is still positive
(+0.208 [+0.111, +0.310] vs edge; +0.130 [+0.023, +0.241] vs keyword) but driven by the
first batch, and is **not** a confirmatory claim. Two known caveats make pooling weak on
its own: batch 3 used a pre-registered but **amended model channel** (different provider
from batches 1–2) and its summary route was weak (overall retention 0.042, 7 failed
compression chunks).

## What this means

1. **One pre-registered pass is a data point, not a law.** Batch 1's +0.264/+0.194 was
   pre-registered and passed cleanly; it still failed to replicate twice. Do not quote the
   first confirmation alone.
2. **A post-hoc scoring change does not rescue a claim.** After seeing batch 2, stripping
   markdown/punctuation raised the difference from +0.056 to +0.139/+0.167 — diagnostic
   only. The frozen criterion was not met. The format-robust rule was then frozen and
   pre-registered for batch 3, which also did not pass.
3. **Power was the tell.** A permutation check showed the batch-1 vs batch-2 gap on edge
   was 0.208 (p=0.012). With batch-2's effect size, a same-design 8-case batch had only
   ~18% power vs edge and ~7% vs keyword — which is why we did not schedule another 8-case
   batch.
4. **The one robust finding is the boring one: compaction is lossy.** 50-case offline
   four-arm: retention full 1.000 / summary 0.632 / keyword 0.561 / edge 0.413. In a real
   production pipeline (50 cases, r1): summary2 retention 0.684 [0.572, 0.789] vs official
   0.450 [0.337, 0.559], paired Δ **+0.207 [0.062, 0.337]**; but final-answer fact score
   Δ **+0.020 [−0.063, 0.100]** — no significant gain.

## What we would need before claiming it again

- a larger sample (power first, not another n=8 batch), and matched model/route conditions;
- a task-state-level metric rather than lexical phrase retention (see external work:
  CompAct-Bench arXiv:2611.25673 state distortion; Compact-Bench arXiv:2610.31710 recurring
  details; "Benchmarks Are Surprisingly Compaction-Friendly" arXiv:2610.31778 constraint loss);
- a pre-registration that fixes the pooling rule and the scoring rule before collection.

## References in this repo

- `README.md` → "Related follow-up" (full numbers and links to internal prereg files)
- `launch/x-thread-followup.md` (Chinese + English thread for this follow-up)
- 5-fixture bench: `README.md`, `RESULTS.md`, `verify.py --selftest`
