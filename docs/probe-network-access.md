# 外网采集能力探针记录

本文件记录一次真实执行的外网采集探针，用来确认 skill-hunter 的运行环境能否从 GitHub 拉取公开仓库的实时数据。下面所有 SHA 和目录名都是命令的原样输出，没有手工补写。

## 环境

- 执行时间（UTC）：2027-01-01T14:05:41Z 至 2027-01-01T14:06:44Z
- 主机：macOS，工作目录 `/tmp`
- 工具：`gh version 2.83.2 (2025-12-10)`，`curl 8.7.1`，`git`
- 认证：`gh` 使用本机已登录账号；`curl` 与 `git ls-remote` 不带认证，作为独立交叉核验

## 结论

- 外网可达。`gh api`、匿名 `curl`（HTTP 200）、`git ls-remote` 三条通道全部 exit 0。
- 三条通道给出的默认分支 SHA 一致。

| 仓库 | 默认分支 | 最新 commit SHA | committer 时间 |
| --- | --- | --- | --- |
| [anthropics/skills](https://github.com/anthropics/skills) | `main` | `719bc4d770751e89b8937629f83a2f87bcdef070` | 2026-12-22T19:49:57Z |
| [stablyai/orca](https://github.com/stablyai/orca) | `main` | `cd8ada8551697444b5a11b6fa0f2923b89819252` | 2027-01-01T14:06:17Z |

注意：stablyai/orca 的 `main` 在探针期间仍有新提交（committer 时间与探针时间几乎重合），上表 SHA 只代表探针时刻的快照。后续引用请以具体 SHA 为准，不要写成“最新”。

## 第一次尝试：失败（本机无 `timeout` 命令）

第一次想用 `timeout 30` 包住 `gh api`，本机 macOS 没有 GNU `timeout`，命令未执行到网络层：

```text
$ gh api repos/anthropics/skills --jq .default_branch
/bin/bash: line 3: timeout: command not found
exit=127
$ gh api repos/stablyai/orca --jq .default_branch
/bin/bash: line 3: timeout: command not found
exit=127
```

之后去掉 `timeout`，由 `curl --max-time 20` 和调用方超时兜底。

## 第二次：`gh api`（开始于 2027-01-01T14:05:49Z）

### anthropics/skills

```text
$ gh api repos/anthropics/skills --jq .default_branch
main
exit=0

$ gh api repos/anthropics/skills/commits/main --jq '.sha + "  " + .commit.committer.date'
719bc4d770751e89b8937629f83a2f87bcdef070  2026-12-22T19:49:57Z
exit=0

$ gh api repos/anthropics/skills/contents/ --jq '.[] | .type + "\t" + .name'
dir	.claude-plugin
file	.gitignore
file	README.md
file	THIRD_PARTY_NOTICES.md
dir	skills
dir	spec
dir	template
exit=0
```

### stablyai/orca

```text
$ gh api repos/stablyai/orca --jq .default_branch
main
exit=0

$ gh api repos/stablyai/orca/commits/main --jq '.sha + "  " + .commit.committer.date'
cd8ada8551697444b5a11b6fa0f2923b89819252  2027-01-01T14:06:17Z
exit=0

$ gh api repos/stablyai/orca/contents/ --jq '.[] | .type + "\t" + .name'
dir	.claude
file	.gitattributes
dir	.github
file	.gitignore
dir	.husky
file	.mcp.json
file	.oxfmtrc.json
file	.oxlintrc.json
file	AGENTS.md
dir	Casks
file	LICENSE
file	README.md
dir	cloud
file	components.json
dir	config
dir	docs
file	electron.vite.config.ts
dir	mobile
dir	native
file	orca.yaml
file	package.json
file	pnpm-lock.yaml
file	pnpm-workspace.yaml
dir	resources
dir	skills
dir	src
dir	tests
exit=0
```

## 第三次：匿名 `curl` 与 `git ls-remote` 交叉核验（开始于 2027-01-01T14:06:44Z）

```text
$ curl -sS --max-time 20 -o /tmp/c.json -w 'http=%{http_code}\n' https://api.github.com/repos/anthropics/skills/commits/main
http=200
exit=0
$ jq -r '.sha // .message' /tmp/c.json
719bc4d770751e89b8937629f83a2f87bcdef070

$ git ls-remote https://github.com/anthropics/skills.git HEAD refs/heads/main
719bc4d770751e89b8937629f83a2f87bcdef070	HEAD
719bc4d770751e89b8937629f83a2f87bcdef070	refs/heads/main
exit=0

$ curl -sS --max-time 20 -o /tmp/c.json -w 'http=%{http_code}\n' https://api.github.com/repos/stablyai/orca/commits/main
http=200
exit=0
$ jq -r '.sha // .message' /tmp/c.json
cd8ada8551697444b5a11b6fa0f2923b89819252

$ git ls-remote https://github.com/stablyai/orca.git HEAD refs/heads/main
cd8ada8551697444b5a11b6fa0f2923b89819252	HEAD
cd8ada8551697444b5a11b6fa0f2923b89819252	refs/heads/main
exit=0
```

## 复现

在任意装有 `gh`（已登录）、`curl`、`jq`、`git` 的机器上运行上面的命令即可。结果会随仓库更新而变化，复现时请同时记录执行时间。
