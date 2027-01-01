# 核心论文拆解：技能发现、蒸馏、进化与配对评测

面向 skill-hunter（盗贼的极意：通用开源元技能）。本文与 [literature-review-skills.md](literature-review-skills.md) 配套：那篇拆的是开源仓库里的技能机制，这篇拆的是 7 篇学术论文。两篇都服务于 [methodology.md](methodology.md) 里的六步闭环：发现 → 拆解 → 比较 → 适配 → 隔离验证 → 人工准入。方法本身不依赖 tez-loop。

## 0. 核对方式与引用边界

- 2027-01-01 15:32 UTC 用 arXiv 导出 API 一次取回 7 篇的元信息（HTTP 200，22847 字节）：

  ```bash
  curl -sSL "https://export.arxiv.org/api/query?id_list=2305.16291,2308.10144,2409.07429,2504.07079,2507.19457,2602.12670,2608.14036&max_results=10"
  ```

  第一次用 `http://` 请求返回 301 和空响应体，改成 `https://` 并加 `-L` 后成功。
- 随后逐篇 `curl -sSL https://arxiv.org/abs/<id>`，7 个摘要页都返回 200，页面里的 `citation_title` 与 API 标题一致。
- 标题、首版提交日期、版本号、作者和 comment 字段都来自 API 的 `<title>`、`<published>`、`<id>`、`<author>`、`<arxiv:comment>`。
- **本文只引用摘要里的内容。** 正文、附录和代码都没有读。摘要里没给的指标一律写“未在摘要公开”，不做推测。“对 skill-hunter 的约束”这一栏属于推论，推论部分会单独标出。

## 1. 总览对比表

“闭环段”指 skill-hunter 六步中这篇论文能提供依据的那几步。

| 论文 | arXiv（首版日期 / 核对版本） | 核心机制（据摘要） | 覆盖闭环段 | 局限 / 空白（相对 skill-hunter） |
|---|---|---|---|---|
| Voyager: An Open-Ended Embodied Agent with Large Language Models | [2305.16291](https://arxiv.org/abs/2305.16291)（2023-05-25 / v2） | 自动课程 + 可执行代码技能库（存储与检索）+ 结合环境反馈、执行错误和自我验证的迭代提示 | 发现、拆解、隔离验证（自验证） | 只在 Minecraft；技能由 agent 自己探索产生，不从外部仓库获取；摘要称“without human intervention”，没有人工准入 |
| ExpeL: LLM Agents Are Experiential Learners | [2308.10144](https://arxiv.org/abs/2308.10144)（2023-08-20 / v3，AAAI-24） | 从训练任务中收集经验，用自然语言提取 insight；推理时回忆 insight 和过往经验，不更新参数 | 拆解（经验→insight） | 摘要没有给出具体数字，只说性能随经验积累持续提升；经验来自自身任务，不来自外部 |
| Agent Workflow Memory (AWM) | [2409.07429](https://arxiv.org/abs/2409.07429)（2024-09-11 / v1） | 从过往轨迹归纳常复用的 routine（workflow），有选择地提供给 agent；支持离线（训练样例）和在线（测试查询中即时归纳） | 拆解、适配（选择性提供） | 只在 web 导航（Mind2Web、WebArena）上评测；workflow 来自自身轨迹 |
| SkillWeaver: Web Agents can Self-Improve by Discovering and Honing Skills | [2504.07079](https://arxiv.org/abs/2504.07079)（2025-04-09 / v1） | 面对新网站：自主发现技能 → 执行练习 → 把练习经验蒸馏成 API；迭代扩充即插即用 API 库；强 agent 合成的 API 可迁移给弱 agent | 发现、拆解、隔离验证（练习）、适配（跨 agent 迁移） | 只限网站交互；技能来自自主探索；摘要没有提到人工审核 |
| GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning | [2507.19457](https://arxiv.org/abs/2507.19457)（2025-07-25 / v2，ICLR 2026 Oral） | 采样轨迹（推理、工具调用、工具输出）→ 自然语言反思诊断问题 → 提出并测试 prompt 更新 → 从自身尝试的 Pareto 前沿合并互补经验 | 比较、适配（反射式改写）、验证 | 优化对象是系统内已有的 prompt，不引入外部机制；摘要没有提到人工审核 |
| SkillsBench: Benchmarking How Well Agent Skills Work Across Diverse Tasks | [2602.12670](https://arxiv.org/abs/2602.12670)（2026-02-13 / v4） | 87 个任务、8 个领域，每个任务配 curated Skills 和确定性 verifier；在 no-Skills 与 curated-Skills 两种条件下做配对评测 | 隔离验证（配对对照）、比较 | 测的是人工整理好的 Skills，不覆盖“从外部找到并适配”的过程；摘要没有说明隔离方式 |
| Demystifying Agent Skills: Why They Work-Until They Don't | [2608.14036](https://arxiv.org/abs/2608.14036)（2026-08-14 / v1） | 受控实验 + 配对轨迹分析，分离表示、结果标注、检索难度和跨框架鲁棒性的影响；得到 3 大类、12 种 skill-use mode 的分类 | 发现（检索瓶颈）、拆解（为何有效）、验证（失败模式） | 研究的是技能为何有效，不提供技能获取或准入流程 |

### 1.1 摘要中公开的数字

以下均为摘要原文中的数字，未换算、未补充。

| 论文 | 摘要给出的结果 | 摘要未公开 |
|---|---|---|
| Voyager | 与 prior SOTA 相比：独特物品多 3.3x，移动距离长 2.3x，解锁关键科技树里程碑最多快 15.3x；能在新世界用已学技能库从零解决新任务 | 技能库规模、检索准确率 |
| ExpeL | 无具体数字 | 所用 benchmark、成功率、提升幅度 |
| AWM | 相对成功率提升：Mind2Web 24.6%，WebArena 51.1%；减少 WebArena 成功任务的步数；在线 AWM 在跨任务/网站/领域评测中超出基线 8.9–14.0 个绝对点；两个 benchmark 合计 1000+ 任务、200+ 领域 | 步数减少的具体幅度 |
| SkillWeaver | 相对成功率提升：WebArena 31.8%，真实网站 39.8%；强 agent 合成的 API 让弱 agent 在 WebArena 上最多提升 54.3% | API 库规模、练习次数 |
| GEPA | 六个任务上平均超过 GRPO 6%，最多 20%，rollout 最多少 35x；超过 MIPROv2 10% 以上（如 AIME-2025 准确率 +12%） | 每轮反思的成本 |
| SkillsBench | 18 种 model-harness 配置；平均通过率从 33.9% 升到 50.5%（+16.6 pp，归一化增益 25.5%）；各配置增益 +4.1 到 +25.7 pp；不超过 3 个模块的 focused Skills 好于更大或穷举式的技能包；小模型加 Skills 能追平不加 Skills 的大模型 | 各领域分项结果、verifier 的实现 |
| Demystifying | 规范化 8,135 条试验记录，从 240 条开放编码记录中保留 238 个有效唯一标签；匹配比较中 Skills 比 Workflow Memory 高 6.06 分；procedural anchoring 占技能案例 65.7%，explicit knowledge injection 占 4.5%；技能池从 5 扩到 100 时，actual-use precision 从 29.6% 降到 3.3% | 12 种 mode 的完整列表、所用 benchmark 名称 |

## 2. 逐篇拆解

每篇先写摘要里的事实，再写对 skill-hunter 的约束。约束一栏是推论。

### 2.1 Voyager（2305.16291）

- 事实：技能存成**可执行代码**，可以存储和检索。摘要称这些技能“temporally extended, interpretable, and compositional”，能缓解灾难性遗忘。程序改进依靠三种信号：环境反馈、执行错误和自我验证。开源地址为 https://voyager.minedojo.org/。
- 约束（推论）：skill-hunter 带回的机制应尽量落成可执行产物（脚本、检查、命令），而不是散文。隔离验证时把执行错误和环境反馈都记进证据，与 methodology 第 5 步“记录命令、退出码和结果”一致。

### 2.2 ExpeL（2308.10144）

- 事实：从训练任务中收集经验，用自然语言提取知识；推理时回忆 insight 和过往经验。摘要强调不需要更新参数，因为 GPT-4、Claude 等模型只能通过 API 调用。
- 约束（推论）：拆解产物应写成自然语言 insight 加具体实例（对应仓库里的文件路径和 SHA），这样目标工作流不改模型也能用。摘要没有给出数字，本文不引用 ExpeL 的效果量级。

### 2.3 Agent Workflow Memory（2409.07429）

- 事实：归纳“commonly reused routines”，并**有选择地**提供给 agent。既可以离线从训练样例归纳，也可以在线从测试查询即时归纳。训练和测试的任务分布差距越大，在线 AWM 领先基线越多（8.9 到 14.0 个绝对点）。
- 约束（推论）：拆解时只保留反复出现的 routine。这与 [literature-review-skills.md](literature-review-skills.md) 中 pstack `automate-me`（在 2 片以上出现才算高置信）和 `correct`（一类错误出现两次才算数）的做法一致。适配时按任务选择性注入，不把整个库塞进上下文。

### 2.4 SkillWeaver（2504.07079）

- 事实：面对新网站，按“发现 → 练习执行 → 蒸馏成 API”循环迭代。产物是轻量、即插即用的 API。强 agent 合成的 API 能迁移给弱 agent。
- 约束（推论）：这是 7 篇里结构上最接近 skill-hunter 前半段的一篇。可以借鉴的点是：一个机制在沙箱里至少实跑过一次（“练习”）才能进入蒸馏和提案。它的技能来源是自主探索的环境，skill-hunter 的来源是外部开源仓库，这一差异见第 4 节 Gap 1。

### 2.5 GEPA（2507.19457）

- 事实：对含一个或多个 LLM prompt 的系统，采样轨迹后用自然语言反思诊断问题，提出并测试 prompt 更新，再从自身尝试的 **Pareto 前沿**合并互补经验。代码：https://github.com/gepa-ai/gepa 。
- 约束（推论）：适配出多个候选版本时，不只按单一总分选最优，而要保留在不同任务上各有优势的版本，再合并它们的经验。每次改写都要附上“这条轨迹哪里出错”的自然语言诊断，作为提案理由。

### 2.6 SkillsBench（2602.12670）

- 事实：每个任务配 curated Skills 和**确定性 verifier**，在 matched no-Skills / curated-Skills 条件下配对评测。不超过 3 个模块的 focused Skills 好于更大或穷举式的技能包。摘要结论是“paired evaluation as the foundation for rigorous measurement of Skill efficacy”。
- 约束（推论）：eval-protocol 应以配对对照为默认做法：同一组任务、同一个 model-harness 配置，只改变“是否引入该机制”。判定用确定性 verifier（如退出码、脚本断言），不靠模型自评。每次只引入少量模块，与 methodology “一次只带一个机制”一致。

### 2.7 Demystifying Agent Skills（2608.14036）

- 事实：技能主要通过把嘈杂轨迹变成 **procedural anchor** 来稳定执行（65.7%），而不是注入缺失的事实（4.5%）。检索是独立的瓶颈：技能池从 5 扩到 100 时，actual-use precision 从 29.6% 降到 3.3%。易混淆的干扰项会损害离线识别，但下游成功率保持稳定；“exact ground-truth invocation is neither sufficient nor necessary”。失败来自假设脆弱、上下文不兼容或适配不足。
- 约束（推论）：(1) 候选池越大，检索越不准，发现阶段要先降噪，把候选压到小池子再交给拆解。(2) 评测不能只看“是否调用了正确的技能”，要看下游结果。(3) 它总结的三种失败原因正好对应 skill-hunter 的拆解和适配：拆解时写清前提条件（防脆弱假设），适配时对照目标上下文（防不兼容），验证时在目标上实跑（防适配不足）。

## 3. 按闭环维度提炼的设计约束

下表每条约束都注明依据。依据是论文摘要或 [literature-review-skills.md](literature-review-skills.md) 中核对过的文件。“写入位置”指建议落到 skill-hunter 的 `SKILL.md` 还是 eval-protocol。这两份文件目前都还没有写，本表是它们的输入。

### 3.1 发现与检索降噪

| # | 约束 | 依据 | 写入位置 |
|---|---|---|---|
| D1 | 交给拆解阶段的候选池要小：先按目标问题过滤，再逐个拆解，不要一次比较大量候选 | Demystifying：池从 5 到 100，precision 从 29.6% 降到 3.3% | SKILL.md 发现步 |
| D2 | 候选按“解决什么问题”检索，不只按名称或描述匹配；易混淆的候选并排列出，由比较步区分 | Demystifying：易混淆干扰项损害离线识别 | SKILL.md 发现步 |
| D3 | 每个候选记录来源仓库、SHA、路径；优先读可机器解析的索引（如 agentskills.io discovery `index.json`） | methodology 溯源规则；literature-review-skills 第 5.2 节 | SKILL.md 发现步 |

### 3.2 机制拆解与蒸馏

| # | 约束 | 依据 | 写入位置 |
|---|---|---|---|
| M1 | 拆解产物优先写成 procedural anchor（步骤、命令、检查），事实性知识放次要位置 | Demystifying：procedural anchoring 65.7%，knowledge injection 4.5% | SKILL.md 拆解步 |
| M2 | 能执行的部分落成可执行产物（脚本、检查），并在沙箱实跑一次后才进入提案 | Voyager 可执行代码技能库；SkillWeaver“练习后蒸馏” | SKILL.md 拆解步 |
| M3 | 只提取反复出现的 routine；单次出现的做法记为低置信 | AWM 归纳“commonly reused routines”；pstack `automate-me`、`correct` | SKILL.md 拆解步 |
| M4 | 每个机制写明前提假设和不适用的上下文 | Demystifying：失败来自脆弱假设和不兼容上下文 | SKILL.md 拆解步 |
| M5 | 一次提案不超过 3 个模块 | SkillsBench：≤3 模块的 focused Skills 好于大包 | SKILL.md 适配步 |

### 3.3 反射式进化

| # | 约束 | 依据 | 写入位置 |
|---|---|---|---|
| R1 | 验证失败后，先用自然语言写出失败轨迹的诊断，再改适配版本；诊断附在提案里 | GEPA 的反思诊断；ExpeL 的自然语言 insight | SKILL.md 适配步 |
| R2 | 多个适配版本按任务逐项比较，保留在不同任务上各有优势的版本（Pareto），不只取总分最高者 | GEPA Pareto 前沿合并 | eval-protocol |
| R3 | 进化信号包括执行错误、环境反馈和 verifier 结果，三者都记录 | Voyager 迭代提示的三种信号 | eval-protocol |
| R4 | 反思可以自动进行，但合入目标仍需人工批准 | 7 篇摘要都没有人工准入步骤；methodology 第 6 步 | SKILL.md 准入步 |

### 3.4 配对对照评测

| # | 约束 | 依据 | 写入位置 |
|---|---|---|---|
| E1 | 默认做配对评测：同一任务集、同一 model-harness 配置，只改“是否引入该机制” | SkillsBench matched no-Skills / curated-Skills | eval-protocol |
| E2 | 判定用确定性 verifier（退出码、脚本断言），不用模型自评 | SkillsBench deterministic verifiers | eval-protocol |
| E3 | 结论看下游结果，不看是否命中“正确”技能 | Demystifying：exact invocation “neither sufficient nor necessary” | eval-protocol |
| E4 | 报告按配置分别列出增益，不只给平均值 | SkillsBench：各配置增益从 +4.1 到 +25.7 pp | eval-protocol |
| E5 | 评测环境与用户实际环境隔离（worktree、容器等），并记录隔离方式 | methodology 第 5 步；literature-review-skills Gap 3 | eval-protocol |

## 4. 学术研究与通用元技能之间的 Gap

skill-hunter 的链路是：跨外部仓库猎取 → 拆解 → 适配任意目标工作流 → 隔离验证 → 人工准入。对照这条链路，7 篇摘要留下以下空白。

1. **技能来源都是自身经验，不是外部仓库。** Voyager、ExpeL、AWM、SkillWeaver 的技能都来自 agent 自己的探索或轨迹。GEPA 优化的是系统内已有的 prompt。SkillsBench 用的是人工整理好的 Skills。没有一篇研究“读别人的开源仓库，从中提取机制”。这与 [literature-review-skills.md](literature-review-skills.md) Gap 6（自进化只看内部信号）相同。
2. **适配对象是固定环境，不是任意目标工作流。** 各篇的评测环境都是给定的：Minecraft、web 导航 benchmark、固定任务集。SkillWeaver 的跨 agent 迁移仍在同一批网站上。Demystifying 指出“insufficient adaptation”是失败原因之一，但摘要没有给出适配方法。把机制改写进目标的工具、目录结构和约定，这一步目前没有学术依据，只能参照 pstack `create-verification-skill` 的仓库画像五问。
3. **配对评测的前提是已有 verifier，目标工作流往往没有。** SkillsBench 的每个任务都配了确定性 verifier。真实目标工作流不一定有现成的测试或检查。skill-hunter 需要先为目标确定判定标准，这一步在 7 篇摘要里都没有涉及。
4. **没有人工准入和溯源。** Voyager 明确写“without human intervention”，其余摘要也没有提到审核、许可证或来源记录。对在用户真实环境中改动的元技能来说，人工准入和 SHA 级溯源是必需的，学术研究没有提供可以直接套用的流程。
5. **隔离方式没有在摘要中说明。** 7 篇摘要都没有说明实验与生产环境如何隔离（可能写在正文，本文未读）。skill-hunter 要在用户的真实仓库旁边做验证，隔离必须作为显式步骤记录下来。

## 5. 与开源机制的对齐

| skill-hunter 步骤 | 论文依据 | 开源实现参照（见 [literature-review-skills.md](literature-review-skills.md)） |
|---|---|---|
| 发现 | Demystifying 检索瓶颈（D1、D2） | vercel-labs discovery `index.json` |
| 拆解 | Demystifying procedural anchor、AWM、Voyager、SkillWeaver（M1–M4） | pstack `reflect` 过滤规则、superpowers TDD 式压力测试 |
| 比较 | GEPA Pareto（R2） | anthropics `skill-creator` comparator 盲评 |
| 适配 | GEPA 反思改写（R1）、SkillsBench focused Skills（M5） | pstack `create-verification-skill` 五问 |
| 隔离验证 | SkillsBench 配对评测与确定性 verifier（E1–E5） | anthropics with/without 同轮对照、pstack `benchmark-checklist` |
| 人工准入 | 无（Gap 4） | pstack `reflect` 的 Accepted / Rejected / Backlog |
