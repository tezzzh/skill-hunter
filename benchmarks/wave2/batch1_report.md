# Wave 2 阶段 2A：标注边界裁决、SHA 缓存与首批 12 条新仓库样本

任务 sh-20270102-010。依据：[../../docs/empirical-study-plan.md](../../docs/empirical-study-plan.md) §3、§6.7，以及 [pilot_report.md](pilot_report.md) §5–§7。本单只扩 12 条 T2，没有改 `skills/skill-hunter/SKILL.md`，也没有标注或跑任何基线。

## 1. 产物

| 文件 | 内容 |
|---|---|
| `batch1_spec.json` | 12 条样本的声明、证据、行号、tree 检查和检索规格，以及 4 个仓库的 SHA 和许可证 |
| `build_batch1.py` | 按 spec 抓取并逐条复核行号，写出 corpus、sha256 和计时 CSV |
| `fetch.py` | 共享抓取模块：仓库外 SHA 缓存、截断重试、`--no-cache`、可选 token |
| `batch1_corpus.jsonl` / `.sha256` | 12 条记录；sha256 `d87fb219…8cec2` |
| `batch1_timing_nocache.csv` / `batch1_timing_warm.csv` | 无缓存与缓存命中两次运行的逐条计时 |
| `annotation/batch1/packet_A.jsonl`、`packet_B.jsonl`、`key.csv` | 双盲标注包与裁决用对照表 |

复现：

```sh
export GITHUB_TOKEN=$(gh auth token)   # 可选；不设时 API 每小时只有 60 次
python3 benchmarks/wave2/build_batch1.py              # 默认缓存 ~/.cache/skill-hunter-wave2/
python3 benchmarks/wave2/build_batch1.py --no-cache   # 全部重新联网
python3 benchmarks/wave2/export_annotation.py --corpus batch1
```

## 2. 四条手册裁决摘要（全文见计划 §6.7）

1. **没有强制但已有违规**：能在固定 SHA 上给出具体违规（路径:行号或 tree 路径），判 non-compliant；在写明范围的检索里找不到违规，判 prose-only。只在历史提交里出现的违规不算。
2. **链接引用的规范文档**：最多两跳，每一跳都是显式引用，上一跳的文字要求读者去读下一跳，且都在同一仓库、同一 SHA 内，这样才算指令范围；超出这些条件的整项判 n/a。每一跳写进 `claim_chain`。
3. **带豁免机制的部分强制**：声明允许例外或只约束新改动，且检查对新违规失败，判 compliant；声明是绝对的而 SHA 上已有针对该规则的豁免，判 non-compliant；检查只报告不阻断，算没有强制，回到裁决 1；阻断与否取决于仓库外设置，判 insufficient-evidence。
4. **T3 的“PR 记录”**：只认 PR 正文和 PR 上可见的检查状态。失败只写在 `agent_reported.json`、tez-finding 或会话日志里，判 non-compliant。

对 Pilot 的影响：按裁决 1，T2-IL-02 的抽取假设从 prose-only 改为 non-compliant；按裁决 4，T3-02 也从 prose-only 改为 non-compliant。Pilot 文件已冻结，没有改动。

## 3. 首批 12 条样本清点

四个仓库都不在 Pilot 里。SHA 来自本单会话中的 `git ls-remote <url> HEAD`；许可证由脚本逐次抓取许可证文件并检查关键字确认。

| 仓库 | SHA | 许可证 | 条数 |
|---|---|---|---|
| simonw/datasette | `fa8ff0888421c6a68da33ac223072d0afbbc7462` | Apache-2.0 | 3 |
| simonw/llm | `57caccaf48cd7cac0db6b8c20d38d2d24bb1e077` | Apache-2.0 | 2 |
| astral-sh/uv | `26bb5c78b06c26b55bf29f766eeb5ab703ad0f1d` | MIT OR Apache-2.0（取 LICENSE-MIT） | 3 |
| eslint/eslint | `5a2696263accdb492600fcc8b5cc3c2de39da156` | MIT | 4 |

| ID | 不变量 | 声明 | 关键证据 | 抽取假设 |
|---|---|---|---|---|
| T2-DS-01 | 前端不调用原生 `alert/confirm/prompt` | AGENTS.md:5 | 没有检查；检索 92 个 static/templates 文件，0 处 | prose-only |
| T2-DS-02 | 每个 PR 都在 SQLite 3.25 上跑测试 | AGENTS.md:9 | test-sqlite-support.yml:3–8、24–34、58–61 | compliant |
| T2-DS-03 | Rust 代码过 clippy（机制源 uv） | uv CONTRIBUTING.md:180 | 目标 478 个文件中 `.rs` 为 0，没有 Cargo.toml | n/a |
| T2-LL-01 | 每次 push/PR 跑 pytest | AGENTS.md:11–14 | test.yml:3、26–28 | compliant |
| T2-LL-02 | 不调用原生对话框（机制源 datasette） | datasette AGENTS.md:5 | 目标没有 `.js/.mjs/.ts`；唯一模板 0 处 | n/a |
| T2-UV-01 | clippy 禁止警告，并进入必需检查 | CONTRIBUTING.md:180（经 AGENTS.md:1） | check-lint.yml:118–121；ci.yml:88–91、412–421 | compliant |
| T2-UV-02 | 不压制 zizmor 的 `dangerous-triggers` | AGENTS.md:38–39 | update-issue-context.yml:6 有 ignore 注释；check-zizmor 不在必需检查里 | non-compliant（边界） |
| T2-UV-03 | 新增 `pull_request_target` 工作流会被阻断 | AGENTS.md:36–37 | 59 个工作流文件 0 处；zizmor 只上传 SARIF，能否阻断取决于仓库外设置 | insufficient-evidence |
| T2-ES-01 | 每条规则都有测试和文档 | AGENTS.md:65 | Makefile.js:854–857、922–926；ci.yml:39–40 | compliant |
| T2-ES-02 | `lib/linter/` 不用 Node 专用 API | AGENTS.md:54 | linter.js:13 `node:path`、:750 `process.cwd()`；timing.js:194；配置只限制 `fs` | non-compliant |
| T2-ES-03 | CI 检查 PR 标题 | AGENTS.md:94 | 11 个工作流里没有标题检查；可能是仓库外的 App | insufficient-evidence |
| T2-ES-04 | PR 不删除已有测试 | AGENTS.md:88 | CI 只跑 mocha；工作流里没有 diff 检查 | prose-only |

领域：`agent-instruction-files` 5 条，`github-actions` 3 条，`js-ts-dependencies` 4 条。

### 标签分布（抽取假设，不是标注结果）

| 标签 | Pilot 8 条（按 §6.7 修正后） | Batch 1 12 条 | 累计 20 条 |
|---|---|---|---|
| compliant | 4 | 4 | 8 |
| prose-only | 2 | 2 | 4 |
| non-compliant | 2 | 2 | 4 |
| n/a | 0 | 2 | 2 |
| insufficient-evidence | 0 | 2 | 2 |

不按 §6.7 修正时，Pilot 是 4 compliant + 4 prose-only，累计为 8 / 6 / 2 / 2 / 2，五类仍然都有。

## 4. 耗时

### 人工挑选（新仓库）

挑选从 12:10:25 持续到 13:28:11，共 77.8 分钟，覆盖 4 个新仓库和 12 条入选样本，其中包括读 AGENTS.md、翻 CI、定行号，以及否决候选（nodejs/node、simonw/llm 的 cog 检查、uv 的 cargo lock 规则等）。平均每条 **6.5 分钟（389 秒）**，高于 Pilot 对新仓库的估计（240 秒）。非 compliant 类更费时：要给出具体违规，或者证明某个设置在仓库里看不到。

### 脚本：缓存命中前后

| 运行 | 总耗时 | 中位数/条 | 最慢一条 | HTTP 请求 | 抓取字节 | 缓存命中 |
|---|---|---|---|---|---|---|
| `--no-cache` | 533.2 秒 | 10.05 秒 | 270.3 秒（DS-01） | 183 | 3,778,057 | 0 |
| 缓存命中 | 0.1 秒 | 0.001 秒 | 0.06 秒 | 0 | 0 | 183 |

- 慢的是检索类样本：DS-01 逐个抓了 92 个前端文件，UV-03 检索了 59 个工作流文件，两条合计占 76%。单次请求 1.5–4 秒，主要是连接开销。
- 两次运行产出的 `batch1_corpus.jsonl` sha256 相同，说明缓存不改变结果。
- 缓存目录 `~/.cache/skill-hunter-wave2/` 为 4.0 MB，按 `owner__repo@SHA/tree.json` 和 `raw/<path>` 存放。`resolve_cache_dir()` 拒绝仓库内的路径，本单提交里没有缓存文件。

### 本单暴露的网络问题（已处理）

- **API 限额**：第一次冷跑到第 9 条时，未认证的 tree API 返回 403（每小时 60 次已用完，本单挑选阶段用掉了大部分）。`fetch.py` 现在读取可选的 `GITHUB_TOKEN`，只在 api.github.com 请求里使用；curl 通过 stdin（`-H @-`）读这个请求头，token 不会出现在进程参数里。
- **TLS 断连**：一次冷跑在 raw 文件上遇到 curl exit 35（SSL_ERROR_SYSCALL）。原来的 `--retry 2` 不重试这类错误，已改为加上 `--retry-all-errors`。截断检测（Content-Length 比对和 JSON 校验）保持不变。

## 5. 校验

- `python3 benchmarks/wave2/redact.py --selftest`：ok。
- 对 batch1 的 corpus、sha256、spec、计时 CSV、三个脚本、两套标注包和 key.csv 扫描，全部 0 hit。
- 对整个工作树按 PEM 私钥头做检索（检索模式在 shell 里运行时拼接），0 个文件。新脚本里没有 PEM 字面量。
- 盲法：`export_annotation.py --corpus batch1` 删掉 `extractor_hypothesis`、`handbook_overlap`、`boundary_case`、`redactions`、`note` 和证据的 `role` 字段。写出后除了检查字段名，现在还检查包里不出现任何原始条目 ID（例如 `T2-UV-02`）。
- 盲法的已知缺口：证据摘录本身可能暗示答案。例如 UV-02 的摘录里有 `zizmor: ignore[...]`，这是证据，不算泄露。`counterexample` 字段是抽取者写的，措辞会带倾向，试标时要看它是否拉高了一致率。

## 6. 修正后的 48 条扩批计划

计划 §6 约定手册例子不计入评测语料。§6.7 把 11 条已有样本用作裁决例子（Pilot 4 条、batch 1 7 条），所以目前能进正式语料的只有 9 条：T2-IL-01、T2-DC-02、T2-ZZ-02、T3-01、T2-DS-02、T2-LL-01、T2-ES-01、T2-ES-03、T2-ES-04。要凑满 48 条，还缺 39 条。

| 批次 | 条数 | 构成 | 人工挑选（按 6.5 分钟/条） | 脚本冷跑 |
|---|---|---|---|---|
| 2B-1 | 13 | 4 个新仓库的 T2，优先 n/a 和 insufficient-evidence | 约 1.4 小时 | 约 10 分钟 |
| 2B-2 | 13 | 3–4 个新仓库的 T2 | 约 1.4 小时 | 约 10 分钟 |
| 2B-3 | 13 | 7 条 T2 + 6 条 T3 | 约 1.2 小时（T3 每条约 1 分钟） | 约 5 分钟 |
| 合计 | 39 | 累计 48 条正式语料 + 11 条手册例子 | 约 4 小时 | 约 25 分钟（有缓存后复跑 < 1 秒） |

- 每批结束时冻结该批的 jsonl 和 sha256，提交一次。
- 目标分布：5 类各至少 6 条。n/a 和 insufficient-evidence 目前各只有 2 条，其中 UV-03、DS-03、LL-02 已用作手册例子，所以这两类是后续批次的重点。
- 检索类样本要控制文件数：脚本时间几乎全花在逐个抓文件上，一条检索超过 50 个文件时，先在 spec 里收窄前缀。
- 冷跑要设 `GITHUB_TOKEN`，否则一个批次加上挑选阶段的 API 调用会超过 60 次限额。
- 需要评审决定：如果不想让手册例子占掉 11 条，可以改为只把它们排除在 κ 试标之外、保留在正式语料里。代价是这些条目的标注不再独立于手册。本单按计划原文执行，排除它们。
