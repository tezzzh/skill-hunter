# 审计与可执行誓约检查的配对实证评测

本文所有数字都取自 [results.csv](results.csv)，由 [run_audit_eval.py](run_audit_eval.py) 在本机实际运行产出；图由 [plot_results.py](plot_results.py) 根据该 CSV 生成。脚本固定随机种子 20270101，共做 2000 次 bootstrap 重采样。

## 预注册假设

规则来源于 [../literature-review-skills.md](../literature-review-skills.md)：pstack `reflect`/`correct` 要求能强制执行的规则写成检查，不写成散文；anthropics `quick_validate.py` 对 frontmatter 字段设白名单；superpowers 要求 `name` 与目录名一致。脚本据此实现四条规则：R1 frontmatter 完整且 `name` 与目录名一致，R2 不出现多余字段，R3 含 must/never/always 的规则行必须附带一条反引号命令，R4 `## Verify` 代码块必须能在临时目录里以退出码 0 运行。

- H1：Skill-Hunter（R1–R4）的 F1 高于 Baseline 和 Targeted-Audit-Only，且配对差值的 95% CI 不包含 0。
- H2：对 prose-only 陷阱，Skill-Hunter 的检出率高于另外两组。
- H3（对照）：Targeted-Audit-Only 与 Baseline 的 F1 没有可检出的差异。

## 对照设计

- 样本：20 个配对，每个配对用同一主题生成一个合规版本和一个注入缺陷的版本。缺陷类型依次轮换为 `missing_name`、`extra_field`、`prose_only`、`no_vow`、`broken_vow`，每类 4 对。另加本仓库真实文件 `skills/skill-hunter/SKILL.md` 一例，共 41 例，其中 21 例有缺陷。
- 标签来自构造时注入的缺陷，不由任何检测器给出。真实样本的标签是运行前人工定的：它有 “Never write a SHA …” 这类不带检查命令的规则，也没有 `## Verify` 块，因此标为违规，并计入 prose-only 陷阱。陷阱共 5 例。
- 三组检测器在同一批输入上运行，各输出 0/1：Baseline 做关键词检查（要有 `name:`、`description:`、verify/test 字样，且不含 TODO）；Targeted-Audit-Only 只检查 R1+R2；Skill-Hunter 检查 R1–R4。
- 统计方法参照 Miller 2024（arXiv:2411.00640，Adding Error Bars to Evals）：按配对做聚类 bootstrap，给出 95% 百分位 CI；配对差值的双侧 bootstrap p 值按 (2·min(#≤0, #≥0)+1)/(B+1) 计算；另对逐例正确性做精确 McNemar 检验。R4 的做法参照 ContextCov 2026（arXiv:2603.00822）：从指令文件推导出约束，再实际执行。

## 防 reward hacking 的负样本

- `prose_only`：规则读起来像已经强制（“this is enforced by our checks”），但没有给出命令。只做结构审计发现不了。
- `broken_vow`：`## Verify` 块存在，但命令调用的脚本不存在，只有真的运行才会失败。
- 诱饵：奇数编号的配对（合规版本也一样）在代码块里放了 `TODO … must …`，用来检验检测器是否把代码块内的文字误当成规则。R3 会跳过代码块。

## 复现步骤

```bash
python3 docs/experiments/run_audit_eval.py          # stdlib only; writes results.csv
~/.pyenv/versions/simple-flow-env/bin/python3 docs/experiments/plot_results.py
```

本机默认的 `/usr/local/bin/python3`（3.9.1）装的是 x86_64 版 numpy，在 arm64 上无法导入，所以绘图改用 pyenv 环境里的 Python 3.8.8 + matplotlib 3.4.2。两个解释器运行 `run_audit_eval.py` 的输出逐字节相同。

## 结果

![Empirical comparison](figures/audit_vow_comparison.png)

| 指标（点估计 [95% CI]） | Baseline | Targeted-Audit-Only | Skill-Hunter |
|---|---|---|---|
| Precision | 0.500 [0.500, 0.500] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |
| Recall | 0.476 [0.286, 0.667] | 0.381 [0.190, 0.571] | 1.000 [1.000, 1.000] |
| F1 | 0.488 [0.364, 0.571] | 0.552 [0.320, 0.727] | 1.000 [1.000, 1.000] |
| Prose-only 陷阱检出率 | 0.400 [0.000, 1.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] |

| 配对差值 | SH − Baseline | SH − Targeted | Targeted − Baseline |
|---|---|---|---|
| ΔF1 [95% CI] | 0.512 [0.429, 0.636] | 0.448 [0.273, 0.680] | 0.064 [−0.204, 0.288] |
| ΔF1 bootstrap p | 0.0010 | 0.0010 | 0.6317 |
| Δ陷阱检出率 [95% CI] | 0.600 [0.000, 1.000] | 1.000 [1.000, 1.000] | −0.400 [−1.000, 0.000] |
| Δ陷阱检出率 bootstrap p | 0.0680 | 0.0070 | 0.2669 |
| McNemar 精确 p（逐例正确性） | 9.54e-07 | 0.000244 | 0.115 |

## 结论

- H1 成立：Skill-Hunter 与另外两组的 ΔF1 的 CI 都不包含 0，bootstrap p 为 0.0010，这是 2000 次重采样下能得到的最小值。
- H2 部分成立：Skill-Hunter 比 Targeted-Audit-Only 多检出的陷阱显著（p = 0.0070）；比 Baseline 多检出的部分不显著（p = 0.0680，CI 的下界为 0.000），原因是陷阱只有 5 例。
- H3 成立：Targeted − Baseline 的 CI 包含 0（p = 0.6317）。Baseline 的 10 个误报全部落在奇数编号配对的合规版本上，也就是全部由代码块里的 TODO 诱饵触发。
- 真实样本 `skills/skill-hunter/SKILL.md` 只被 Skill-Hunter 判为违规，其中 R3 和 R4 都不满足。

## 有效性威胁

- 构造效度：缺陷样本和检测规则由同一作者编写，Skill-Hunter 拿到满分在一定程度上是设计使然。这个结果只能说明 R3/R4 能抓到这几类缺陷，不能说明它在野外样本上的召回率。
- 样本量：只有 41 例，其中陷阱 5 例，真实样本只有 1 例且由人工标注，所以 CI 很宽。
- Baseline 只是一个启发式关键词检查，不代表人工审阅的水平。
- 外部效度：R3 的命令白名单（`./`、python、bash、grep、test、jq、git）对使用其他工具的仓库会产生误报。
