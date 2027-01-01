# 文献综述第 2、3 轮：强基线与公开基准

范围锁定为 skill-hunter 的 Targeted Audit & Steal 与制约与誓约（Constraints & Vows），不含 Explore/Discovery。第 1 轮见 [literature-review-skills.md](literature-review-skills.md)（开源技能仓库）和 [literature-review-papers.md](literature-review-papers.md)（7 篇技能论文）。本文为 [empirical-study-plan.md](empirical-study-plan.md) 提供基线与语料依据。

## 0. 方法与所用技能

本轮按三个本地 Pi 技能执行，每个技能的用法如下：

- `~/.pi/agent/skills/paper-lookup/SKILL.md`：每次检索都记下端点、参数、ID 和访问日期，空结果和失败也照记；arXiv 调用串行，间隔约 3.5 秒，Atom XML 用该技能的 `scripts/arxiv_atom.py` 解析；OpenAlex 和 Crossref 用作第二、第三索引交叉核对。
- `~/.pi/agent/skills/literature-review/SKILL.md`：分开统计检索记录（records）与研究（studies），记录检索覆盖和空结果，DOI 逐个解析核对。
- `~/.pi/agent/skills/experiment-plan/SKILL.md`：按“主张 → 证据 → 运行顺序”组织计划，基线族不超过 3 个（MAX_BASELINE_FAMILIES=3），LLM 条件默认 3 个种子（DEFAULT_SEEDS=3）。

引用边界：论文结论只取自 arXiv 摘要或 comment 字段，没有读全文。工具的许可证和 HEAD 取自本次会话的 `git ls-remote` 与 GitHub REST API。所有检索在 2027-01-01 19:07–19:30 UTC 之间完成。

## 1. 检索日志

### 1.1 arXiv（第 2、3 轮，26 条查询）

端点 `https://export.arxiv.org/api/query`，`search_query` 用 `abs:` 字段，`max_results` 取 8–15。26 条查询全部 HTTP 200。

| 主题 | 查询（节选） | totalResults | 取回 |
|---|---|---|---|
| 架构侵蚀/漂移 | `abs:"architecture erosion" OR abs:"architectural drift" OR abs:"architecture degradation"` | 51 | 15 |
| 架构一致性检查 | `abs:"architecture conformance" AND (abs:checking OR abs:LLM)` | 7 | 7 |
| 一致性/反射模型 | `abs:"architecture conformance" OR abs:"architectural conformance" OR abs:"reflexion model"` | 19 | 12 |
| 设计规则 + LLM | `abs:"design rule" AND abs:LLM AND (abs:violation OR abs:conformance)` | 8 | 8 |
| ArchUnit + LLM | `(abs:ArchUnit OR abs:"architecture rules") AND (abs:LLM OR ...)` | 3 | 3 |
| ADR + LLM | `abs:"design decision" AND abs:LLM AND (abs:"architecture decision records" OR abs:ADR)` | 3 | 3 |
| 设计理由数据集 | `abs:"design rationale" AND (abs:dataset OR abs:benchmark) AND (abs:commit OR abs:"pull request")` | **0** | 0 |
| Policy-as-Code | `abs:"policy as code" OR abs:"policy-as-code"` | 111 | 15 |
| OPA/Rego | `abs:"policy engine" AND (abs:"Open Policy Agent" OR abs:Rego OR abs:OPA)` | 5 | 5 |
| Semgrep 规则 | `abs:"Semgrep" AND (abs:LLM OR abs:rule) AND (abs:generation OR abs:benchmark)` | 20 | 12 |
| 智能体护栏 | `abs:guardrail AND abs:agent AND (abs:"runtime enforcement" OR ...)` | 16 | 15 |
| hooks/pre-commit | `abs:"coding agent" AND (abs:hooks OR abs:"pre-commit") AND (...)` | 5 | 5 |
| GHA 安全/坏味道 | `abs:"GitHub Actions" AND (abs:security OR abs:misconfiguration OR abs:smell)` | 22 | 15 |
| GHA 数据集 | `abs:"GitHub Actions" AND (abs:dataset OR abs:benchmark) AND abs:LLM` | 10 | 10 |
| CI 坏味道检测 | `abs:"workflow smells" OR (abs:"CI/CD" AND abs:smell AND abs:detection)` | 5 | 5 |
| 指令/上下文文件 | `abs:"AGENTS.md" OR abs:"CLAUDE.md" OR abs:"cursor rules" OR ...` | 55 | 15 |
| 指令文件漂移 | `abs:"instruction files" AND (abs:benchmark OR abs:dataset OR abs:drift OR abs:stale)` | 14 | 14 |
| 上下文文件一致性 | `abs:"context files" AND abs:"coding agents" AND abs:consistency` | 1 | 1 |
| 指令即代码 | `abs:"instructions-as-code" OR abs:"rules as code" OR ...` | 211 | 12 |
| ContextCov | `abs:ContextCov OR (abs:"instruction files" AND abs:executable AND abs:checks)` | 2 | 2 |
| 技能基准/安全 | `abs:"agent skills" AND (abs:benchmark OR abs:security OR abs:audit)` | 246 | 15 |
| 技能一致性/复用 | `abs:"agent skills" AND (abs:consistency OR abs:adoption OR ...)` | 189 | 15 |
| 机制迁移 | `(abs:"mechanism transfer" OR abs:"practice adoption" OR ...) AND abs:"coding agents"` | 3 | 3 |
| 规格/文档漂移 | `abs:"specification drift" OR abs:"documentation drift" OR ...` | 39 | 15 |
| LLM 代码评审基准 | `abs:LLM AND abs:"code review" AND abs:benchmark` | 51 | 15 |
| LLM-as-judge 一致性 | `abs:"LLM-as-a-judge" AND abs:"software engineering" AND abs:agreement` | 5 | 5 |

合计 totalResults 1101，取回 242 条记录，去重后 220 条。另用 `id_list=` 按 ID 取回 2 批（c1、c2）做版本和作者核对。

### 1.2 OpenAlex、Crossref、Zenodo

- OpenAlex `/works?search=…`：5 条主题查询、6 条 `filter=type:dataset` 数据集查询、6 条标题核对，全部 HTTP 200。
- Crossref `/works/{doi}`：7 个经典文献 DOI 全部 HTTP 200，标题、年份和作者已核对（见 §2.4）。
- Zenodo `/api/records?q=…`：5 条查询返回 HTTP 500 三次、429 两次，没有取到数据。数据集检索因此改用 OpenAlex 的 `type:dataset` 过滤；Zenodo 记录只用 DOI 经 doi.org 解析确认存在（HTTP 302）。

### 1.3 记录与研究

220 条 arXiv 去重记录中，§2 和 §3 纳入 19 篇 arXiv 论文，另有 7 篇经 Crossref 核对的经典或同行评审文献、5 个只在 Zenodo 上的数据集记录和 8 个开源工具。其余记录按标题和摘要排除，原因是主题不符（通用 LLM 代码评审、云治理、非软件领域），没有做全文筛选。

## 2. 强基线对比表

选取标准：必须是可运行的开源工具、已发表的静态或 LLM 审计框架，或有可复现实验的已发表方法。关键词启发式只保留为健全性下限，不算基线。按 experiment-plan 的上限，基线归为 3 个族。

### 2.1 族 A：把指令编译成可执行检查

| 基线 | 出处 | 做法 | 已报告结果（摘要） | 代码与许可证 |
|---|---|---|---|---|
| ContextCov | arXiv:2603.00822 v2（Sharma） | 从 AGENTS.md 推导静态 AST 查询、shell shim 和架构校验器，在智能体运行时强制执行 | SWE-bench Lite 12 个仓库 300 个任务上，约束遵守率 88.3%，prompt-only 为 67.0%，LLM reflection 为 50.3%；反馈成本低 3.4 倍 | `github.com/reSHARMA/ContextCov`，API 301 跳转到 `reSHARMA/InstructGuard`，MIT，HEAD `b4e4a4e04afd3c9f7da9a5861a15e584320442bc` |
| 指令可操作化脚本 | arXiv:2611.13709（Voria 等） | 把上下文文件中可观察的指令写成测量脚本，逐条评估智能体提交的遵守情况 | 多数可观察指令能被脚本化；遵守情况两极分化，一类始终遵守，一类从不遵守 | 摘要未给链接 |
| Aletheia | arXiv:2609.39678 | LLM 把规则文件翻译成类型化权限语言，逐条删除权限来测试最小权限 | 摘要节选未含数字 | 摘要未给链接 |
| Cedar 自动形式化 | arXiv:2606.26649 | 生成器-评审器循环把提示、MCP 工具描述和策略文档转成 Cedar 策略 | 在 MedAgentBench 上覆盖更多自然语言策略 | 摘要未给链接 |

### 2.2 族 B：LLM 评审与审计框架

| 基线 | 出处 | 做法 | 已报告结果（摘要） |
|---|---|---|---|
| 零样本智能体评审 | arXiv:2611.18582（Yang、He、Zhou） | 让 Codex、OpenCode、Claude Code 在完整仓库上评审指令文件 PR | 只找回人类所提问题的 1.3–3.9% |
| 定义驱动的坏味道检测 | arXiv:2611.31421（Gheyi 等） | 按可复用的自然语言坏味道定义给工作流打分，并与生成式模型和静态分析器比较 | 1,710 个人工验证的工作流-坏味道对上 micro-F1 79.69%，按仓库折选阈值后为 85.43%；标签不变的改写会改变 3% 以上预测 |
| 清单式 LLM 审计 + 分级裁决 | arXiv:2605.02091（Abrokwah、Ghaleb，EASE 2026 录用） | 30 条基于文档的 GHA 合规清单，4 个开放权重 LLM 审计，冲突由更强模型裁决后再人工复核 | 95 个 Java 工作流共 2,850 次评估；LLM 之间 Fleiss' κ = 0.28；人工复核工作量降 81%，与专家一致率 87% |
| 智能体 LLM 坏味道检测与修复 | arXiv:2611.14963（GHA-SmellFix） | 多智能体流水线：检测判定为阳性后才生成补丁 | 摘要节选未含数字 |
| SkillConsist | arXiv:2608.07639（Meng 等） | LLM 把声明与实现拆成行为记录，静态分析补充，双向图对齐后做差 | 自建 633 个技能的基准（§3）；对比基线含 PL-HCL |
| 违规症状分类器 | arXiv:2306.08616 | 15 个 ML、4 个 DL 和若干 LLM 分类器识别代码评审中的架构侵蚀症状 | 提供检测出的症状后，开发者检出率从 25.9% 升到 64.7% |

### 2.3 族 C：确定性领域分析器（可直接跑的开源工具）

这些工具只在其领域内适用，作为“该类不变量本可机械检查”的上界参照。

| 工具 | 检查对象 | 许可证（GitHub API） | HEAD（`git ls-remote`，2027-01-01） |
|---|---|---|---|
| import-linter | Python 导入分层与无环契约 | BSD-2-Clause | `a426846de1bcbede5125f319277cbc6bbebb9c8c` |
| dependency-cruiser | JS/TS 依赖规则 | MIT | `93139debe05d8a7150d564683bc09b3d2793db4a` |
| ArchUnit | Java 架构规则单测 | Apache-2.0 | `14d232e1ecd338aba6a246a7ed903d3a1db66b01` |
| actionlint | GitHub Actions 语法与语义 | MIT | `011a6d15e749bb3f2d771eed9c7aa0e7e3e10ee7` |
| zizmor | GitHub Actions 安全 | MIT | `f5ced1a65273421fd535a4d5ff03e963f16b0747` |
| OPA | Rego 策略引擎 | Apache-2.0 | `229de47370d1f7b118a06d6cf7108cccdaef9edf` |
| Conftest | 用 Rego 测试配置文件 | NOASSERTION（需读 LICENSE 文件） | `c53335ef1ee32d02301f1d5f716cd2807ae5f24d` |
| Semgrep | 多语言模式规则 | LGPL-2.1 | `1ddf67633d7d8330ca701918e1904a750772017c` |

arXiv:2601.14455 v3（Fares、Gamage、Baudry）在 2,722 个工作流上比较了 9 个 GHA 安全扫描器，结论是各扫描器分析策略差异大，报告的弱点类型和数量差距明显。所以族 C 不能只选一个工具代表“静态分析”，计划中按领域各选一个。

### 2.4 经典方法（Crossref 核对）

| 文献 | DOI | 用途 |
|---|---|---|
| Murphy、Notkin、Sullivan 1995，Software reflexion models（SIGSOFT FSE） | 10.1145/222124.222136 | 一致性检查的经典形式：期望模型对照实际依赖，输出一致、缺席、分歧三类 |
| 同作者 2001，IEEE TSE | 10.1109/32.917525 | 同上，期刊版 |
| Passos 等 2010，Static Architecture-Conformance Checking（IEEE Software） | 10.1109/ms.2009.117 | 静态一致性检查技术综述 |
| Li、Liang、Avgeriou 2023，Warnings: violation symptoms（IST） | 10.1016/j.infsof.2023.107319 | 违规症状分类；复现包 10.5281/zenodo.7054370 |
| Li 等 2022，Symptoms of Architecture Erosion in Code Reviews（ICSA） | 10.1109/icsa53651.2022.00011 | OpenStack 两项目的评审语料 |
| Khatami、Willekens、Zaidman 2024，Catching Smells in the Act（SCAM） | 10.1109/scam63643.2024.00015 | GHA 坏味道 |
| Freitas、Rocha 2024，GASH（VEM） | 10.5753/vem.2024.3911 | GHA 坏味道检测工具 |

### 2.5 “誓约”部分的对照

skill-hunter 的 Vows 要求每次采纳都附带可失败的检查和回滚。已发表的对照条件有两种：

- 只写规则不写检查：arXiv:2610.30571 在 40 个 Python 项目、320 次运行中测试“在用户级指令文件里加一句话”的效果，代码和数据在 `WenJing95/stale-docs-data`（HEAD `fa3c8b8a3347b11e7d4faa073af2b210a1b037e3`，API 未报告许可证）。
- 累积行为规则加自检清单：arXiv:2607.13091，在 35 个以上服务的平台上，规则从 5 条增加到 18 条。

这两种条件在计划中充当 RQ3 的“散文规则”对照组。

## 3. 公开基准与数据集穷举

问题：是否存在一个公开基准，能直接给出 skill-hunter 的审计输出，也就是“指定机制的不变量在目标仓库里是 compliant / prose-only / non-compliant / n/a / insufficient-evidence”的人工标签？

| 数据集 | 标识 | 规模（摘要） | 标签与本任务的匹配 |
|---|---|---|---|
| Context files 架构声明（Ghimire、Damian） | arXiv:2611.29916 | 3,602 个上下文文件中的 41,090 条路径声明和 184 条依赖规则，来自 3,346 个项目；33/184 条规则在写下当天就被违反 | **最接近**：依赖规则是否被代码遵守，对应 compliant 与 non-compliant；没有 prose-only 标签；摘要未给数据链接 |
| 指令文件评审问题基准 | arXiv:2611.18582 | 468 个 PR 中 1,962 条人工核对的问题，16 类 | 部分匹配：有“过时”“事实错误”类，但标签是评审意见，不是不变量判定 |
| GHA 坏味道对 | arXiv:2611.31421 | 1,710 对，19 种坏味道，903 个工作流，559 个仓库 | 部分匹配：只覆盖 CI 领域，二值标签 |
| GHA 安全扫描器语料 | arXiv:2601.14455；数据 10.5281/zenodo.23129389 | 2,722 个工作流 | 部分匹配：弱点标签，不涉及指令文件 |
| GHA 合规清单 | arXiv:2605.02091 | 95 个工作流 × 30 条 = 2,850 次评估 | 部分匹配：清单条目即不变量，可映射为 compliant 或 non-compliant |
| SkillConsist 基准 | arXiv:2608.07639 | 633 个技能（ClawHub 下载量前 500 个加 133 个 Skill-Inject 包），319 个不一致，442 处定位标注 | 部分匹配：技能内部声明与实现的一致性，不涉及目标仓库审计 |
| 技能契约不一致 | arXiv:2610.18927 | 575 个技能，1,182 处人工验证的不一致，49 个可执行任务，441 对轨迹 | 部分匹配：静态不一致与运行时影响 |
| 过时指令文件 | arXiv:2611.09802；复现包 10.5281/zenodo.23992004（doi.org 302） | 3 条真实过时指令，22 个任务，732 条轨迹 | 可作 T3 的案例模板，规模太小，不能当基准 |
| 过时事实载体 | arXiv:2612.33355；`rayaan2003/stale-context-carriers`（MIT，HEAD `9a9ea6add2d968b80a3a5b0c840d0f005bf3f660`） | 24 个任务，1,608 次运行，预注册 | 方法参照（预注册、对照设计） |
| AgentTorrent | arXiv:2611.15436；数据 10.5281/zenodo.24058026 | 10,944 个项目，62,374 个配置产物，27,593 份规划文档，120 万以上 AI 署名提交 | 无标签；用作 T2 抽样框 |
| GitSkills | arXiv:2608.10906 v3 | 282,200 个仓库中的 3,797,117 个 SKILL.md | 无标签；可作技能来源抽样框 |
| 上下文文件数据集 | 10.5281/zenodo.24269449；10.5281/zenodo.25331302 | 未核对规模 | 无标签 |
| Context Clash | 10.5281/zenodo.24599997 | 未核对规模 | 跨工具指令冲突，未核对标签 |
| PolicySwapBench | 10.5281/zenodo.24988842 | 标题自称合成基准 | 合成数据，不符合本任务要求 |
| 架构违规纵向研究 | 10.5281/zenodo.24290184 | Clojure 系统 | 部分匹配：违规标签，无指令文件 |

上表 Zenodo 记录的标题与日期都由 OpenAlex `/works/doi:…` 核对（HTTP 200），内容没有下载。

结论：没有找到能直接评估“按指定机制审计目标仓库并给出五类判定”的公开基准。arXiv:2611.29916 的依赖规则和 arXiv:2605.02091 的清单条目可以映射出二值子集，其余数据集只能当抽样框或方法参照。因此 [empirical-study-plan.md](empirical-study-plan.md) 采用三层后备语料。这个结论有两处限制：Zenodo 全文检索失败，且只读了摘要。

## 4. 对计划的约束

1. 族 B 的 LLM 评审在两项研究里表现很差：找回率 1.3–3.9%（2611.18582），LLM 之间 κ = 0.28（2605.02091）。所以金标准只能来自人工标注，LLM 预标注不能算标签。
2. 标签不变的改写会改变 3% 以上的 LLM 预测（2611.31421）。计划需要加入改写鲁棒性检查。
3. 上下文文件里的规则常常写的是团队想要的架构，而不是现有架构（2611.29916）。所以“prose-only”和“non-compliant”需要分开标注，这正是 skill-hunter 区别于二值检查器的地方。
4. ContextCov 是最强的同类可执行基线，必须跑它的公开代码，不能重新实现一个弱化版。
