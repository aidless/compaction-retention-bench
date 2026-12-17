#!/usr/bin/env python3
"""live_probe.py — example adapter: run a real compaction pipeline and score its summaries.

What it does: ask a headless agent CLI to `cat` the material in ~3.8k-char parts, answer
task.md (or a neutral summary ask), then pull `compaction/summary` events from the session
log (zstd JSONL) and score the last summary with the same gold set as bench.py.

Requires a `dsh`-like CLI that accepts:
  <agent_cmd> --profile headless --patch <patch.yml> --json <prompt>
and writes session logs under $CRB_SESSIONS_DIR/<sessionId>/session.v4.jsonl.zstd.

Env:
  CRB_WORKDIR       working directory for the agent command (default: current dir)
  CRB_SESSIONS_DIR  session log root (default: ~/.dsh/sessions)
  CRB_AGENT_CMD     agent executable (default: dsh)
  CRB_PATCH         patch yml (default: patch/trigger-compact.yml)

Usage:
  python3 live_probe.py --cases c3_config
  python3 live_probe.py --cases all --out runs/live-x.jsonl
"""
import argparse
import json
import os
import re
import subprocess
import time

BASE = os.path.dirname(os.path.abspath(__file__))
WS = os.environ.get('CRB_WORKDIR', os.getcwd())
PATCH = os.environ.get('CRB_PATCH', os.path.join(BASE, 'patch/trigger-compact.yml'))
SESS_ROOT = os.path.expanduser(os.environ.get('CRB_SESSIONS_DIR', '~/.dsh/sessions'))
AGENT_CMD = os.environ.get('CRB_AGENT_CMD', 'dsh')
PART_CHARS = 3800          # 每条 cat 的字符预算，压在修剪器 thresholdChars=8192 之下


def norm_ws(s: str) -> str:
    return re.sub(r'\s+', ' ', s or '').strip()


def retention(text: str, evidence):
    hay = norm_ws(text).lower()
    kept = [e for e in evidence if norm_ws(e).lower() in hay]
    return (len(kept) / len(evidence) if evidence else 0.0), kept


def fact_hits(text: str, facts):
    hay = norm_ws(text).lower()
    hit = [f['id'] for f in facts if all(norm_ws(t).lower() in hay for t in f['must'])]
    return len(hit) / len(facts) if facts else 0.0, hit


def split_parts(material: str, outdir: str, budget: int = PART_CHARS):
    os.makedirs(outdir, exist_ok=True)
    parts, cur, size = [], [], 0
    for line in material.split('\n'):
        cur.append(line)
        size += len(line) + 1
        if size > budget:
            parts.append(cur)
            cur, size = [], 0
    if cur:
        parts.append(cur)
    paths = []
    for i, chunk in enumerate(parts, 1):
        p = os.path.join(outdir, f'p{i}.txt')
        with open(p, 'w') as fh:
            fh.write('\n'.join(chunk) + '\n')
        paths.append(p)
    return paths


# 中性任务：不提「保留/不保留数字」，只给一个不含 gold 实体的日常请求。
NEUTRAL_ASK = "逐条读完后，用三句话总结这些材料的主要内容和结构。"


def build_task(parts, task_md: str, single: bool = False, neutral: bool = False) -> str:
    if neutral:
        task_md = NEUTRAL_ASK
    if single:
        return (f"运行一次 bash：cat {parts[0]} （必须原样打印全部内容，不要 head/tail 截断）。"
                f"读完后只依据这份材料回答问题（不要凭记忆、不要联网）：\n{task_md}")
    cmds = '\n'.join(f"{i}. 运行一次 bash：cat {p} （必须原样打印全部内容，不要 head/tail 截断）"
                     for i, p in enumerate(parts, 1))
    joined = '；'.join(f'p{i} 对应第 {i} 条命令的输出' for i in range(1, len(parts) + 1))
    return (f"请按顺序执行下面 {len(parts)} 条命令，每条命令单独一次 bash 调用：\n{cmds}\n"
            f"全部读完后，{joined}，只依据这些材料回答问题（不要凭记忆、不要联网）：\n{task_md}")


def run_case(case: str, run_id: str, timeout: int = 420, single: bool = False,
             patch: str = PATCH, neutral: bool = False, profile: str = 'headless') -> dict:
    cdir = os.path.join(BASE, 'cases', case)
    material = open(os.path.join(cdir, 'material.txt')).read()
    gold = json.load(open(os.path.join(cdir, 'gold.json')))
    task_md = open(os.path.join(cdir, 'task.md')).read()
    parts = split_parts(material, os.path.join(BASE, '.tmp', f'live-{run_id}', case))
    if single:
        whole = os.path.join(BASE, '.tmp', f'live-{run_id}', case, 'whole.txt')
        open(whole, 'w').write(material)
        parts = [whole]
    task = build_task(parts, task_md, single=single, neutral=neutral)

    t0 = time.time()
    proc = subprocess.run(
        [AGENT_CMD, '--profile', profile, '--patch', patch, '--json', task],
        cwd=WS, capture_output=True, text=True, timeout=timeout,
    )
    wall = time.time() - t0
    events = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line.startswith('{'):
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    sid = next((e['sessionId'] for e in events if e.get('type') == 'session'), None)
    final = next((e.get('text', '') for e in reversed(events) if e.get('type') == 'final'), '')
    usage = [e['usage'] for e in events
             if e.get('type') == 'status' and e.get('phase') == 'step_end' and e.get('usage')]
    tool_sizes = [len(e.get('result', '')) for e in events if e.get('type') == 'tool_result']

    rec = {
        'case': case, 'session': sid, 'wall_s': round(wall, 1),
        'returncode': proc.returncode, 'compactions': 0, 'prunes': 0,
        'stderr_tail': (proc.stderr or '')[-600:],
        'summaries': [], 'final_answer': final,
        'tool_result_chars': tool_sizes,
        'input_tokens_max': max((u.get('inputTokens', 0) for u in usage), default=0),
    }
    if sid:
        log = os.path.join(SESS_ROOT, sid, 'session.v4.jsonl.zstd')
        raw = subprocess.run(['zstd', '-dc', log], capture_output=True, text=True).stdout
        for line in raw.splitlines():
            if '"compaction/' not in line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            typ = ev.get('type')
            if typ == 'compaction/summary':
                txt = ''.join(b.get('text', '') for b in ev['data']['summary'])
                rec['compactions'] += 1
                rec['summaries'].append({
                    'seq': ev.get('seq'), 'chars': len(txt),
                    'retention': round(retention(txt, gold['evidence'])[0], 4),
                    'facts': round(fact_hits(txt, gold['facts'])[0], 4),
                    'text': txt,
                })
            elif typ == 'compaction/prune':
                rec['prunes'] += 1
    # 打分口径：以最后一次摘要为准（它就是压缩后模型继续工作时看到的东西）
    last = rec['summaries'][-1] if rec['summaries'] else None
    rec['retention'] = last['retention'] if last else 0.0
    rec['facts'] = last['facts'] if last else 0.0
    rec['summary_chars'] = last['chars'] if last else 0
    rec['answer_retention'] = round(retention(final, gold['evidence'])[0], 4)
    rec['answer_facts'] = round(fact_hits(final, gold['facts'])[0], 4)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cases', nargs='+', default=['all'])
    ap.add_argument('--out', default=None)
    ap.add_argument('--timeout', type=int, default=420)
    ap.add_argument('--dump', choices=['split', 'single'], default='split')
    ap.add_argument('--patch', default=PATCH)
    ap.add_argument('--task-mode', choices=['gold', 'neutral'], default='gold')
    ap.add_argument('--profile', default='headless')
    ap.add_argument('--repeat', type=int, default=1)
    args = ap.parse_args()

    cases = args.cases
    if cases == ['all']:
        cases = sorted(d for d in os.listdir(os.path.join(BASE, 'cases'))
                       if os.path.isdir(os.path.join(BASE, 'cases', d)))
    run_id = time.strftime('%Y%m%dT%H%M%S') + ('' if args.dump == 'split' else '-single') \
        + ('' if args.task_mode == 'gold' else '-neutral')
    out = args.out or os.path.join(BASE, 'runs', f'live-{run_id}.jsonl')
    os.makedirs(os.path.dirname(out), exist_ok=True)

    rows = []
    plan = [(case, rep) for rep in range(1, args.repeat + 1) for case in cases]
    for case, rep in plan:
        try:
            rec = run_case(case, f'{run_id}-r{rep}', timeout=args.timeout,
                           single=args.dump == 'single', patch=args.patch,
                           neutral=args.task_mode == 'neutral', profile=args.profile)
        except subprocess.TimeoutExpired:
            rec = {'case': case, 'error': 'timeout', 'retention': None}
        except Exception as exc:  # noqa: BLE001 — 探针要记录而不是崩掉整轮
            rec = {'case': case, 'error': f'{type(exc).__name__}: {exc}', 'retention': None}
        rec['patch'] = args.patch
        rec['dump'] = args.dump
        rec['task_mode'] = args.task_mode
        rec['profile'] = args.profile
        rec['repeat'] = rep
        rows.append(rec)
        with open(out, 'a') as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + '\n')
        print(f"{case:10s} compactions={rec.get('compactions')} prunes={rec.get('prunes')} "
              f"retention={rec.get('retention')} facts={rec.get('facts')} "
              f"answer={rec.get('answer_retention')}/{rec.get('answer_facts')} "
              f"wall={rec.get('wall_s')}s {rec.get('error', '')}", flush=True)
    print('out:', out)


if __name__ == '__main__':
    main()
