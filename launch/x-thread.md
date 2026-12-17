# X thread（中文版，8 条）

1/ 我把 Agent 的上下文压缩逐条对了一遍：5 个脱敏案例，同一套 gold 证据短语 + gold 事实，分开测「留存率」和「答案分」。repo + 原始数据都放出去了。
2/ 一次性压缩臂，同一 ~35% 材料预算：首尾截断留存 0.5667；关键词选行 0.7633；LLM 分块摘要 0.7033；生产压缩提示词原样复刻只留 0.4167。
3/ 但 0.4167 只是下界——它没给任务上下文。把同一套 gold 接上真实压缩管线（会话里有一件正在做的事），首轮 5 例摘要留存 0.6933、答案事实 0.8333；只看真被压到的 4 例，留存 0.8667。
4/ 单次读数会骗人。同样 5 例跑 4 轮，轮均值 0.6933 / 0.7333 / 0.6667 / 0.6，均值的均值 0.6733，区间 0.6–0.7333。其中一道代码题三次重复里从 1.0 掉到 0.3333。
5/ 修剪器是摘要之前独立的一层损失。同一段材料分 3 段喂：prune 0 次，留存 0.8；一次喂整段：prune 2 次，留存 0.4。你以为是摘要丢的，其实是工具输出先被砍了。
6/ 默认参数下压缩几乎不触发：1M 窗口 + thresholdRatio 0.8 → 阈值 800,000 token。本轮得覆盖成 0.032 / headroom 1000 / retain 0.004 才真的压起来。
7/ 边界：5 例、1.7k–13k 字符、单机、同一人的工作区；摘要臂与答案臂模型快照不同（已知混杂）；只测逐字留存，不测改写层。当方向性读数，不当榜单。
8/ 代码 MIT + 数据 CC BY 4.0。`python3 bench.py --selftest`（不联网）→ `python3 verify.py --selftest`（19 条断言复算本文所有数字）。欢迎把你 scaffold 的压缩结果按同一 schema 提 issue。repo：https://github.com/aidless/compaction-retention-bench

---

# X thread（English version, 7 posts）

1/ I measured context compaction on agent scaffolds with 5 de-identified fixtures. Two separate scores: verbatim evidence retention, and answer score (gold facts hit). Repo + all curated data: https://github.com/aidless/compaction-retention-bench
2/ One-shot arms, same ~35% material budget: edge 0.5667, keyword 0.7633, LLM chunk summary 0.7033, production prompt replica 0.4167 retention.
3/ 0.4167 is a LOWER BOUND — it has no task context. Hooking the real compaction pipeline with a live task: first run 0.6933 retention, 0.8333 answer facts; on the 4 cases that were actually compressed: 0.8667.
4/ Single scans lie. 4 runs of the same 5 fixtures: run means 0.6933 / 0.7333 / 0.6667 / 0.6 (mean of means 0.6733, range 0.6–0.7333). One code case fell from 1.0 to 0.3333 across repeats.
5/ The pruner is a separate loss layer BEFORE summarization. Same prose fixture: split into 3 parts → 0 prunes, retention 0.8; fed whole → 2 prunes, retention 0.4.
6/ Compaction rarely fires under defaults: 1M window + thresholdRatio 0.8 → threshold 800,000 tokens. We had to override (0.032 / headroom 1000 / retain 0.004) to trigger it.
7/ Limitations: 5 fixtures (1.7k–13k chars), one workspace, small n, known model-snapshot confound, lexical retention only. Directional, not a leaderboard. Code MIT, data CC BY 4.0. Verify numbers: `python3 verify.py --selftest` (19 checks).
