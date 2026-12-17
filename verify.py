#!/usr/bin/env python3
"""verify.py — recompute every headline number quoted in README/REPORT/article
from results/ and assert them. `python3 verify.py --selftest` must stay green.
"""
from __future__ import annotations

import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return [json.loads(x) for x in (ROOT / "results" / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def m(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return st.mean(xs) if xs else 0.0


def close(a, b, eps=5e-4):
    return abs(a - b) < eps


def selftest() -> int:
    passed = 0
    bench = load("bench_cells.jsonl")
    by = defaultdict(list)
    for r in bench:
        by[r["arm"]].append(r)
    expect = {"full": 1.0, "edge": 0.5667, "keyword": 0.7633, "summary": 0.7033, "dsh": 0.4167}
    for arm, v in expect.items():
        got = m([r["retention"] for r in by[arm]])
        assert close(got, v), f"bench {arm} retention: expected {v} got {got:.4f}"
        passed += 1
        print(f"PASS bench_{arm}_retention")
    assert close(m([r["answer_score"] for r in by["full"]]), 0.9333), "full answer score"
    passed += 1
    print("PASS bench_full_answer")
    assert close(m([r["answer_score"] for r in by["dsh"]]), 0.3333), "dsh answer score"
    passed += 1
    print("PASS bench_dsh_answer")

    live = load("live_runs.jsonl")
    first = [r for r in live if r["run"] == "split-1"]
    assert close(m([r["retention"] for r in first]), 0.6933), "split-1 mean retention"
    passed += 1
    print("PASS live_split1_retention")
    assert close(m([r["facts"] for r in first]), 0.7333), "split-1 mean facts"
    passed += 1
    print("PASS live_split1_facts")
    assert close(m([r["answer_facts"] for r in first]), 0.8333), "split-1 mean answer facts"
    passed += 1
    print("PASS live_split1_answer_facts")
    four = [r for r in first if r["case"] != "c5_log"]
    assert close(m([r["retention"] for r in four]), 0.8667), "split-1 4-case retention"
    passed += 1
    print("PASS live_split1_4case_retention")
    assert close(m([r["facts"] for r in four]), 0.9167), "split-1 4-case facts"
    passed += 1
    print("PASS live_split1_4case_facts")

    by_run = defaultdict(list)
    for r in live:
        by_run[r["run"]].append(r)
    run_means = {run: m([r["retention"] for r in rs]) for run, rs in by_run.items()}
    assert len(by_run) == 2, f"expected 2 run ids, got {sorted(by_run)}"
    passed += 1
    print("PASS live_two_run_ids")
    r3 = defaultdict(list)
    for r in by_run["split-r3"]:
        r3[r["repeat"]].append(r["retention"])
    reps = [m(v) for _, v in sorted(r3.items())]
    assert len(reps) == 3 and close(reps[0], 0.7333) and close(reps[1], 0.6667) and close(reps[2], 0.6), reps
    passed += 1
    print("PASS live_r3_repeat_means")
    all_means = [run_means["split-1"]] + reps
    assert close(m(all_means), 0.6733, 1e-3), f"merged mean of run means {m(all_means)}"
    passed += 1
    print("PASS live_merged_mean")
    assert close(min(all_means), 0.6) and close(max(all_means), 0.7333), "run mean range"
    passed += 1
    print("PASS live_merged_range")
    c1 = sorted(r["retention"] for r in live if r["case"] == "c1_code")
    assert c1[0] == 0.3333 and c1[-1] == 1.0, c1
    passed += 1
    print("PASS c1_repeat_spread")

    single = load("live_single_ablation.jsonl")[0]
    split_c2 = [r for r in first if r["case"] == "c2_prose"][0]
    assert close(single["retention"], 0.4) and close(split_c2["retention"], 0.8), "c2 single vs split"
    passed += 1
    print("PASS c2_prune_ablation")
    assert single["prunes"] == 2 and split_c2["prunes"] == 0, "prune counts"
    passed += 1
    print("PASS c2_prune_counts")

    print(f"\nselftest: {passed} passed")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    print("usage: python3 verify.py --selftest")
