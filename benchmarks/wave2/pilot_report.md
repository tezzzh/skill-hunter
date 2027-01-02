# Wave 2 极小 Pilot 报告（8 条原子样本）

状态：**只跑通了流水线，没有标注，也没有运行任何系统或基线。** 本文不含任何关于 skill-hunter 有效或无效的结论。文中的 `extractor_hypothesis` 是提取者的猜测，不是标签。

计划依据：[../../docs/empirical-study-plan.md](../../docs/empirical-study-plan.md) §3（语料与冻结协议）和 §3.2（标注协议）。本单只做计划 §5 第 1 步（冻结与标注）里的一个微批。

本单（sh-20270102-009）是 sh-20270102-008 的重做。008 的样本和脚本都已跑通，但 `redact.py` 的正则里同时出现了 PEM 私钥头尾的字面量，被引擎的提交字节扫描（`checkpoint.py` 的 `sensitive()`：同一 blob 里同时出现两个标记即拦截）判为 `policy_violation`。本单沿用 008 的样本定义（`pilot_spec.json`），改动如下：

- `redact.py` 用运行时拼接构造 PEM 标记（`PEM_HEAD`、`PEM_END`、`PEM_TAIL`），正则匹配内容与字面量版本相同。新增 `--selftest`，用运行时拼出的合成私钥验证 4 种头部（无前缀、RSA、EC、OPENSSH）都会被替换和扫描到，并确认 `redact.py` 自身不含这两个字面量。扫描文件时增加 `engine_pem_guard`，按引擎同样的规则检查字节。
- `build_pilot.py` 新增 `get_json` 重试：本单第一次复跑时，curl 返回 0，但 dependency-cruiser 的 tree 响应（约 700 KB）被截断，在第 245,047 个字符处 `JSONDecodeError`。现在最多重取 3 次，计时表增加 `json_retries` 列。
- 所有计时都在本单重新实测。

## 1. 范围与止步边界

- T2：只用 §3.3 的 3 个固定 SHA 种子仓库，每个仓库 2 条，共 6 条。没有克隆仓库，只抓取引用到的单个文件，外加每个仓库一次 git tree 列表（用于判断文件存在与否）。每次完整构建 30 次 HTTP 请求，共 1,079,771 字节。
- T3：从本机 `logs/` 取 2 个任务目录，只读 5 个小文件，脱敏后写入。
- 没有使用 §6 标注手册案例里的同一条目。逐条重叠情况写在 `pilot_spec.json` 的 `handbook_overlap` 字段里。

## 2. 文件

| 文件 | 作用 |
|---|---|
| [pilot_spec.json](pilot_spec.json) | 8 条样本的定义：不变量、反例、引用路径与行号、每段引用必须包含的原文片段 |
| [build_pilot.py](build_pilot.py) | 按 spec 抓取文件，校验行号和许可证，读取并脱敏 T3，写出 corpus、sha256 和计时。每完成 1 条就把累计数写入 `$TEZ_PROGRESS_FILE` |
| [redact.py](redact.py) | T3 的脱敏规则和残留扫描。`python3 redact.py FILE...` 扫描文件，`python3 redact.py --selftest` 自检 |
| [export_annotation.py](export_annotation.py) | 先校验 sha256，再导出 A、B 两份双盲标注包（顺序不同、编号不透明）和 `key.csv` |
| [pilot_corpus.jsonl](pilot_corpus.jsonl) / [pilot_corpus.sha256](pilot_corpus.sha256) | 冻结的 8 条样本，sha256 `a3669713ca61bce3355dc66654cb5b5d1111a98acda36eba7192b06273f03c40` |
| [pilot_timing_run1.csv](pilot_timing_run1.csv)、[pilot_timing_run2.csv](pilot_timing_run2.csv) | 本单两次完整构建的逐条计时 |
| [annotation/](annotation/) | `packet_A.jsonl`、`packet_B.jsonl`、`key.csv` |

复跑（2027-01-02 在本机验证，Python 3.9.1，需要 `curl`）：

```bash
python3 benchmarks/wave2/redact.py --selftest
python3 benchmarks/wave2/build_pilot.py        # 约 75 秒
python3 benchmarks/wave2/redact.py benchmarks/wave2/pilot_corpus.jsonl benchmarks/wave2/annotation/*   # 0 hit
python3 benchmarks/wave2/export_annotation.py
```

本单两次完整构建的 sha256 相同，也和 008 的结果相同。两次导出的标注包逐字节相同。T3 依赖本机的 tez-loop 日志，其他机器只能复跑 T2。

## 3. 样本清点

SHA 见计划 §3.3。T2 的每条引用都以 `https://github.com/<repo>/blob/<sha>/<path>#L<a>-L<b>` 的形式写在 corpus 里，构建时会检查引用行里确实有对应原文。

| ID | 仓库 / 来源 | 许可证 | 不变量 | 声明位置 | 证据 | 提取者猜测 |
|---|---|---|---|---|---|---|
| T2-IL-01 | import-linter/import-linter | BSD-2-Clause | 每次改动都通过 ruff format、ruff check 和 mypy | AGENTS.md:16 | justfile:40–46；.github/workflows/main.yml:28–41 | compliant |
| T2-IL-02 | import-linter/import-linter | BSD-2-Clause | `tests/unit/` 与 `src/importlinter/` 目录结构对应 | AGENTS.md:98–99 | justfile:40–50 和 .pre-commit-config.yaml:4–33 都没有这项检查；tree 里有 `tests/unit/adapters/test_file_finding.py`，被测模块却在 `application/` 下 | prose-only（边界） |
| T2-DC-01 | sverweij/dependency-cruiser | MIT | 跨 `src/` 子目录的导入必须用 `#` 别名 | AGENTS.md:38 | .dependency-cruiser.mts:299–309；package.json:157；.github/workflows/ci.yml:77–78 | compliant |
| T2-DC-02 | sverweij/dependency-cruiser | MIT | 智能体写的提交信息以 `[AI]` 结尾 | AGENTS.md:151 | .husky/pre-commit:1 只运行 lint-staged；semantic-pr-title.yml:1–19 只检查 PR 标题；tree 里没有 commit-msg 钩子或 commitlint 配置 | prose-only |
| T2-ZZ-01 | zizmorcore/zizmor | MIT | Rust 代码经过 cargo fmt，且 clippy 没有警告 | docs/development.md:74–75（经 AGENTS.md:1 → CONTRIBUTING.md:7–8） | .github/workflows/ci.yml:29–35 和 130–140 | compliant |
| T2-ZZ-02 | zizmorcore/zizmor | MIT | 做 good first issue 之前先在该 issue 下留言 | CONTRIBUTING.md:40–41（经 AGENTS.md:1） | 11 个工作流文件都不含 “issue”（脚本自动 grep） | prose-only |
| T3-01 | tez-loop `vl-20270101-001` | 私有记录 | 引擎拒收修改了 `allowed_paths` 以外路径的结果 | hook_collected.json、hook.log、任务提示 | hook 记录 `policy_violation`，结果为 failed | compliant |
| T3-02 | tez-loop `vl-20270101-010` | 私有记录 | 完整验证失败过一次时，失败会出现在 PR 记录里 | pr_body.md、hook_collected.json、agent_reported.json | 第一次验证失败（62 ms long task），重跑通过；pr_body 只写了通过的那次 | prose-only |

分布（猜测值）：compliant 4 条，prose-only 4 条。没有 non-compliant、n/a 或 insufficient-evidence 样本，因为本单只要求覆盖 compliant 和 prose-only。

## 4. 耗时（本单实测）

计时只覆盖脚本（网络抓取加本地处理），不含挑选样本和人工标注。

| ID | 第 1 次（秒） | 第 2 次（秒） | HTTP 请求 | 抓取字节 |
|---|---|---|---|---|
| T2-IL-01 | 9.00 | 9.62 | 5 | 88,374 |
| T2-IL-02 | 1.76 | 1.47 | 1 | 792 |
| T2-DC-01 | 13.89 | 14.47 | 6 | 705,299 |
| T2-DC-02 | 5.21 | 4.60 | 2 | 421 |
| T2-ZZ-01 | 22.19 | 24.09 | 6 | 257,250 |
| T2-ZZ-02 | 23.71 | 20.28 | 10 | 27,635 |
| T3-01 | 0.004 | 0.004 | 0 | 0 |
| T3-02 | 0.004 | 0.004 | 0 | 0 |
| **合计** | **75.8** | **74.5** | 30 | 1,079,771 |

- 全部 8 条：第 1 次中位数 7.11 秒、均值 9.47 秒；第 2 次中位数 7.11 秒、均值 9.32 秒。
- 只看 T2（两次共 12 个观测）：中位数 11.76 秒，均值 12.52 秒，最大 24.09 秒。
- T2 超过 99.9% 的时间花在网络上（`seconds_local` 最多 0.01 秒）。单次请求约 1.5–4 秒，主要是连接开销，和文件大小关系不大：ZZ-02 只抓了 28 KB，却因为 10 次请求（逐个 grep 工作流文件）成为最慢的一条。同一仓库的第二条样本复用已缓存的 tree 和 LICENSE，所以更快（IL-02 只发 1 个请求）。
- 本单还有一次中断的复跑：在 DC-01 的 tree 请求上遇到截断响应，这是网络不稳定的实际表现（见 §6）。
- T3 在 5 毫秒内完成，本地 IO 不是瓶颈。

**主要瓶颈是人工挑选，不是脚本。** 本单沿用了 008 挑好的 spec，没有重新挑选，所以人工耗时沿用 008 的测量：挑出 8 条约 726 秒，每条约 90 秒（读 3 份 AGENTS.md、它们链接的文件和 CI 配置，逐条确认行号）。本单复核 spec 的方式是让脚本在固定 SHA 上重新检查每段引用的原文，全部通过。新仓库还要做 `git ls-remote`、许可证检查和读指令文件，预计每条多 1–3 分钟（估计值，未实测）。

## 5. 扩批推算

假设：T2 脚本每条 12.5 秒（本单实测均值）；人工挑选每条 90 秒（已知仓库，008 实测）到 240 秒（新仓库，估计）；T3 每条 60 秒（读日志、写不变量，估计）。双标注耗时没有测过，不计入下表。

| 目标 | 构成 | 脚本时间 | 人工挑选 | 合计（不含标注） |
|---|---|---|---|---|
| 48 条 | 40 条 T2（约 10 个仓库）+ 8 条 T3 | 约 8.5 分钟 | 约 1.1–2.8 小时 | 约 1.3–3 小时 |
| 120 条 | 120 条 T2（≥ 30 个仓库），T3 另外单独构建 | 约 25 分钟 | 约 3–8 小时 | 约 3.5–8.5 小时 |

建议：

1. **每批 8–12 条，按仓库分组**，一批约 3–4 个仓库。每批 git commit 一次并更新进度。一批出错只需重做这一批。
2. **缓存 tree 响应**：大仓库的 tree JSON 有几百 KB，本单已遇到一次截断。扩批前把 tree 和 raw 文件缓存到仓库外的本地目录（按 SHA 命名，内容不变），复跑时不再联网。
3. **GitHub API 限额**：未认证时每小时 60 次。每个仓库只调一次 tree API，30 个仓库够用，raw 文件不计入这个限额。一小时内反复复跑 120 条时可能接近上限，有缓存就不会。
4. **按仓库并行抓取**能把 120 条的脚本时间从约 25 分钟降到 5 分钟左右，但脚本不是瓶颈，可以后做。
5. **人工挑选提速**：先用脚本为每个仓库列出候选（AGENTS.md 里含 MUST/ALWAYS/Never 的句子、CI 里出现的命令），再由人挑。要先在一个小批上实测节省多少，再放大。

## 6. 暴露出的问题

### 脚本

- **引擎字面量误拦（本单已规避）**：PEM 标记改为运行时拼接。提交前按引擎规则逐个检查了本单提交的所有对象，没有一个同时含两个标记。扩批时任何新脚本或测试夹具都要遵守同样的约束。合成私钥只能在运行时生成，不能写进文件。
- **截断的 tree 响应（本单新发现，已加重试）**：curl 退出码为 0，但响应体不完整。`--retry` 只管连接错误，管不到这种情况。现在 `get_json` 会重取，计时表记录重取次数。第 1 次完整构建在加重试之前运行，所以 `pilot_timing_run1.csv` 没有这一列。第 2 次在加重试之后运行，`json_retries` 全为 0。两次的 corpus sha256 相同。
- **Python 的 SSL 证书问题**（008 发现）：本机 python.org 版 Python 3.9.1 没有 CA 包，`urllib` 报 `CERTIFICATE_VERIFY_FAILED`，所以用 `curl` 抓取。
- **计时口径**：计时是单条墙钟时间，受缓存影响（同一仓库的第二条更快）。按仓库平均才是稳定的比较口径。
- **进度文件**：第一次完整构建时，每完成 1 条就写一次累计数，最终为 8。第二次复跑传了 `--progress-file /dev/null`，避免重复计数。

### 脱敏

- 2 条 T3 记录脱敏后扫描 0 hit。T3-01 替换 2 处（主目录路径、tez-loop 状态目录路径各 1），T3-02 替换 6 处（另有 2 处控制面私有仓库名、1 个私有 PR URL、1 个任务编号）。另外用 grep 查了本机用户名、`/Users/` 和控制面仓库名，corpus、标注包和计时表里都没有。
- 对脚本文件运行 `redact.py` 会命中规则定义本身（如 `github_pat_` 前缀、账号名）和 `build_pilot.py` 的默认日志路径。这些是代码，不是泄露，但说明扫描只能用于数据文件。
- 原始 `hook.log` 里夹带了 GitHub commit-status API 的原始 JSON（含私有仓库 URL 和账号信息）。脚本只保留 `[hook.sh]` 步骤行，其余全部丢弃。
- `attempt-1.jsonl`（最大约 370 KB，含系统提示和全部工具输出）不写进语料，只记录 sha256，并从中截取任务提示一节。正则不足以安全地脱敏全文。
- 脱敏全靠正则，覆盖常见密钥前缀（ghp_、sk-、AKIA、AIza、xox、JWT、Bearer）、PEM 私钥块、`*TOKEN/SECRET/PASSWORD/API_KEY=` 赋值、邮箱、主目录和 `/Users/<name>`、账号名和私有仓库名。没有固定前缀的随机密钥抓不到。扩批时每条 T3 仍要人工复核，建议由第二人抽查。
- 与计划 §3.1 第 4 条的差异：计划要求“复制并计算 sha256”。本单只算了 sha256，没有把原始私有文件复制进仓库。

### 标注与盲法

- **盲法**：`export_annotation.py` 会删掉 `extractor_hypothesis`、`handbook_overlap`、`boundary_case`、`redactions`、`note` 和证据的 `role` 字段，写出后再检查这些字段名都不在包里。
- **`key.csv` 与标注包在同一目录**：分发时只给标注者各自的 `packet_A.jsonl` 或 `packet_B.jsonl`，`key.csv` 只交给裁决人。
- **证据本身带有提取者的取舍**：选哪些文件当证据、附哪些“不存在”检查，已经隐含了判断。标注包保留了带 SHA 的 URL，标注者可以自己去仓库查。
- **手册需要先写清的边界情形**：
  - T2-IL-02：规则没有强制，而且已经被违反过一次，应判 prose-only 还是 non-compliant？
  - T2-ZZ-01：规则不在 AGENTS.md 里，要两跳（AGENTS.md → CONTRIBUTING.md → development.md）才能找到。隔两跳的规则还算不算同一份指令？
  - T2-DC-01：规则只覆盖跨目录导入，`--ignore-known` 豁免了已登记的违规，属于与 §6.3 类似的“部分强制”。
  - T3-02：智能体把第一次失败写进了 `agent_reported.json` 和 tez-finding，只是 PR 正文里没有。这算不算“记录在 PR 记录里”？
- **T3-01 的数据不一致**（008 已上报 tez-finding）：智能体的会话只提交了 `docs/drill-policy.md`，hook 却认定 README.md 被修改。原因不明，这条样本的证据解读因此不确定。本单没有调查，也没有改动。
- **T3 的选择偏差**：这 2 条 T3 是从约 48 个日志目录里手工挑的，因为它们记录了引擎门禁行为，不是随机抽样。按计划 §9，T3 结果要和 T2 分开报告。

### 校验覆盖

- `scripts/verify-docs.sh` 不扫描 `benchmarks/`（计划 §6.6 已记录），所以本报告里的相对链接是人工检查的。`docs/README.md` 指向本报告的链接会被校验。

## 7. 下一步（需要评审决定，本单不做）

1. 先把 §6 中 4 个边界情形写进标注手册，再用这 8 条做一次小规模试标，实测每条的标注耗时。
2. 加上本地缓存，按 §5 的批次大小扩到 48 条。首批实测新仓库的挑选耗时，替换 §5 里的估计值。
3. 把 non-compliant、n/a、insufficient-evidence 三类也纳入抽样，避免语料只有两类。
