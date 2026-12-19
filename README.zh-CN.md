# compaction-retention-bench（压缩留存验收台）

Repo: <https://github.com/aidless/compaction-retention-bench>

> **兄弟仓库：**[aidless/context-retention-bench](https://github.com/aidless/context-retention-bench)
> 是同一批 5 个案例、同一轮 25 cells 一次性实验的另一个独立整理版本，只覆盖一次性压缩臂；
> 本仓库额外包含生产 split-feed 真管线、修剪器消融、重复性四轮、`verify.py` 断言与展示页。

一个很小、可复现的**Agent 上下文压缩验收台**：同一批 5 个脱敏案例、同一个 ~35% 材料预算，
分开测两件事：

1. **证据留存率**：gold 证据短语是否逐字活下来；
2. **答案分**：只给压缩后的上下文，模型还能不能答对 gold 事实。

成本同时记三种口径：材料字符 → 压缩后材料 → 请求 prompt token。

> 这不是厂商榜单，是用 5 个真实会话材料整理出的工作台式测量；样本小、单机、单次多，读数只当方向性信号。

![演示：bench 列表、自测、verify](docs/demo.gif)

![结果图](docs/results.png)

## 核心读数（2026-12-16，5 例）

完整表由 `python3 report.py` 从 `results/` 重算；`python3 verify.py --selftest` 复核并断言本文引用的每个数字（19 条）。

### 一次性压缩臂（同 ~35% 材料预算）

| 臂 | n | 留存率 | 答案分(词法) | 答案分(裁判) | 材料比 |
|---|---|---|---|---|---|
| full（不压） | 5 | 1.0 | 0.9333 | 1.0 | 1.0 |
| edge（首尾截断） | 5 | 0.5667 | 0.4667 | 0.5667 | 0.3551 |
| keyword（关键词行） | 5 | 0.7633 | 0.5833 | 0.65 | 0.2473 |
| summary（LLM 分块摘要） | 5 | 0.7033 | 0.7 | 0.7667 | 0.2925 |
| dsh（生产提示词复刻，无任务上下文） | 5 | 0.4167 | 0.3333 | 0.3333 | 0.3499 |

### 真压缩管线（DSH，split 喂料，带任务上下文）

| 轮 | n | 摘要留存 | 摘要事实 | 答案留存 | 答案事实 |
|---|---|---|---|---|---|
| split-1 | 5 | 0.6933 | 0.7333 | 0.4533 | 0.8333 |
| split-r3 第1次 | 5 | 0.7333 | 0.7333 | 0.6167 | 0.9333 |
| split-r3 第2次 | 4 | 0.6667 | 0.6667 | 0.5708 | 0.8542 |
| split-r3 第3次 | 5 | 0.6 | 0.7333 | 0.4433 | 0.8667 |

4 轮均值的均值 **0.6733**，区间 **0.6–0.7333**。首轮 split-1 全 5 例留存 0.6933；只看真被压到的 4 例
（c5 未被压，留存 0）是 **0.8667**。

**值得引用的四条**

- 提示词复刻臂的 0.4167（无任务上下文）只是**下界**，不是生产值；接上真管线后同一 gold 集升到 0.6933 / 0.8667。
- 轮间方差是真的：c1_code 在三次重复里从 1.0 掉到 0.3333——不要引单次扫描。
- 修剪器是摘要之前的独立损失层：c2_prose 一次性喂整段（4,000 字切块前先被裁）留存 0.4、prune 2 次；
  分 3 段喂（每段压在 8,192 字符阈值下）留存 0.8、prune 0 次。
- 1M 窗口 + 默认 `thresholdRatio 0.8` 的触发阈值是 800,000 token：这批 2–14k 字符的案例默认压不到，
  必须覆盖触发参数（本次用 `thresholdRatio 0.032`、`headroomTokens 1000`、`retainRatio 0.004`）。

## 快速开始

```bash
python3 bench.py --selftest          # 压缩器/打分自测，不联网
python3 bench.py --list              # 案例、大小、gold 数
python3 bench.py --run --arms full,edge,keyword   # 需要 OpenAI 兼容端点

python3 verify.py --selftest         # 从 results/ 复算并断言所有引用数字
python3 report.py                    # 重建 RESULTS.md
```

环境变量：`COMPACTION_GATEWAY`（OpenAI 兼容 `/chat/completions` URL）、`COMPACTION_MODEL`（答案/裁判）、
`COMPACTION_SUMMARY_MODEL`（摘要/复刻臂）、`OPENAI_API_KEY`（可选 Bearer）。

## 边界

- 5 个案例、多为短材料（1.7k–13k 字符）、来自同一人的工作区，不代表通用负载。
- n 小、方差大；未做配对置信区间。
- 原 bench 中摘要臂与答案/裁判臂用了不同模型快照（已知混杂，README 已注明）。
- 生产探针是特定 scaffold 的（DSH 压缩管线）；留存只测逐字命中，不测同义改写层。
- 相关学术工作：[CompAct-Bench](https://arxiv.org/abs/2611.25673) 及其
  [榜单](https://compaction-eval.github.io/CompAct-Bench/)；协议参考 `arXiv:2612.22551`。
  本仓库是实践者补充（小、自助、生产路径），不替代它们。

## 相关后续（内部扩展线，未并入本仓）

对外短版：[`docs/REPLICATION-LESSONS.md`](docs/REPLICATION-LESSONS.md)（三批预注册复现经过与撤回）；
配套 thread 文案：[`launch/x-thread-followup.md`](launch/x-thread-followup.md)。
claim-indexed 报告一页规范与 worked example：[`docs/CLAIM-INDEX-SPEC.md`](docs/CLAIM-INDEX-SPEC.md)、[`docs/claims.compaction-followup.json`](docs/claims.compaction-followup.json)。

同一研究线的更大内部评测（50 例全量 + 决策/约束类型强化五轮 40 例池）报告了 95% cluster
bootstrap 区间：40 例池中 `summary2`（五轮合并）相对 `edge` 的 decision 类逐字留存
Δ **+0.167 [0.012, 0.323]**（过线），相对 `keyword` **+0.108 [−0.045, 0.264]**（未过线）。
预注册主判据因此未满足：**撤回**「summary2 在 decision 类稳定优于 keyword 选择」的宣称
（此前 32 例池曾以 +0.190 [0.017, 0.356] 临界过线；第五轮对 summary2 不利，整体留存
0.150，edge 0.425 / keyword 0.475）。这些数字来自独立夹具（`evals/compaction-retention`），
**不由**本仓 `verify.py` 断言；本仓 5 例读数与判据不变。

敏感性跟进显示：40 例池的 decision 逐字留存结论留一批次/留一案例都不稳，而 `answer_score`
（最终答案的词法事实命中分）的 summary2 优势在留一批次检查下全部稳健（对 edge 下界
≥ +0.090、对 keyword ≥ +0.132，n=40）。随后 8 个全新案例（t41–t48，固定规则选样，
2026-12-19 采集前预注册）确认了 `answer_score`：summary2 相对 edge
**+0.264 [+0.153, +0.375]**，相对 keyword **+0.194 [+0.056, +0.319]**（配对 95%
cluster bootstrap CI，n=8，两个下界均 > 0）。该批逐字留存差异不显著（对 edge
+0.100 [−0.092, 0.300]、对 keyword +0.050 [−0.117, 0.208]）。

**第二批独立复核（t49–t56，采集前预注册）未复现**：summary2 相对 edge
**+0.056 [−0.028, +0.139]**、相对 keyword **+0.028 [−0.028, +0.097]**（n=8，两个 CI
均跨 0）。采集期间 answer 模型返回 HTTP 402（`insufficient_balance`），按预注册修订
将 t55–t56 的 24 cells 改用同一 DeepSeek-V4.1-Flash-1214 checkpoint 的 ModelScope 路由重采，
t49–t54 保持原路由；预先写定的仅 opendesign 敏感性（t49–t54，n=6）同样未过线
（对 edge +0.056 [−0.019, +0.148]、对 keyword +0.019 [0.000, +0.056]）。把两批合并
16 例做探索性分析仍为正（对 edge +0.160 [+0.076, +0.243]、对 keyword
+0.111 [+0.028, +0.201]），但由第一批驱动。**撤回「answer_score 优势可泛化」的宣称**，
第一批结果只作为一次单独确认。只读跟进显示词法答案分对格式敏感：对答案与 must token
同时去掉 markdown/标点后，第二批 summary2 − edge 从 +0.056 升到 +0.139/+0.167（仅诊断，
预注册判据仍未满足）；两批 edge 差 0.208（置换 p=0.012）。若第三批真实效应接近第二批，
8 例第三批对 edge/keyword 的功效约 18%/7%，因此不再追加同设计小批次。随后第三批
（t57–t64，采集前预注册）改用格式稳健评分口径（去 markdown/标点/空白，只留 Unicode
字母数字），且因原模型不可用经批准做模型通道修订（answer/judge=`commandcode/deepseek/deepseek-v4.1-flash`，
summary=`opencode-zen-free/deepseek-v4.1-flash-free`）；该批**也未通过**：稳健分 summary2 对 edge
**+0.125 [−0.028, +0.292]**、对 keyword **−0.056 [−0.236, +0.111]**（n=8，均跨 0）；
严格分 +0.125 [0.000, +0.236] / −0.014 [−0.153, +0.125]；summary2 整体留存 0.042，且有
7 个压缩失败块。三批合并 24 例探索性稳健分对 edge +0.208 [+0.111, +0.310]、对 keyword
+0.130 [+0.023, +0.241]，由第一批驱动，不是确认性宣称。三批合看，summary2 的答案分优势
未被确认（第一批单次确认、第二批未复现、第三批稳健口径未通过）；不再追加同设计小批次，
预注册、数据与文档原样保留。假设来自 40 例池的事后观察，已撤回的 decision 逐字留存宣称
保持撤回。这些数字同样**不由**本仓 `verify.py` 断言。

## 许可

代码 MIT；数据、案例与文本 CC BY 4.0，见 [LICENSE](LICENSE)。
