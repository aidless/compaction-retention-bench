# Claim-indexed reporting: a one-page spec

> Purpose: tie every quantitative claim about an evaluation to the design that could test it,
> and to its current status. This is the "claim-indexed reporting standard" proposed in
> arXiv:2610.27610 (*Auditing the Product, Not the Recursion*), in a minimal machine-readable
> form. Worked example on this repo's compaction line: `claims.compaction-followup.json`.
Second worked example (sibling repo `aidless/eval-gate` demo verdicts, same schema):
`claims.eval-gate.json`.

## One record per claim (JSON)

```json
{
  "id": "c5",
  "claim": "one sentence, quantified, no hedging",
  "status": "confirmed | null | retracted | exploratory | descriptive",
  "design": {
    "prereg": "prereg/ANSWER_EXT.md",
    "prereg_ts": "2026-12-19T07:06:03",
    "first_data_ts": "2026-12-19T07:06:44",
    "n": 8, "arms": ["edge", "keyword", "summary2"],
    "endpoint": "answer_score (summary2 − edge, summary2 − keyword)",
    "rule": "paired 95% cluster-bootstrap CI lower bound > 0 on both comparisons",
    "primary_met": true,
    "effect": {"delta": 0.264, "ci": [0.153, 0.375], "direction": "positive"}
  },
  "evidence": ["path#anchor", "..."],
  "boundary": "n=8, one judging model, ...",
  "retraction": "required only when status == retracted"
}
```

## Status vocabulary (mutually exclusive)

| status | meaning | required design fields |
|---|---|---|
| `confirmed` | pre-registered primary criterion was met on pre-designated data | prereg, prereg_ts < first_data_ts, endpoint, rule, primary_met=true, effect.ci |
| `null` | pre-registered primary criterion was not met (a result, not a failure) | prereg, primary_met=false |
| `retracted` | a previously stated claim is withdrawn | prereg, primary_met=false, `retraction` pointer |
| `exploratory` | post-hoc / pooled / descriptive-only analysis, no confirmatory weight | design optional |
| `descriptive` | a measured number with no hypothesis attached | design optional (n / rule recommended) |

## Rules (the checker enforces; it never judges whether the claim is *true*)

1. Every claim has `id`, `claim`, `status`, ≥1 `evidence` path, and a non-empty `boundary`.
2. `confirmed` requires: `design.prereg` present; `prereg_ts` strictly earlier than
   `first_data_ts`; `primary_met == true`; `effect.ci` with a lower bound above 0 for
   `direction: positive` (or upper bound below 0 for `direction: negative`).
3. `null` / `retracted` require `design.prereg` present and `primary_met == false`.
   A `retracted` claim also requires a `retraction` pointer.
4. A claim whose primary criterion was not met may never be `confirmed`.
5. Pooled or post-hoc numbers are `exploratory`, never `confirmed`; a single batch's
   confirmation is `confirmed` only *as a statement about that batch* (put generalization
   in a separate claim with its own status).
6. `evidence` paths are relative to the record's root; anchors are free text (`file#§3`).

## Worked example — compaction line (see `claims.compaction-followup.json`)

| id | claim | status | design anchor |
|---|---|---|---|
| c1 | 50-case offline four arms: retention full 1.000 / summary 0.632 / keyword 0.561 / edge 0.413 | descriptive | internal `REPORT.md` (n=50, 3 repeats) |
| c2 | live pipeline 50 cases: summary2 − official retention +0.207 [0.062, 0.337]; final-answer facts +0.020 [−0.063, 0.100] | descriptive | internal `prereg/EXTERNAL50.md` |
| c3 | "summary2 beats keyword selection on decision-type retention" | retracted | 40-case pool primary criterion not met (`TYPE_EXT5`) |
| c5 | fresh batch t41–t48: answer_score summary2 − edge +0.264 [0.153, 0.375], − keyword +0.194 [0.056, 0.319] | confirmed (this batch only) | `ANSWER_EXT.md` (prereg 07:06:03 < first data 07:06:44) |
| c4 | "the answer_score advantage generalizes to new samples" | retracted | batch 2 and batch 3 did not replicate (`ANSWER_EXT2`, `ANSWER_ROBUST_BATCH`) |
| c6 | 5-fixture bench headline numbers | descriptive | `verify.py` (19 assertions) |

Reference for the reporting idea: `arXiv:2610.27610` §Discussion ("claim-indexed reporting
standard"). Limitation of this spec: it checks receipt completeness, not truth; and external
readers cannot re-open internal prereg files for the extended line.
