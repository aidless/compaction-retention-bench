#!/usr/bin/env python3
"""report.py — rebuild RESULTS.md from the curated JSONL files in results/.

Usage: python3 report.py [--out RESULTS.md]
Reads: results/bench_cells.jsonl, results/live_runs.jsonl, results/live_single_ablation.jsonl
"""
from __future__ import annotations

import argparse
import json
import statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARMS = ["full", "edge", "keyword", "summary", "dsh"]


def load(path: Path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return round(st.mean(xs), 4) if xs else None


def build() -> str:
    lines = ["# Results", "", "Rebuilt from `results/` by `python3 report.py`. Do not hand-edit.", ""]
    bench = load(ROOT / "results" / "bench_cells.jsonl")
    if bench:
        by = defaultdict(list)
        for r in bench:
            by[r["arm"]].append(r)
        lines += ["## 1. One-shot arms (same ~35% material budget, 5 cases)", "",
                  "| arm | n | retention | answer (lexical) | answer (judge) | ctx ratio | prompt tokens | wall ms |",
                  "|---|---|---|---|---|---|---|---|"]
        for arm in ARMS:
            rs = by.get(arm, [])
            if not rs:
                continue
            lines.append(
                f"| {arm} | {len(rs)} | {mean([r['retention'] for r in rs])} | "
                f"{mean([r['answer_score'] for r in rs])} | {mean([r['judge_score'] for r in rs])} | "
                f"{mean([r['ctx_ratio'] for r in rs])} | {mean([r['prompt_tokens'] for r in rs])} | "
                f"{mean([r['wall_ms'] for r in rs])} |")
    live = load(ROOT / "results" / "live_runs.jsonl")
    if live:
        lines += ["", "## 2. Production pipeline runs (DSH compaction, per run)", "",
                  "| run | n | summary retention | summary facts | answer retention | answer facts | compactions | wall s |",
                  "|---|---|---|---|---|---|---|---|"]
        by_run = defaultdict(list)
        for r in live:
            key = r["run"] + (f" r{r['repeat']}" if r["run"] != "split-1" else "")
            by_run[key].append(r)
        for run in sorted(by_run):
            rs = by_run[run]
            lines.append(
                f"| {run} | {len(rs)} | {mean([r['retention'] for r in rs])} | "
                f"{mean([r['facts'] for r in rs])} | {mean([r['answer_retention'] for r in rs])} | "
                f"{mean([r['answer_facts'] for r in rs])} | {mean([r['compactions'] for r in rs])} | "
                f"{mean([r['wall_s'] for r in rs])} |")
        run_means = {k: mean([r["retention"] for r in rs]) for k, rs in by_run.items()}
        lines += ["", "Per-run means (summary retention): " + ", ".join(
            f"{k}={v}" for k, v in sorted(run_means.items())) + ".", "",
            f"Across the {len(run_means)} runs: mean of run means = {round(sum(run_means.values())/len(run_means), 4)}, "
            f"range = {min(run_means.values())}–{max(run_means.values())}.", ""]
        split = [r for r in live if r["run"] == "split-1"]
        if split:
            lines += ["First split-1 scan, per case:", "",
                      "| case | compactions | prunes | retention | facts | answer retention | answer facts |",
                      "|---|---|---|---|---|---|---|"]
            for r in split:
                lines.append(f"| {r['case']} | {r['compactions']} | {r['prunes']} | {r['retention']} | "
                             f"{r['facts']} | {r['answer_retention']} | {r['answer_facts']} |")
    single = load(ROOT / "results" / "live_single_ablation.jsonl")
    if single:
        lines += ["", "## 3. Single-shot vs split feeding (c2 only)", "",
                  "| case | dump | compactions | prunes | retention | facts | wall s |",
                  "|---|---|---|---|---|---|---|"]
        for r in single:
            lines.append(f"| {r['case']} | {r['dump']} | {r['compactions']} | {r['prunes']} | "
                         f"{r['retention']} | {r['facts']} | {r['wall_s']} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "RESULTS.md"))
    a = ap.parse_args()
    text = build()
    Path(a.out).write_text(text, encoding="utf-8")
    print(text)
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
