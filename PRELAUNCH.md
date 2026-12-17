# Pre-launch checklist — compaction-retention-bench

Run the automated gate: `python3 prelaunch_check.py` (exit 0 = local checks pass); prove the
leak detector can fire: `python3 prelaunch_check.py --prove-red`.

## Automated checks — all PASS (2026-12-17)

| # | check | result |
|---|---|---|
| 1 | `bench.py --selftest` | PASS — 6 passed |
| 2 | `verify.py --selftest` | PASS — 19 passed |
| 3 | `RESULTS.md` regenerates byte-identical | PASS |
| 4 | leak scan (personal paths / credential patterns / internal provider name) | PASS — 0 hits in tracked files |
| 5 | YAML parse (CI, Pages, issue config, patch) | PASS |
| 6 | site local asset refs exist + site/assets match source files (sha256) | PASS |
| 7 | fresh `git archive HEAD` copy passes bench + verify | PASS |
| 8 | `prelaunch_check.py --prove-red` (leak regexes fire on bad samples) | PASS — 3/3 |

Browser render check (Playwright + system Chrome): desktop 1280px and mobile 390px full-page
screenshots; `document.styleSheets.length = 1`, `overflowX = false`, no pageerror, anchor nav works.
Screenshots live in `.shots/` (git-ignored).

## Manual gates

1. [x] Replace `<link>` / `<链接>` placeholders in `launch/*.md` → https://github.com/aidless/compaction-retention-bench (commit 18ceaab).
2. [x] Public repo created and `main` pushed: https://github.com/aidless/compaction-retention-bench
3. [x] Pages enabled (build_type=workflow); live: https://aidless.github.io/compaction-retention-bench/ (200; footer links derive to the repo; no console errors, overflowX false in live browser check).
4. [x] Both GitHub runs green at 2026-12-17T06:46Z: ci (success), pages (success).
5. [ ] Post in order: X thread (Chinese or English), HN Show HN, Reddit r/LocalLLaMA, Douyin/Xiaohongshu video + caption.
6. [ ] After 72h: record impressions / comments / issues against the 14-day continue-or-stop criteria.

### Superseded old gate notes (kept for history)
5. [ ] Post in order: X thread (Chinese or English), HN Show HN, Reddit r/LocalLLaMA, Douyin/Xiaohongshu video + caption.
6. [ ] After 72h: record impressions / comments / issues against the 14-day continue-or-stop criteria.

## Known non-blockers

- `127.0.0.1:3425` appears as the default OpenAI-compatible endpoint in `bench.py` / `README.md` (config, not a credential).
- `cases/c1_code/material.txt` contains a fixture line `api_key: ollama` (local Ollama placeholder, not a secret).
- `patch/trigger-compact.yml` intentionally uses `YOUR_PROVIDER_ID` / `YOUR_SUMMARY_MODEL_ID` placeholders.
- Pages is deployed from `site/` only; footer repo links are derived by JS on `<owner>.github.io/<repo>/` and stay `#` under a custom domain unless edited.
