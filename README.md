# skill-hunter

skill-hunter 系统地搜集、拆解、实证对比优质开源 AI Agent Skills，并提炼可复用的设计模式。变更以 tez-loop 提交的 pull request 形式进入本仓库。

## 定位

- **做什么**：从公开仓库搜集 skill，拆解结构，按统一维度实证对比，把验证有效的做法整理成设计模式。
- **不做什么**：不直接修改用户既有的工作流。任何改动用户既有工作流的提案都必须经过人工审批。

对比维度、流程和审批边界见 [docs/methodology.md](docs/methodology.md)。

## 事实核验规范

- 每条结论必须附来源链接，以及 commit SHA 或具体文件路径。
- 不凭记忆编造 SHA、目录名、文件内容或运行结果；拿不到数据时原样记录命令、退出码和报错。
- 外网采集能力的实测记录见 [docs/probe-network-access.md](docs/probe-network-access.md)。

## 仓库结构

- `docs/`：方法论、探针记录和分析文档
- `skills/<name>/SKILL.md`：skill，每个都有 `name` 和 `description` frontmatter
- 验证：`./scripts/verify-docs.sh`（见 [AGENTS.md](AGENTS.md)）
