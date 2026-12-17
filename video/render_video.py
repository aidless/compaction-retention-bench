#!/usr/bin/env python3
"""Render a ~90s vertical video (1080x1920) for the compaction-retention bench.

PIL frame drawing + edge-tts voice + ffmpeg. Usage:
  python3 render_video.py            # voiced
  python3 render_video.py --no-voice # silent, fixed scene durations
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
AUDIO_DIR = OUT / "audio"
W, H, FPS = 1080, 1920, 30
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
SC = 2

BG = (255, 255, 255)
INK = (17, 17, 17)
RED = (215, 38, 30)
BLUE = (31, 111, 235)
GREEN = (22, 138, 79)
GREY = (107, 114, 128)
LIGHT = (243, 244, 246)
RULE = (229, 231, 235)
PINK = (253, 236, 234)
SERIES = "AI大模型基础 · 实测"
SOURCE = "数据：compaction-retention-bench · 5 个脱敏案例 · 2026-12-16"
VOICE = "zh-CN-XiaoxiaoNeural"
TRANSITION = 0.4

SCENES = [
    {"name": "cover",
     "voice": "你的AI干着干着活，就把前面的事忘了。它到底忘了多少？我把压缩前后的内容，逐条对了一遍。",
     "subs": ["它到底忘了多少？", "我把压缩前后的内容", "逐条对了一遍"],
     "fallback_dur": 10.0},
    {"name": "arms",
     "voice": "同一份材料，压到百分之三十五。首尾截断，留存百分之五十七。关键词选行，百分之七十六。最意外的是，生产用的压缩提示词原样复刻，只留百分之四十二。",
     "subs": ["同一份材料，压到 35%", "首尾截断 57% · 关键词 76%", "生产提示词复刻 42%"],
     "fallback_dur": 20.0},
    {"name": "live",
     "voice": "但百分之四十二只是下界，它没有任务上下文。接进真实压缩管线，同一套题：摘要留存升到百分之六十九；只看真被压到的四道题，是百分之八十七；答案事实，百分之八十三。",
     "subs": ["42% 只是下界", "接上真管线：69%", "真被压到的 4 题：87%", "答案事实 83%"],
     "fallback_dur": 18.0},
    {"name": "variance",
     "voice": "别急着信单次结果。同样五道题跑四轮，均值从零点六，到零点七三。有一道代码题，三次里从满分掉到零点三三。只引单次读数，会骗人。",
     "subs": ["同样 5 道题跑 4 轮", "轮均值 0.60 – 0.73", "一道题从 1.0 掉到 0.33"],
     "fallback_dur": 16.0},
    {"name": "pruner",
     "voice": "还有一个容易漏的层：修剪器。同一段材料，分三段喂，留存零点八；一次喂整段，先被截断，留存掉到零点四。损失发生在摘要之前。",
     "subs": ["修剪器：摘要前的另一层损失", "分三段喂：0.8", "整段喂：0.4"],
     "fallback_dur": 16.0},
    {"name": "close",
     "voice": "代码、五个脱敏案例、全部数据都放出去了。这不是榜单，是一个能自己跑的验收台。你的Agent压缩后，还记得多少？",
     "subs": ["代码 + 数据已开源", "这不是榜单，是能自己跑的验收台", "你的 Agent 压缩后，还记得多少？"],
     "fallback_dur": 10.0},
]


@lru_cache(maxsize=None)
def font(size, bold=True):
    return ImageFont.truetype(BOLD if bold else REG, int(size), index=SC)


def clamp01(x):
    return max(0.0, min(1.0, x))


def ease_out(x):
    x = clamp01(x)
    return 1 - (1 - x) ** 3


def text_w(txt, size, bold=True):
    return font(size, bold).getlength(txt)


def centered(d, txt, size, color, cx, baseline, max_w=940, bold=True):
    while size > 24 and text_w(txt, size, bold) > max_w:
        size = int(size * 0.94)
    d.text((cx, baseline), txt, font=font(size, bold), fill=color, anchor="ms")
    return size


def wrap(txt, size, max_w, bold=True):
    f = font(size, bold)
    lines, cur = [], ""
    for ch in txt:
        if f.getlength(cur + ch) > max_w and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- audio
def find_edge_tts():
    cand = os.environ.get("EDGE_TTS_BIN")
    if cand and Path(cand).exists():
        return cand
    venv = Path("/tmp/opencode/ttsvenv/bin/edge-tts")
    if venv.exists():
        return str(venv)
    return shutil.which("edge-tts")


def probe_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True)
    return float(json.loads(out.stdout)["format"]["duration"])


def synth_scene_audio(idx, text, force=False):
    AUDIO_DIR.mkdir(exist_ok=True)
    mp3 = AUDIO_DIR / f"scene{idx + 1}.mp3"
    if mp3.exists() and not force:
        return mp3
    exe = find_edge_tts()
    if not exe:
        raise RuntimeError("edge-tts not found")
    subprocess.run([exe, "--voice", VOICE, "--text", text, "--write-media", str(mp3)],
                   check=True, capture_output=True, timeout=180)
    return mp3


def build_timeline(use_voice, force=False):
    timeline, t = [], 0.0
    for i, sc in enumerate(SCENES):
        dur = probe_duration(synth_scene_audio(i, sc["voice"], force)) if use_voice else sc["fallback_dur"]
        timeline.append({**sc, "start": t, "dur": dur + 0.9, "audio_dur": dur})
        t += dur + 0.9
    if use_voice:
        wavs = []
        for i, sc in enumerate(timeline):
            wav = AUDIO_DIR / f"scene{i + 1}_pad.wav"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(AUDIO_DIR / f"scene{i + 1}.mp3"),
                            "-af", "apad", "-t", f"{sc['dur']:.3f}", "-ar", "48000", "-ac", "1", str(wav)],
                           check=True)
            wavs.append(wav)
        listf = AUDIO_DIR / "concat.txt"
        listf.write_text("".join(f"file '{w.name}'\n" for w in wavs), encoding="utf-8")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listf),
                        "-c:a", "pcm_s16le", str(AUDIO_DIR / "voice_track.wav")], check=True, cwd=AUDIO_DIR)
    return timeline, t


# ---------------------------------------------------------------- drawing
def base_frame(idx):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((64, 110), SERIES, font=font(34, False), fill=GREY, anchor="ls")
    d.line([(64, 146), (W - 64, 146)], fill=RULE, width=3)
    d.text((64, H - 90), f"{idx + 1}/6", font=font(30, False), fill=GREY, anchor="ls")
    return img


def source_footer(d):
    f = font(26, False)
    yy = H - 300
    for ln in wrap(SOURCE, 26, W - 128, bold=False):
        d.text((64, yy), ln, font=f, fill=GREY, anchor="ls")
        yy += 38


def draw_cover(d, p):
    centered(d, "压缩后", 64, GREY, W // 2, 330)
    if p > 0.05:
        centered(d, "还记得多少？", 150, INK, W // 2, 540)
    if p > 0.35:
        centered(d, "42%", 300, RED, W // 2, 900)
        centered(d, "生产压缩提示词原样复刻的留存", 46, INK, W // 2, 980)
    if p > 0.62:
        centered(d, "接上真实管线：69%", 64, BLUE, W // 2, 1120)
        centered(d, "5 个脱敏案例 · 同一套 gold · 分开测留存与答案", 38, GREY, W // 2, 1220)
    source_footer(d)


def draw_arms(d, p):
    centered(d, "同一份材料，压到 35%", 60, INK, W // 2, 250)
    rows = [("不压 (full)", 1.0, BLUE), ("关键词选行", 0.7633, INK), ("LLM 摘要", 0.7033, INK),
            ("首尾截断", 0.5667, INK), ("生产提示词复刻", 0.4167, RED)]
    y0 = 400
    for i, (label, val, color) in enumerate(rows):
        y = y0 + i * 190
        if p < 0.08 + i * 0.1:
            continue
        d.text((70, y), label, font=font(42), fill=INK, anchor="ls")
        d.text((W - 70, y), f"{val:.3f}", font=font(48), fill=color, anchor="rs")
        bx0, bx1, by = 70, W - 70, y + 28
        d.rounded_rectangle([bx0, by, bx1, by + 44], radius=10, fill=LIGHT)
        w = max(4, int((bx1 - bx0) * val))
        d.rounded_rectangle([bx0, by, bx0 + w, by + 44], radius=10, fill=color)
    if p > 0.75:
        centered(d, "留存率（逐字命中 gold 证据）", 36, GREY, W // 2, y0 + 5 * 190 + 40)
    source_footer(d)


def draw_live(d, p):
    centered(d, "0.4167 只是下界", 64, INK, W // 2, 250)
    centered(d, "它没有任务上下文", 42, GREY, W // 2, 320)
    rows = [("接上真管线 · 5 例留存", "0.6933", BLUE), ("真被压到的 4 例", "0.8667", GREEN),
            ("答案事实 · 5 例", "0.8333", INK)]
    for i, (label, val, color) in enumerate(rows):
        y = 480 + i * 250
        if p < 0.12 + i * 0.2:
            continue
        centered(d, label, 44, INK, W // 2, y)
        centered(d, val, 150, color, W // 2, y + 150)
    source_footer(d)


def draw_variance(d, p):
    centered(d, "单次读数会骗人", 76, INK, W // 2, 270)
    centered(d, "同样 5 道题，跑 4 轮", 44, GREY, W // 2, 350)
    vals = [("r1", 0.6933), ("r2", 0.7333), ("r3", 0.6667), ("r4", 0.6)]
    bx0, bx1, by0, by1 = 140, W - 140, 520, 1040
    d.line([(bx0, by1), (bx1, by1)], fill=RULE, width=3)
    for i, (lab, v) in enumerate(vals):
        if p < 0.1 + i * 0.15:
            continue
        x = bx0 + 60 + i * ((bx1 - bx0 - 120) / 3)
        y = by1 - int((v - 0.5) / 0.3 * (by1 - by0))
        d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=RED)
        d.text((x, y - 40), f"{v:.2f}", font=font(44), fill=INK, anchor="ms")
        d.text((x, by1 + 46), lab, font=font(34, False), fill=GREY, anchor="ms")
    if p > 0.55:
        centered(d, "轮均值 0.60 – 0.73", 56, INK, W // 2, 1140)
    if p > 0.7:
        centered(d, "一道代码题：1.0 → 0.33", 52, RED, W // 2, 1230)
    source_footer(d)


def draw_pruner(d, p):
    centered(d, "修剪器：摘要前的另一层损失", 56, INK, W // 2, 270)
    rows = [("分 3 段喂", "0.8", 0.8, GREEN, "prune 0 次"), ("一次喂整段", "0.4", 0.4, RED, "prune 2 次")]
    for i, (label, val, ratio, color, note) in enumerate(rows):
        y = 520 + i * 360
        if p < 0.12 + i * 0.25:
            continue
        d.text((70, y), label, font=font(52), fill=INK, anchor="ls")
        d.text((W - 70, y), val, font=font(86), fill=color, anchor="rs")
        bx0, bx1, by = 70, W - 70, y + 50
        d.rounded_rectangle([bx0, by, bx1, by + 70], radius=14, fill=LIGHT)
        d.rounded_rectangle([bx0, by, bx0 + int((bx1 - bx0) * ratio), by + 70], radius=14, fill=color)
        d.text((70, by + 120), note, font=font(38, False), fill=GREY, anchor="ls")
    if p > 0.75:
        centered(d, "同一段材料 c2_prose", 40, GREY, W // 2, 1260)
    source_footer(d)


def draw_close(d, p):
    centered(d, "代码 + 数据已开源", 50, GREY, W // 2, 330)
    if p > 0.1:
        centered(d, "这不是榜单", 76, INK, W // 2, 520)
        centered(d, "是能自己跑的验收台", 92, INK, W // 2, 650)
    if p > 0.45:
        centered(d, "你的 Agent 压缩后", 68, INK, W // 2, 880)
        centered(d, "还记得多少？", 120, RED, W // 2, 1030)
    if p > 0.65:
        centered(d, "compaction-retention-bench", 44, GREY, W // 2, 1240)
        centered(d, "bench.py --selftest  ·  verify.py --selftest", 38, GREY, W // 2, 1310)
    source_footer(d)


DRAWERS = [draw_cover, draw_arms, draw_live, draw_variance, draw_pruner, draw_close]


def subtitle_at(scene, t_local):
    subs = scene["subs"]
    total_chars = sum(len(s) for s in subs)
    edge = 0.0
    for s in subs:
        edge += len(s) / total_chars * scene["audio_dur"]
        if t_local <= edge:
            return s
    return subs[-1]


def draw_subtitle(img, scene, t_local):
    if t_local > scene["audio_dur"] + 0.4:
        return
    txt = subtitle_at(scene, t_local)
    size = 46
    lines = wrap(txt, size, 840)[:2]
    line_h = 62
    pill_h = line_h * len(lines) + 36
    x0, x1 = 80, W - 80
    y1 = H - 150
    y0 = y1 - pill_h
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x1, y1], radius=28, fill=(17, 17, 17))
    y = y0 + pill_h / 2
    for ln in lines:
        d.text((W // 2, y), ln, font=font(size), fill=(255, 255, 255), anchor="mm")
        y += line_h


def render_scene_frame(idx, t_local, bases):
    img = bases[idx].copy()
    d = ImageDraw.Draw(img)
    p = clamp01(t_local / max(SCENES[idx].get("audio_dur", 1), 0.1)) if "audio_dur" in SCENES[idx] else 1.0
    DRAWERS[idx](d, p)
    return img


def frame_at(t_global, timeline, bases, total):
    cur_sc, cur_local = timeline[-1], 0.0
    img = None
    for i, sc in enumerate(timeline):
        if t_global < sc["start"] + sc["dur"] or i == len(timeline) - 1:
            local = t_global - sc["start"]
            img = render_scene_frame(i, local, bases)
            to_end = sc["dur"] - local
            if i < len(timeline) - 1 and to_end < TRANSITION:
                nxt = render_scene_frame(i + 1, 0.0, bases)
                img = Image.blend(img, nxt, clamp01(1 - to_end / TRANSITION))
            cur_sc, cur_local = sc, local
            break
    draw_subtitle(img, cur_sc, cur_local)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, int(W * clamp01(t_global / total)), 10], fill=RED)
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-voice", action="store_true")
    ap.add_argument("--force-voice", action="store_true")
    ap.add_argument("--fps", type=int, default=FPS)
    ap.add_argument("--out", default=str(OUT / "compaction-retention-90s.mp4"))
    ap.add_argument("--poster", default=str(OUT / "cover.png"))
    args = ap.parse_args()
    timeline, total = build_timeline(use_voice=not args.no_voice, force=args.force_voice)
    for i, sc in enumerate(timeline):
        SCENES[i]["audio_dur"] = sc["audio_dur"]
    bases = [base_frame(i) for i in range(len(SCENES))]
    # poster: closing moment of scene 1 (hook + big 42%)
    frame_at(min(8.5, timeline[0]["dur"] - 1.0), timeline, bases, total).save(args.poster)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(args.fps), "-i", "-"]
    if not args.no_voice:
        cmd += ["-i", str(AUDIO_DIR / "voice_track.wav")]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
    if not args.no_voice:
        cmd += ["-c:a", "aac", "-b:a", "128k", "-shortest"]
    cmd += ["-movflags", "+faststart", args.out]
    print(f"total {total:.1f}s -> {args.out}")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(total * args.fps)
    try:
        for k in range(n):
            frame = frame_at(k / args.fps, timeline, bases, total)
            proc.stdin.write(frame.tobytes())
            if k % 600 == 0:
                print(f"  {k}/{n}", flush=True)
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg failed rc={rc}")
    print("done:", args.out, os.path.getsize(args.out) // 1024, "KB")


if __name__ == "__main__":
    main()
