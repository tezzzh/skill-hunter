# Probe: network access and top-level listings

Task sh-20270101-002 (redo of sh-20270101-001). Every command below was run on this machine from `/tmp/sh002` with the logged-in `gh` account `tezzzh`. Every result here is copied from real command output. Nothing is reconstructed from memory.

- Collection window: 2027-01-01T14:53:46Z to about 14:59Z (UTC, from `date -u`).
- Tools: `/opt/homebrew/bin/gh`, `/usr/bin/curl` (LibreSSL), `/usr/bin/git`.
- Exit codes: the `[rc=N]` lines echo `$?` right after each command. The wrapper `run()` is a background job plus a `sleep 40`/`45`/`60` watchdog, because macOS has no `timeout` binary.

## Results

| Repo | Default branch | Commit used for listing | Top-level entries |
|---|---|---|---|
| [anthropics/skills](https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070) | `main` | `719bc4d770751e89b8937629f83a2f87bcdef070` (committed 2026-12-22T19:49:57Z) | 7 |
| [stablyai/orca](https://github.com/stablyai/orca/tree/88e71e22a1c005e7865a9c5f273cd37c6930778d) | `main` | `88e71e22a1c005e7865a9c5f273cd37c6930778d` (committed 2027-01-01T14:57:01Z) | 28 |

stablyai/orca `main` advanced during collection. The first `gh api` call returned `289efaa9bbc1954a7eca79fce055dc106e213b4f` (committed 14:56:29Z). Later `git ls-remote`, `curl` and `gh api` calls all returned `88e71e22…`, whose only parent is `289efaa9…`. The listing is pinned to `88e71e22…`, so it describes exactly that commit even if `main` moves again.

Each listing was taken three independent ways: the `gh api` git trees endpoint, the `curl` contents endpoint, and `git ls-tree` on a shallow fetch. All three agree entry for entry (`diff` printed nothing). The `gh` tree response had `truncated: false`.

### anthropics/skills @ 719bc4d (7 entries)

| # | Type | Name |
|---|---|---|
| 1 | dir | `.claude-plugin` |
| 2 | file | `.gitignore` |
| 3 | file | `README.md` |
| 4 | file | `THIRD_PARTY_NOTICES.md` |
| 5 | dir | `skills` |
| 6 | dir | `spec` |
| 7 | dir | `template` |

### stablyai/orca @ 88e71e2 (28 entries)

| # | Type | Name |
|---|---|---|
| 1 | dir | `.claude` |
| 2 | file | `.gitattributes` |
| 3 | dir | `.github` |
| 4 | file | `.gitignore` |
| 5 | dir | `.husky` |
| 6 | file | `.mcp.json` |
| 7 | file | `.oxfmtrc.json` |
| 8 | file | `.oxlintrc.json` |
| 9 | file | `AGENTS.md` |
| 10 | dir | `Casks` |
| 11 | file | `LICENSE` |
| 12 | file | `README.md` |
| 13 | dir | `cloud` |
| 14 | file | `components.json` |
| 15 | dir | `config` |
| 16 | dir | `docs` |
| 17 | file | `electron.vite.config.ts` |
| 18 | dir | `mobile` |
| 19 | dir | `native` |
| 20 | file | `orca.yaml` |
| 21 | file | `package.json` |
| 22 | file | `pnpm-lock.yaml` |
| 23 | file | `pnpm-workspace.yaml` |
| 24 | dir | `resources` |
| 25 | dir | `skills` |
| 26 | dir | `src` |
| 27 | dir | `tests` |
| 28 | file | `tsconfig.json` |

Entry 28, `tsconfig.json`, is the one the rejected PR #1 dropped.

## Command log

The log lists every command in the order it ran, with its exit code, including failures. `$S` = `719bc4d770751e89b8937629f83a2f87bcdef070`, `$O` = `88e71e22a1c005e7865a9c5f273cd37c6930778d`.

### Round 1: default branch (14:53:46Z)

| Command | Exit | Output |
|---|---|---|
| `timeout 30 gh api repos/anthropics/skills --jq .default_branch` | 127 | `timeout: command not found` (macOS has no `timeout`) |
| `timeout 30 gh api repos/stablyai/orca --jq .default_branch` | 127 | same |
| `gh api repos/anthropics/skills --jq .default_branch` | 0 | `main` |
| `gh api repos/stablyai/orca --jq .default_branch` | 0 | `main` |

### Round 2: head SHA, one loop with no watchdog

| Command | Exit | Output |
|---|---|---|
| `git ls-remote https://github.com/anthropics/skills.git refs/heads/main` | 0 | `719bc4d770751e89b8937629f83a2f87bcdef070	refs/heads/main` |
| `gh api repos/anthropics/skills/commits/main --jq .sha` | 0 | `719bc4d770751e89b8937629f83a2f87bcdef070` |
| `curl -sS --max-time 30 -H 'Accept: application/vnd.github.sha' https://api.github.com/repos/anthropics/skills/commits/main` | 0 | `719bc4d770751e89b8937629f83a2f87bcdef070` |
| `git ls-remote https://github.com/stablyai/orca.git refs/heads/main` | none | Hung with no output. The agent harness killed the whole loop after 120 s, so the remaining orca commands in that loop never ran. |

### Round 3: retry with the `run()` watchdog

| Command | Exit | Output |
|---|---|---|
| `curl -sS --max-time 30 -H 'Accept: application/vnd.github.sha' -o skills.sha https://api.github.com/repos/anthropics/skills/commits/main` | 0 | `719bc4d770751e89b8937629f83a2f87bcdef070` |
| `env GIT_HTTP_LOW_SPEED_LIMIT=1000 GIT_HTTP_LOW_SPEED_TIME=20 git ls-remote https://github.com/stablyai/orca.git refs/heads/main` | 143 | No output. Killed by the 40 s watchdog (SIGTERM). |
| `gh api repos/stablyai/orca/commits/main --jq .sha` | 0 | `289efaa9bbc1954a7eca79fce055dc106e213b4f` |
| `curl -sS --max-time 30 -H 'Accept: application/vnd.github.sha' -o orca.sha https://api.github.com/repos/stablyai/orca/commits/main` | 35 | `curl: (35) LibreSSL SSL_connect: SSL_ERROR_SYSCALL in connection to api.github.com:443` |

### Round 4: orca retry (14:57:06Z)

| Command | Exit | Output |
|---|---|---|
| `git ls-remote https://github.com/stablyai/orca.git refs/heads/main` | 0 | `88e71e22a1c005e7865a9c5f273cd37c6930778d	refs/heads/main` |
| `curl -sS --max-time 30 -H 'Accept: application/vnd.github.sha' -o orca.sha https://api.github.com/repos/stablyai/orca/commits/main` | 0 | `88e71e22a1c005e7865a9c5f273cd37c6930778d` |

### Round 5: resolve the SHA difference (14:57:23Z)

| Command | Exit | Output |
|---|---|---|
| `gh api repos/stablyai/orca/commits/main --jq .sha` | 0 | `88e71e22a1c005e7865a9c5f273cd37c6930778d` |
| `gh api repos/stablyai/orca/commits/289efaa9bbc1954a7eca79fce055dc106e213b4f --jq .commit.committer.date` | 0 | `2027-01-01T14:56:29Z` |
| `gh api repos/stablyai/orca/commits/88e71e22a1c005e7865a9c5f273cd37c6930778d --jq '.commit.committer.date + " parents=" + ([.parents[].sha]\|join(","))'` | 0 | `2027-01-01T14:57:01Z parents=289efaa9bbc1954a7eca79fce055dc106e213b4f` |
| `gh api repos/anthropics/skills/commits/719bc4d770751e89b8937629f83a2f87bcdef070 --jq .commit.committer.date` | 0 | `2026-12-22T19:49:57Z` |

### Round 6: top-level listings pinned to SHA (14:58:21Z)

| Command | Exit | Output |
|---|---|---|
| `gh api repos/anthropics/skills/git/trees/$S --jq '.truncated, (.tree[]\|.type+" "+.path)' > skills.gh` | 0 | `false` + 7 entries |
| `gh api repos/stablyai/orca/git/trees/$O --jq '.truncated, (.tree[]\|.type+" "+.path)' > orca.gh` | 0 | `false` + 28 entries |
| `curl -sS --max-time 40 -o skills.curl.json "https://api.github.com/repos/anthropics/skills/contents/?ref=$S"` | 0 | JSON array, 7 items |
| `curl -sS --max-time 40 -o orca.curl.json "https://api.github.com/repos/stablyai/orca/contents/?ref=$O"` | 0 | JSON array, 28 items |
| `diff <(tail -n +2 skills.gh) skills.curl` (curl JSON mapped to `type name` with `jq`) | 0 | no differences |
| `diff <(tail -n +2 orca.gh) orca.curl` | 0 | no differences |

### Round 7: third source, git protocol

Each repo was initialized in a fresh directory with `git init -q`.

| Command | Exit | Output |
|---|---|---|
| `git fetch -q --depth 1 --filter=tree:0 https://github.com/anthropics/skills.git $S` | 0 | |
| `git ls-tree $S` | 0 | 7 entries |
| `diff <(tail -n +2 skills.gh) skills.git` | 0 | no differences |
| `git fetch -q --depth 1 --filter=tree:0 https://github.com/stablyai/orca.git $O` | 0 | |
| `git ls-tree $O` | 0 | 28 entries |
| `diff <(tail -n +2 orca.gh) orca.git` | 0 | no differences |

## Network notes

- `gh` (HTTPS to api.github.com with a token) never failed in this session.
- The first two `git ls-remote` attempts against github.com for stablyai/orca hung, and one `curl` failed with an SSL_connect error (exit 35). The same commands succeeded about a minute later. Treat github.com access from this machine as intermittent. Run network commands with a watchdog and retry before you conclude a repo is unreachable.
