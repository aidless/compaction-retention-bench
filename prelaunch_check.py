#!/usr/bin/env python3
"""Pre-launch gate: run locally before pushing/deploying.

Checks (exit 0 only if all hard checks pass):
  1. bench.py --selftest (6 checks)
  2. verify.py --selftest (19 checks)
  3. RESULTS.md regenerates byte-identical
  4. no personal paths / credential patterns in tracked files
  5. all YAML files parse
  6. site/ local asset refs exist and site copies match source files
  7. fresh `git archive HEAD` copy passes bench + verify
  8. prints remaining manual gates (placeholders, push, Pages, posting)
"""
from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
fails: list[str] = []


def run(cmd, cwd=ROOT):
    p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=300)
    return p.returncode, (p.stdout + p.stderr).strip()


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ((" — " + detail) if detail else ""))
    if not ok:
        fails.append(name)


class RefScan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag in ("img", "video", "source") and d.get("src"):
            self.refs.append(d["src"])
        if tag == "video" and d.get("poster"):
            self.refs.append(d["poster"])


def main() -> int:
    # 1-2 selftests
    rc, out = run("python3 bench.py --selftest")
    check("bench_selftest", rc == 0 and "selftest: 6 passed" in out, out.splitlines()[-1] if out else "")
    rc, out = run("python3 verify.py --selftest")
    check("verify_selftest", rc == 0 and "selftest: 19 passed" in out, out.splitlines()[-1] if out else "")

    # 3 RESULTS.md up to date
    with tempfile.TemporaryDirectory() as td:
        rc, out = run(f"python3 report.py --out {td}/R.md")
        same = (Path(td) / "R.md").read_text(encoding="utf-8") == (ROOT / "RESULTS.md").read_text(encoding="utf-8")
    check("results_md_up_to_date", rc == 0 and same)

    # 4 leak scan (tracked files)
    rc, files = run("git ls-files")
    tracked = [f for f in files.splitlines() if f.strip()]
    pats = {
        "home_path": re.compile(r"/home/|liuzewen|F:\\\\deepseek"),
        "env_secret": re.compile(r"MAGPIE|sk-[A-Za-z0-9]{16,}|apiKeyEnv:\s*MAGPIE"),
        "magpie": re.compile(r"\bmagpie\b", re.I),
    }
    leaks = []
    for f in tracked:
        if f == "prelaunch_check.py":
            continue  # the scanner obviously contains the patterns it looks for
        try:
            t = (ROOT / f).read_text(encoding="utf-8")
        except Exception:
            continue
        for name, pat in pats.items():
            if pat.search(t):
                leaks.append(f"{f}:{name}")
    check("leak_scan", not leaks, "; ".join(leaks[:5]))

    # 5 yaml parses
    try:
        import yaml  # type: ignore
        yamls = [f for f in tracked if f.endswith((".yml", ".yaml"))]
        bad = []
        for f in yamls:
            try:
                yaml.safe_load((ROOT / f).read_text(encoding="utf-8"))
            except Exception as e:  # noqa: BLE001
                bad.append(f"{f}: {e}")
        check("yaml_parse", not bad, "; ".join(bad[:3]))
    except ImportError:
        check("yaml_parse", False, "PyYAML not installed")

    # 6 site refs + asset parity
    html = (ROOT / "site/index.html").read_text(encoding="utf-8")
    p = RefScan(); p.feed(html)
    missing = [r for r in p.refs if r.startswith(("http", "#", "data:", "mailto:")) is False and not (ROOT / "site" / r).exists()]
    check("site_local_refs", not missing, "; ".join(missing[:3]))
    pairs = [("video/compaction-retention-90s.mp4", "site/assets/compaction-retention-90s.mp4"),
             ("docs/demo.gif", "site/assets/demo.gif"), ("docs/results.png", "site/assets/results.png"),
             ("video/cover.png", "site/assets/cover.png")]
    badp = []
    for a, b in pairs:
        if hashlib.sha256((ROOT / a).read_bytes()).hexdigest() != hashlib.sha256((ROOT / b).read_bytes()).hexdigest():
            badp.append(f"{a}!={b}")
    check("site_asset_parity", not badp, "; ".join(badp))

    # 7 fresh archive copy
    with tempfile.TemporaryDirectory() as td:
        rc, out = run(f"git archive HEAD | tar -x -C {td}")
        ok = rc == 0
        if ok:
            rc1, o1 = run("python3 bench.py --selftest", cwd=td)
            rc2, o2 = run("python3 verify.py --selftest", cwd=td)
            ok = rc1 == 0 and rc2 == 0 and "selftest: 6 passed" in o1 and "selftest: 19 passed" in o2
        check("fresh_archive_selftests", ok)

    # 8 manual gates (informational)
    print("\nManual gates before launch (not blocking this script):")
    for f in ["launch/x-thread.md", "launch/hacker-news.md", "launch/reddit-localllama.md"]:
        t = (ROOT / f).read_text(encoding="utf-8")
        if "<link>" in t or "<链接>" in t:
            print(f"  OPEN replace <link>/<链接> in {f}")
    print("  OPEN create public GitHub repo, push main")
    print("  OPEN Settings -> Pages -> Source: GitHub Actions (pages.yml), confirm URL")
    print("  OPEN post X thread, HN Show HN, Reddit, Douyin video (after URL is live)")

    print(f"\nprelaunch: {'OK' if not fails else 'FAIL ' + ','.join(fails)}")
    return 0 if not fails else 1


def prove_red() -> int:
    """Non-vacuity check: every leak regex must fire on a synthetic bad sample."""
    # assemble bad samples at runtime so this file itself stays clean for the leak scan
    samples = {
        "home_path": "/" + "home/" + "someone/x",
        "env_secret": "sk-" + "a" * 20,
        "magpie": "mag" + "pie gateway",
    }
    pats = {
        "home_path": re.compile(r"/home/|liuzewen|F:\\\\deepseek"),
        "env_secret": re.compile(r"MAGPIE|sk-[A-Za-z0-9]{16,}|apiKeyEnv:\s*MAGPIE"),
        "magpie": re.compile(r"\bmagpie\b", re.I),
    }
    ok = True
    for name, sample in samples.items():
        hit = bool(pats[name].search(sample))
        print(("PASS " if hit else "FAIL ") + f"prove_red_{name}")
        ok = ok and hit
    print("prove_red:", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--prove-red" in sys.argv:
        sys.exit(prove_red())
    sys.exit(main())
