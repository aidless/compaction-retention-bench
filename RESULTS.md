# Results

Rebuilt from `results/` by `python3 report.py`. Do not hand-edit.

## 1. One-shot arms (same ~35% material budget, 5 cases)

| arm | n | retention | answer (lexical) | answer (judge) | ctx ratio | prompt tokens | wall ms |
|---|---|---|---|---|---|---|---|
| full | 5 | 1.0 | 0.9333 | 1.0 | 1.0 | 2669.2 | 7098.4 |
| edge | 5 | 0.5667 | 0.4667 | 0.5667 | 0.3551 | 1011.2 | 5619.8 |
| keyword | 5 | 0.7633 | 0.5833 | 0.65 | 0.2473 | 749.4 | 7449.8 |
| summary | 5 | 0.7033 | 0.7 | 0.7667 | 0.2925 | 933.8 | 161886.8 |
| dsh | 5 | 0.4167 | 0.3333 | 0.3333 | 0.3499 | 1070 | 94691.4 |

## 2. Production pipeline runs (DSH compaction, per run)

| run | n | summary retention | summary facts | answer retention | answer facts | compactions | wall s |
|---|---|---|---|---|---|---|---|
| split-1 | 5 | 0.6933 | 0.7333 | 0.4533 | 0.8333 | 3.4 | 66.96 |
| split-r3 r1 | 5 | 0.7333 | 0.7333 | 0.6167 | 0.9333 | 4.8 | 111.5 |
| split-r3 r2 | 4 | 0.6667 | 0.6667 | 0.5708 | 0.8542 | 2.5 | 77.125 |
| split-r3 r3 | 5 | 0.6 | 0.7333 | 0.4433 | 0.8667 | 3.2 | 96.18 |

Per-run means (summary retention): split-1=0.6933, split-r3 r1=0.7333, split-r3 r2=0.6667, split-r3 r3=0.6.

Across the 4 runs: mean of run means = 0.6733, range = 0.6–0.7333.

First split-1 scan, per case:

| case | compactions | prunes | retention | facts | answer retention | answer facts |
|---|---|---|---|---|---|---|
| c1_code | 7 | 1 | 1.0 | 1.0 | 0.3333 | 1.0 |
| c2_prose | 3 | 0 | 0.8 | 1.0 | 0.6 | 0.5 |
| c3_config | 4 | 0 | 1.0 | 1.0 | 0.0 | 1.0 |
| c4_json | 2 | 0 | 0.6667 | 0.6667 | 0.3333 | 0.6667 |
| c5_log | 1 | 0 | 0.0 | 0.0 | 1.0 | 1.0 |

## 3. Single-shot vs split feeding (c2 only)

| case | dump | compactions | prunes | retention | facts | wall s |
|---|---|---|---|---|---|---|
| c2_prose | single | 4 | 2 | 0.4 | 0.5 | 62.6 |
