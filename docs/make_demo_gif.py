#!/usr/bin/env python3
"""Build docs/demo.gif by running the real CLI commands and animating their output."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent / "demo.gif"
W, H = 960, 600
BG = (18, 18, 22)
FG = (232, 232, 236)
DIM = (140, 146, 158)
GREEN = (126, 211, 33)
BLUE = (110, 168, 254)
RED = (255, 120, 110)
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONO_B = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

COMMANDS = [
    ("python3 bench.py --list", True),
    ("python3 bench.py --selftest", True),
    ("python3 verify.py --selftest", True),
]


def run(cmd: str) -> list[str]:
    p = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True, timeout=120)
    out = (p.stdout + p.stderr).rstrip().splitlines()
    return out[-12:]


def main():
    f = ImageFont.truetype(MONO, 17)
    fb = ImageFont.truetype(MONO_B, 17)
    fh = ImageFont.truetype(MONO_B, 15)

    # collect output blocks
    blocks = []
    for cmd, _ in COMMANDS:
        blocks.append((cmd, run(cmd)))

    def make(lines, typed=""):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([0, 0, W, 34], radius=0, fill=(38, 38, 46))
        for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
            d.ellipse([16 + i * 22, 11, 28 + i * 22, 23], fill=c)
        d.text((100, 10), "compaction-retention-bench — demo", font=fh, fill=DIM)
        y = 58
        for ln in lines[-23:]:
            color = FG
            if ln.startswith("$ "):
                color = BLUE
            elif ln.startswith("PASS"):
                color = GREEN
            elif "passed" in ln:
                color = FG
            d.text((22, y), ln[:106], font=f if not ln.startswith("$ ") else fb, fill=color)
            y += 22
        if typed:
            d.text((22, y), typed, font=fb, fill=BLUE)
        return img

    frames, durations = [], []
    screen: list[str] = []
    frames.append(make(screen)); durations.append(900)

    for cmd, out in blocks:
        # typing
        for k in range(0, len(cmd) + 1, 3):
            frames.append(make(screen, "$ " + cmd[:k]))
            durations.append(60)
        screen.append("$ " + cmd)
        # reveal output in chunks of 3 lines
        for k in range(3, len(out) + 3, 3):
            frames.append(make(screen + out[:k]))
            durations.append(130)
        screen.extend(out)
        frames.append(make(screen))
        durations.append(1100)

    frames.append(make(screen + ["", "code MIT · data CC BY 4.0 · verify.py --selftest: 19 checks"]))
    durations.append(1800)

    # poster/preview frame (first frame is what chat/social previews show): representative output, not blank
    poster = []
    for cmd, out in blocks:
        poster.append("$ " + cmd)
        poster.extend(out[:6])
    frames[0] = make(poster[:23])
    durations[0] = 1400

    # global palette from the first frame reduces size a lot
    pal = frames[0].quantize(colors=48, method=Image.Quantize.MEDIANCUT)
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in frames]
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=durations, loop=0, optimize=True)
    print("wrote", OUT, OUT.stat().st_size // 1024, "KB", len(frames), "frames")


if __name__ == "__main__":
    sys.exit(main())
