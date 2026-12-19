#!/usr/bin/env python3
"""Validate claim-indexed reporting records (compaction-retention-bench/docs/CLAIM-INDEX-SPEC.md).

Usage:
  python3 scripts/claim_index_check.py <claims.json>
  python3 scripts/claim_index_check.py --selftest

Exit 0 = all records pass the receipt-completeness rules; 1 = at least one error.
The checker does NOT judge whether a claim is true; it checks that every claim is tied to
a design and that the status is consistent with the recorded outcome.
"""
import json
import sys

STATUS = {"confirmed", "null", "retracted", "exploratory", "descriptive"}
REQUIRED = ("id", "claim", "status", "evidence", "boundary")


def check_claim(c):
    errs = []
    cid = c.get("id", "?")
    if not isinstance(c.get("id"), str) or not c["id"].strip():
        errs.append(f"{cid}: missing id")
    if not isinstance(c.get("claim"), str) or not c["claim"].strip():
        errs.append(f"{cid}: missing claim")
    st = c.get("status")
    if st not in STATUS:
        errs.append(f"{cid}: status must be one of {sorted(STATUS)}")
    ev = c.get("evidence")
    if not (isinstance(ev, list) and ev and all(isinstance(x, str) and x.strip() for x in ev)):
        errs.append(f"{cid}: missing evidence (need >=1 path)")
    b = c.get("boundary")
    if not (isinstance(b, str) and b.strip()):
        errs.append(f"{cid}: missing boundary")
    d = c.get("design") or {}
    if not isinstance(d, dict):
        errs.append(f"{cid}: design must be an object")
        d = {}
    if st == "confirmed":
        if not d.get("prereg"):
            errs.append(f"{cid}: confirmed needs design.prereg")
        pt, ft = d.get("prereg_ts"), d.get("first_data_ts")
        if not pt or not ft:
            errs.append(f"{cid}: confirmed needs prereg_ts and first_data_ts")
        elif not (str(pt) < str(ft)):
            errs.append(f"{cid}: prereg_ts must be earlier than first_data_ts")
        if d.get("primary_met") is not True:
            errs.append(f"{cid}: confirmed requires primary_met == true")
        eff = d.get("effect") or {}
        ci = eff.get("ci")
        if not (isinstance(ci, list) and len(ci) == 2 and all(isinstance(x, (int, float)) for x in ci)):
            errs.append(f"{cid}: confirmed needs effect.ci with two numbers")
        else:
            direction = eff.get("direction", "positive")
            if direction == "positive" and not ci[0] > 0:
                errs.append(f"{cid}: confirmed needs CI lower bound > 0 (direction positive)")
            if direction == "negative" and not ci[1] < 0:
                errs.append(f"{cid}: confirmed needs CI upper bound < 0 (direction negative)")
    elif st in ("null", "retracted"):
        if not d.get("prereg"):
            errs.append(f"{cid}: {st} needs design.prereg")
        if d.get("primary_met") is not False:
            errs.append(f"{cid}: {st} requires primary_met == false")
        if st == "retracted":
            r = c.get("retraction")
            if not (isinstance(r, str) and r.strip()):
                errs.append(f"{cid}: retracted needs retraction pointer")
    return errs


def check_record(rec):
    claims = rec.get("claims") if isinstance(rec, dict) else None
    if not isinstance(claims, list) or not claims:
        return ["record needs a non-empty 'claims' list"]
    errs = []
    ids = set()
    for c in claims:
        if isinstance(c, dict) and c.get("id") in ids:
            errs.append(f"{c.get('id')}: duplicate id")
        if isinstance(c, dict):
            ids.add(c.get("id"))
        errs.extend(check_claim(c) if isinstance(c, dict) else ["claim must be an object"])
    return errs


def _base(status, **over):
    c = {
        "id": "x", "claim": "c", "status": status,
        "design": {}, "evidence": ["e"], "boundary": "b",
    }
    c.update(over)
    return c


def _confirmed():
    return _base("confirmed", design={
        "prereg": "p.md", "prereg_ts": "2026-01-01T00:00:00",
        "first_data_ts": "2026-01-01T00:00:01", "primary_met": True,
        "effect": {"delta": 0.1, "ci": [0.01, 0.2], "direction": "positive"}})


def selftest():
    cases = [
        ("good confirmed", _confirmed(), 0),
        ("confirmed primary_met false", _base("confirmed", design={
            "prereg": "p", "prereg_ts": "1", "first_data_ts": "2", "primary_met": False,
            "effect": {"ci": [0.01, 0.2]}}), 1),
        ("confirmed timestamps reversed", _base("confirmed", design={
            "prereg": "p", "prereg_ts": "2", "first_data_ts": "1", "primary_met": True,
            "effect": {"ci": [0.01, 0.2]}}), 1),
        ("confirmed CI includes zero", _base("confirmed", design={
            "prereg": "p", "prereg_ts": "1", "first_data_ts": "2", "primary_met": True,
            "effect": {"ci": [-0.01, 0.2]}}), 1),
        ("retracted missing retraction", _base("retracted", design={
            "prereg": "p", "primary_met": False}), 1),
        ("retracted good", _base("retracted", design={
            "prereg": "p", "primary_met": False}, retraction="r.md"), 0),
        ("missing evidence", _base("descriptive", evidence=[]), 1),
        ("missing boundary", _base("descriptive", boundary=""), 1),
        ("good descriptive", _base("descriptive"), 0),
        ("bad status", _base("maybe"), 1),
    ]
    bad = 0
    for name, claim, expect_fail in cases:
        errs = check_claim(claim)
        ok = (len(errs) > 0) == bool(expect_fail)
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else f" ({errs})"))
        bad += 0 if ok else 1
    # negative record-level test: empty claims
    if not check_record({"claims": []}):
        print("FAIL empty record accepted")
        bad += 1
    print(f"selftest: {len(cases) + 1 - bad}/{len(cases) + 1} passed")
    return 1 if bad else 0


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    if argv[1] == "--selftest":
        return selftest()
    with open(argv[1], encoding="utf-8") as f:
        rec = json.load(f)
    errs = check_record(rec)
    claims = rec.get("claims", []) if isinstance(rec, dict) else []
    for c in claims:
        if isinstance(c, dict):
            print(f"{c.get('id', '?')}: {c.get('status', '?')}")
    if errs:
        for e in errs:
            print("ERROR " + e)
        print(f"FAIL: {len(errs)} error(s) across {len(claims)} claims")
        return 1
    print(f"PASS: {len(claims)} claims, all tied to a design with evidence and boundary")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
