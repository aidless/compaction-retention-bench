# X thread 后续（预注册复现失败，8 条中文 + 7 条英文）

> **已发布（2026-12-19）**：https://x.com/aidless123/status/2134261575230066718 （@aidless123，中文版 9 条；英文版未发）
>
> 用途：5 例主 thread 之后的「后续实验」发布稿。数字来自内部扩展线（未由本仓 verify.py 断言），
> 可对照 README「Related follow-up」与 docs/REPLICATION-LESSONS.md。

---

## 中文版

1/ 5 例那一版之后，这条线又跑了 50 例离线 + 40 例类型强化 + 3 批各 8 个全新案例的预注册复现。结论先说：**我们把自己想宣称的东西撤回了两次。**
2/ 第一轮：40 例池（5 轮），看 decision 类证据的逐字留存。40 例池上 summary2 对 edge +0.167 [0.012, 0.323] 过线，对 keyword +0.108 [−0.045, 0.264] 没过线 → 预注册主判据未满足，**撤回「摘要稳定优于关键词选择」**。第 4 轮曾临界通过（32 例 +0.190），第 5 轮反转（整体留存 0.150 vs 0.425/0.475）。
3/ 唯一在所有留一批次检验里都稳的是**最终答案词法事实分**（answer_score）。于是拿它做了 3 批全新 8 例的预注册确认：
   - 批 1：+0.264 [+0.153,+0.375] / +0.194 [+0.056,+0.319] ✓
   - 批 2：+0.056 [−0.028,+0.139] / +0.028 [−0.028,+0.097] ✗ 未复现
   - 批 3（格式稳健口径）：+0.125 [−0.028,+0.292] / −0.056 [−0.236,+0.111] ✗ 未复现
4/ 三批合并 24 例探索性仍正（+0.208/+0.130），但由批 1 驱动，不是确认性宣称。批 3 还换了模型通道（原模型不可用，预注册修订），读写条件不一致，合并更弱。
5/ 一次预注册过线只是**一个数据点**，不是定律。看到批 2 后把评分口径改成去 markdown/标点的版本，差异从 +0.056 升到 +0.139/+0.167——仅诊断，不改冻结判据；随后把这个稳健口径冻结预注册，批 3 仍未过。
6/ 功效是线索：批 1 vs 批 2 的 edge 差 0.208（置换 p=0.012）。按批 2 效应量，同样设计 8 例批对 edge/keyword 的功效约 18%/7% → 不再排同设计小批；要么更大 n，要么换任务状态级指标（CompAct-Bench 的状态扭曲 / Compact-Bench 的 recurring details）。
7/ 真正稳的结论是无聊的那个：**压缩有损**。50 例离线四臂留存 full 1.000 / summary 0.632 / keyword 0.561 / edge 0.413；真管线 50 例 summary2 0.684 vs official 0.450（Δ留存 +0.207 [0.062,0.337]），但最终答案事实分 Δ +0.020 [−0.063,0.100]，不显著。
8/ 全部预注册、数据、撤回记录在 repo 的 Related follow-up 与 docs/REPLICATION-LESSONS.md；5 例技能台读数未改。https://github.com/aidless/compaction-retention-bench

## English version

1/ After the 5-fixture bench we ran an internal 50-case line, a 40-case type-strengthened pool, and three pre-registered fresh 8-case batches. Bottom line first: **we retracted two of our own claims.**
2/ 40-case pool, decision-type verbatim retention: summary2 vs edge +0.167 [0.012, 0.323] (pass), vs keyword +0.108 [−0.045, 0.264] (fail) → primary criterion not met; **claim retracted**. Round 4 had narrowly passed (32 cases, +0.190); round 5 was adverse (overall retention 0.150 vs 0.425/0.475).
3/ The only thing stable across all leave-one-batch-out checks was the lexical answer score. We tested it on three fresh pre-registered 8-case batches:
   - batch 1: +0.264 [+0.153,+0.375] / +0.194 [+0.056,+0.319] ✓
   - batch 2: +0.056 [−0.028,+0.139] / +0.028 [−0.028,+0.097] ✗ not replicated
   - batch 3 (format-robust rule): +0.125 [−0.028,+0.292] / −0.056 [−0.236,+0.111] ✗ not replicated
4/ Pooled 24 cases exploratory is still positive (+0.208/+0.130) but driven by batch 1; not a confirmatory claim. Batch 3 also used an approved model-channel amendment (original models unavailable), so pooling is weaker.
5/ One pre-registered pass is a datapoint, not a law. After batch 2 we checked a format-robust scoring rule (strip markdown/punctuation): +0.056 → +0.139/+0.167, diagnostic only. We then pre-registered that rule for batch 3 — it also did not pass.
6/ Power was the tell: batch-1 vs batch-2 gap on edge = 0.208 (permutation p=0.012). With batch-2's effect size, an 8-case batch has ~18% power vs edge / ~7% vs keyword → no more same-design small batches; larger n or task-state-level metrics instead (CompAct-Bench state distortion; Compact-Bench recurring details).
7/ The robust finding is the boring one: **compaction is lossy.** 50-case offline four arms: retention full 1.000 / summary 0.632 / keyword 0.561 / edge 0.413. Real pipeline, 50 cases: summary2 0.684 vs official 0.450 (Δ retention +0.207 [0.062,0.337]), final-answer facts Δ +0.020 [−0.063,0.100] (not significant). All prereg, data and retractions: https://github.com/aidless/compaction-retention-bench (Related follow-up + docs/REPLICATION-LESSONS.md).
