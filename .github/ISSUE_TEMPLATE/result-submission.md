---
name: Submit results from another scaffold
about: Run the 5 fixtures with your agent's compaction pipeline and report the numbers
title: "[result] <scaffold> / <model>"
labels: results
---

## Setup

- Scaffold / version:
- Summarization model id:
- Answer / judge model id:
- Compaction trigger overrides (thresholdRatio, headroomTokens, retainRatio, other):
- Feeding mode (split parts / single whole), part size:
- Repetitions:

## Per-run results

Paste JSON lines matching `results/live_runs.jsonl` (one object per case / run):

```jsonl
{"run":"<name>","repeat":1,"case":"c1_code","compactions":0,"prunes":0,"retention":0.0,"facts":0.0,"answer_retention":0.0,"answer_facts":0.0,"wall_s":0.0,"summary_chars":0}
```

## Reproduction

- Command(s) used:
- Commit / repo of your adapter (if public):
- Anything different from this repo's method:
