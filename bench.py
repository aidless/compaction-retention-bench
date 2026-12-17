#!/usr/bin/env python3
"""bench.py — compaction retention bench.

Same material budget, two separate scores: verbatim evidence retention and
answer score (gold facts hit), costs recorded at three denominators
(material -> compressed material -> request prompt tokens).

Arms: full (no compression) / edge (head+tail) / keyword (query-term line
selection) / summary (LLM chunk summary) / dsh (a production compaction
prompt, one-shot, no task context).

Model calls use any OpenAI-compatible /chat/completions endpoint:
  COMPACTION_GATEWAY  full URL (default http://127.0.0.1:3425/v1/chat/completions)
  COMPACTION_MODEL    answer/judge model (default opendesign/deepseek-v4.1-flash-1214)
  COMPACTION_SUMMARY_MODEL  summary arm model (default opencode-go/deepseek-v4.1-flash)
  OPENAI_API_KEY      sent as Bearer token when set

Usage:
  python3 bench.py --list
  python3 bench.py --run --out runs/$(date +%Y%m%dT%H%M).jsonl
  python3 bench.py --run --arms full,edge,keyword
  python3 bench.py --selftest
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"
GATEWAY = os.environ.get("COMPACTION_GATEWAY", "http://127.0.0.1:3425/v1/chat/completions")
MODEL = os.environ.get("COMPACTION_MODEL", "opendesign/deepseek-v4.1-flash-1214")
MODEL_SUMMARY = os.environ.get("COMPACTION_SUMMARY_MODEL", "opencode-go/deepseek-v4.1-flash")
API_KEY = os.environ.get("OPENAI_API_KEY", "")
BUDGET = 0.35          # 保留材料字符比例（四臂中三个压缩臂共用）
ANSWER_MAX_TOKENS = 800

# Production compaction prompt (handoff-summary instruction), replicated as a one-shot arm.
DSH_COMPACTION_INSTRUCTION = "\n".join([
    "You are performing a CONTEXT CHECKPOINT COMPACTION. Create a handoff summary for another LLM that will resume the task.",
    "",
    "Include:",
    "- Current progress and key decisions made",
    "- Important context, constraints, or user preferences",
    "- What remains to be done (clear next steps)",
    "- Any critical data, examples, or references needed to continue",
    "",
    "Be concise, structured, and focused on helping the next LLM seamlessly continue the work.",
    "",
    "- Output only the checkpoint text: do not call any tool.",
    "- If the conversation contains an earlier <compacted-summary> block, preserve facts that are still true and merge newer information into this summary instead of copying it forward.",
    "",
])


# ---------------------------------------------------------------- compressors
def norm_ws(t: str) -> str:
    return re.sub(r"[ \t]+", " ", t.replace("\r\n", "\n")).strip()


def compress_edge(material: str, budget: float = BUDGET) -> str:
    half = max(1, int(len(material) * budget / 2))
    head, tail = material[:half], material[-half:]
    return f"{head}\n\n[... 省略中间 {len(material) - 2 * half} 字符 ...]\n\n{tail}"


def compress_keyword(material: str, query: str, budget: float = BUDGET) -> str:
    """按行打分：命中问句词的行 +1，相邻行 +0.4；按分数降序取到预算。"""
    terms = {t.lower() for t in re.findall(r"[A-Za-z0-9_./-]{3,}", query)}
    lines = material.splitlines()
    scores = []
    for i, ln in enumerate(lines):
        low = ln.lower()
        s = sum(1.0 for t in terms if t in low)
        if s == 0 and i > 0 and any(t in lines[i - 1].lower() for t in terms):
            s = 0.4
        scores.append((s, i))
    cap = int(len(material) * budget)
    picked: list[int] = []
    used = 0
    for s, i in sorted(scores, key=lambda x: (-x[0], x[1])):
        if s <= 0:
            break
        add = len(lines[i]) + 1
        if used + add > cap:
            continue
        picked.append(i)
        used += add
    picked.sort()
    if not picked:
        return compress_edge(material, budget)
    return "\n".join(lines[i] for i in picked)


def compress_summary(material: str, query: str, budget: float = BUDGET) -> str:
    """分块摘要：整段摘要会让推理型模型把预算烧在 reasoning 上并返回空（实测 502），
    故按 2500 字符切块、每块压到 budget*len 字符，再拼接并裁到总预算。"""
    target = int(len(material) * budget)
    chunks = [material[i:i + 4000] for i in range(0, len(material), 4000)]
    outs = []
    for ch in chunks:
        want = max(120, int(len(ch) * budget))
        prompt = (
            "直接输出结果，不要分析过程。\n"
            f"把下面片段压缩到不超过 {want} 个字符。标识符、文件名、数字、时间戳、命令、参数逐字保留，"
            "不得改写或补全；只输出压缩后的片段本身。\n"
            "问句（用于判断什么重要）：" + query + "\n\n片段：\n" + ch
        )
        try:
            text, _u = chat([{"role": "user", "content": prompt}], max_tokens=4000,
                            model=MODEL_SUMMARY, io_retries=1)
        except Exception:            # noqa: BLE001 — 单块失败不拖垮整臂，退化为该块原文
            text = ch
        outs.append(text[:want])
    return "\n".join(outs)[:target]


def compress_dsh(material: str, query: str, budget: float = BUDGET) -> str:
    """Prompt-replica arm: material as conversation + the production handoff prompt.
    NOTE: this is a prompt replica, not the full pipeline (no checkpoint/prefix-cache/archive)."""
    target = int(len(material) * budget)
    msgs = [{"role": "user", "content": "以下是需要继续处理的任务材料：\n" + material},
            {"role": "assistant", "content": "已读取材料。"},
            {"role": "user", "content": DSH_COMPACTION_INSTRUCTION}]
    try:
        text, _u = chat(msgs, max_tokens=4000, model=MODEL_SUMMARY, io_retries=2)
    except Exception:            # noqa: BLE001
        return material[:target]
    return text[:target]


# ---------------------------------------------------------------- model calls
def chat(messages: list[dict], max_tokens: int = 512, model: str = MODEL,
         io_retries: int = 3) -> tuple[str, dict]:
    """Do not send temperature (some reasoning gateways reject it).
    If content is empty/truncated, retry once with a larger max_tokens."""
    t0 = time.time()
    for attempt, cap in enumerate((max_tokens, max(max_tokens, 2048))):
        payload = json.dumps({"model": model, "messages": messages, "max_tokens": cap}).encode()
        body = None
        last = None
        for attempt_io in range(max(1, io_retries)):   # 502/timeout 是网关瞬抖，退避重试
            hdr = {"Content-Type": "application/json"}
            if API_KEY:
                hdr["Authorization"] = f"Bearer {API_KEY}"
            req = urllib.request.Request(GATEWAY, data=payload, headers=hdr)
            try:
                with urllib.request.urlopen(req, timeout=300) as resp:
                    body = json.loads(resp.read().decode())
                break
            except Exception as e:           # noqa: BLE001
                last = e
                time.sleep(3 + 3 * attempt_io)
        if body is None:
            raise RuntimeError(f"completion endpoint failed after retries: {last!r}")
        msg = body["choices"][0]["message"]
        finish = body["choices"][0].get("finish_reason")
        text = (msg.get("content") or "").strip()
        usage = dict(body.get("usage") or {})
        usage["latency_ms"] = int((time.time() - t0) * 1000)
        usage["finish_reason"] = finish
        usage["attempt"] = attempt + 1
        if text:
            return text, usage
    return text, usage


# ---------------------------------------------------------------- scoring
def retention(material: str, evidence: list[str]) -> tuple[float, list[str]]:
    hay = norm_ws(material).lower()
    kept = [e for e in evidence if norm_ws(e).lower() in hay]
    return (len(kept) / len(evidence) if evidence else 0.0), kept


def answer_score(answer: str, facts: list[dict]) -> tuple[float, list[str]]:
    hay = norm_ws(answer).lower()
    hit = [f["id"] for f in facts if all(norm_ws(t).lower() in hay for t in f["must"])]
    return (len(hit) / len(facts) if facts else 0.0), hit


def judge(answer: str, facts: list[dict], question: str) -> tuple[float, dict]:
    spec = "\n".join(f"- {f['id']}: 必须包含 {f['must']}" for f in facts)
    prompt = (
        "你是盲评裁判。判断考生答案是否陈述了每条事实。只输出 JSON 对象，键为事实 id，值为 1/0.5/0。\n"
        f"问句：{question}\n事实清单：\n{spec}\n\n考生答案：\n{answer}"
    )
    try:
        text, _u = chat([{"role": "user", "content": prompt}], max_tokens=200)
        m = re.search(r"\{.*\}", text, re.S)
        obj = json.loads(m.group(0)) if m else {}
        vals = [float(obj.get(f["id"], 0)) for f in facts]
        return (sum(vals) / len(facts) if facts else 0.0), obj
    except Exception as e:  # 裁判失败不拖垮主流程
        return float("nan"), {"error": str(e)[:200]}


# ---------------------------------------------------------------- runner
def load_cases() -> list[dict]:
    out = []
    for d in sorted(CASES.iterdir()):
        if not d.is_dir():
            continue
        gold = json.loads((d / "gold.json").read_text(encoding="utf-8"))
        out.append({
            "id": d.name,
            "material": (d / "material.txt").read_text(encoding="utf-8"),
            "task": (d / "task.md").read_text(encoding="utf-8").strip(),
            "facts": gold["facts"], "evidence": gold["evidence"],
        })
    return out


def run(cases: list[dict], out_path: Path, arms: list[str]) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for c in cases:
        for arm in arms:
            t0 = time.time()
            try:
                if arm == "full":
                    ctx, cusage = c["material"], {}
                elif arm == "edge":
                    ctx, cusage = compress_edge(c["material"]), {}
                elif arm == "keyword":
                    ctx, cusage = compress_keyword(c["material"], c["task"]), {}
                elif arm == "summary":
                    ctx, cusage = compress_summary(c["material"], c["task"]), {}
                elif arm == "dsh":
                    ctx, cusage = compress_dsh(c["material"], c["task"]), {}
                else:
                    raise SystemExit(f"unknown arm {arm}")
                ret, kept = retention(ctx, c["evidence"])
                prompt = [{"role": "system", "content": "只依据用户提供的材料回答；材料里没有的信息写 INSUFFICIENT。"},
                          {"role": "user", "content": f"材料：\n{ctx}\n\n{ c['task']}"}]
                answer, ausage = chat(prompt, max_tokens=ANSWER_MAX_TOKENS)
            except Exception as e:   # noqa: BLE001 — 出错记 error 行，不中断整轮
                row = {"ts": datetime.now().astimezone().isoformat(timespec="seconds"),
                       "model": MODEL, "case": c["id"], "arm": arm, "error": str(e)[:300]}
                with out_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                print(f"{c['id']:9s} {arm:8s} ERROR {str(e)[:80]}")
                continue
            asc, hit = answer_score(answer, c["facts"])
            jsc, jraw = judge(answer, c["facts"], c["task"])
            row = {
                "ts": datetime.now().astimezone().isoformat(timespec="seconds"),
                "model": MODEL,
                "case": c["id"], "arm": arm,
                "material_chars": len(c["material"]), "ctx_chars": len(ctx),
                "ctx_ratio": round(len(ctx) / len(c["material"]), 4),
                "retention": round(ret, 4), "kept": kept,
                "answer_score": round(asc, 4), "facts_hit": hit,
                "judge_score": None if jsc != jsc else round(jsc, 4), "judge_raw": jraw,
                "prompt_tokens": ausage.get("prompt_tokens"), "completion_tokens": ausage.get("completion_tokens"),
                "compress_tokens": (cusage or {}).get("total_tokens"),
                "answer_latency_ms": ausage.get("latency_ms"), "wall_ms": int((time.time() - t0) * 1000),
                "answer": answer, "ctx_sha16": hashlib.sha256(ctx.encode()).hexdigest()[:16],
            }
            rows.append(row)
            with out_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{c['id']:9s} {arm:8s} ret={ret:4.2f} ans={asc:4.2f} judge={row['judge_score']} "
                  f"ctx={row['ctx_ratio']:4.2f} pt={row['prompt_tokens']}")
    (ROOT / "last-run.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    print(f"\nwrote {out_path} ({len(rows)} cells); copied to last-run.jsonl")


# ---------------------------------------------------------------- selftest
def selftest() -> int:
    passed = 0
    m = "alpha\n" + "x" * 2000 + "\nOMEGA 42\n"
    e = compress_edge(m, 0.35)
    assert len(e) <= len(m) * 0.36 + 200, f"edge budget: {len(e)} vs {len(m)}"
    passed += 1; print("PASS edge_budget")
    assert "OMEGA 42" in e and "alpha" in e, "edge must keep head/tail"
    passed += 1; print("PASS edge_keeps_edges")
    k = compress_keyword("a\nneedle 7\nb\nc\n" + "z\n" * 100, "needle 7", 0.35)
    assert "needle 7" in k, "keyword must keep matching line"
    passed += 1; print("PASS keyword_keeps_match")
    ret, kept = retention("foo BAR-9 baz", ["bar-9", "missing"])
    assert abs(ret - 0.5) < 1e-9 and kept == ["bar-9"], f"retention mis-scored {ret} {kept}"
    passed += 1; print("PASS retention_case_insensitive")
    sc, hit = answer_score("Q1: 20", [{"id": "a", "must": ["20"]}, {"id": "b", "must": ["77"]}])
    assert abs(sc - 0.5) < 1e-9 and hit == ["a"], f"answer score mis-scored {sc} {hit}"
    passed += 1; print("PASS answer_score_partial")
    assert len(compress_keyword("no terms here", "zzz", 0.5)) > 0, "keyword fallback must not be empty"
    passed += 1; print("PASS keyword_fallback")
    print(f"\nselftest: {passed} passed")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--arms", default="full,edge,keyword,summary,dsh")
    ap.add_argument("--cases", default="")
    ap.add_argument("--out", default=f"runs/{datetime.now().strftime('%Y%m%dT%H%M')}.jsonl")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    cases = load_cases()
    if a.cases:
        want = set(a.cases.split(","))
        cases = [c for c in cases if c["id"] in want]
    if a.list:
        for c in cases:
            print(f"{c['id']:9s} chars={len(c['material']):6d} facts={len(c['facts'])} ev={len(c['evidence'])}")
        return 0
    if a.run:
        run(cases, Path(a.out) if Path(a.out).is_absolute() else ROOT / a.out, a.arms.split(","))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
