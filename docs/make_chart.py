#!/usr/bin/env python3
"""Build docs/results.png from results/ (run: python3 docs/make_chart.py)."""
from __future__ import annotations

import json
import statistics as st
from collections import defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "results.png"
W, H = 1600, 1000
BG = (255, 255, 255)
INK = (17, 17, 17)
GREY = (107, 114, 128)
RULE = (229, 231, 235)
RED = (215, 38, 30)
BLUE = (31, 111, 235)
GREEN = (22, 138, 79)
LIGHT = (243, 244, 246)
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def font(size, bold=True):
    return ImageFont.truetype(BOLD if bold else REG, int(size), index=2)


def load(name):
    return [json.loads(x) for x in (ROOT / "results" / name).read_text(encoding="utf-8").splitlines() if x.strip()]


def mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return st.mean(xs) if xs else 0.0


def main():
    bench = load("bench_cells.jsonl")
    by = defaultdict(list)
    for r in bench:
        by[r["arm"]].append(r)
    arms = [("full", "no compression", BLUE), ("keyword", "keyword lines", INK),
            ("summary", "LLM summary", INK), ("edge", "head+tail", INK),
            ("dsh", "prompt replica", RED)]
    live = load("live_runs.jsonl")
    runs = defaultdict(list)
    for r in live:
        key = r["run"] + (f" r{r['repeat']}" if r["run"] != "split-1" else "")
        runs[key].append(r)
    run_labels = sorted(runs, key=lambda k: (k != "split-1", k))
    run_means = [mean([r["retention"] for r in runs[k]]) for k in run_labels]

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((80, 80), "Retention after context compaction (5 fixtures)", font=font(46), fill=INK, anchor="ls")
    d.text((80, 126), "Verbatim gold-evidence retention; numbers from results/ via verify.py --selftest (19 checks)",
           font=font(24, False), fill=GREY, anchor="ls")

    # panel 1: one-shot arms
    x0, y0, bw, bh = 80, 220, 700, 520
    d.text((x0, y0 - 20), "One-shot arms, same ~35% material budget", font=font(30), fill=INK, anchor="ls")
    for i, (arm, label, color) in enumerate(arms):
        v = mean([r["retention"] for r in by[arm]])
        y = y0 + 40 + i * 94
        d.text((x0, y), label, font=font(24, False), fill=INK, anchor="ls")
        d.text((x0 + bw, y), f"{v:.4f}", font=font(26), fill=color, anchor="rs")
        d.rounded_rectangle([x0, y + 14, x0 + bw, y + 44], radius=8, fill=LIGHT)
        d.rounded_rectangle([x0, y + 14, x0 + max(4, int(bw * v)), y + 44], radius=8, fill=color)
    d.text((x0, y0 + 540), "dsh = production compaction prompt replicated one-shot (no task context) -> lower bound",
           font=font(20, False), fill=GREY, anchor="ls")

    # panel 2: production runs
    x1 = 900
    d.text((x1, y0 - 20), "Production pipeline (per run)", font=font(30), fill=INK, anchor="ls")
    top, bottom = y0 + 40, y0 + 440
    lo, hi = 0.5, 0.8
    d.line([(x1, bottom), (x1 + 620, bottom)], fill=RULE, width=2)
    for i, (k, v) in enumerate(zip(run_labels, run_means)):
        x = x1 + 70 + i * 150
        y = bottom - int((v - lo) / (hi - lo) * (bottom - top))
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=RED)
        d.text((x, y - 30), f"{v:.3f}", font=font(26), fill=INK, anchor="ms")
        d.text((x, bottom + 30), k.replace("split-r3 ", "r3 "), font=font(20, False), fill=GREY, anchor="ms")
    m = mean(run_means)
    d.text((x1, bottom + 90), f"mean of run means = {m:.4f}   range = {min(run_means):.3f}-{max(run_means):.3f}",
           font=font(26), fill=INK, anchor="ls")
    d.text((x1, bottom + 132), "single scans vary: one code fixture went 1.0 -> 0.333 across repeats",
           font=font(21, False), fill=GREY, anchor="ls")
    d.text((80, H - 50), "compaction-retention-bench  ·  data: 2026-12-16  ·  code MIT, data CC BY 4.0",
           font=font(22, False), fill=GREY, anchor="ls")

    img.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
