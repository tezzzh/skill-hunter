# skill-hunter methodology

## Purpose

skill-hunter (盗贼的极意) is a reusable meta-skill for taking good ideas from other projects on purpose and with care. You give it a target: a workflow, a skill library, an agent harness or a team process. It looks at how others solve similar problems and brings back mechanisms the target can use. It is tool-agnostic. tez-loop is the first place it runs, and nothing in the method depends on tez-loop.

The output is an adapted mechanism, not a copied file. Each one comes with its source, a record of how it was tested in isolation, and a human decision on whether it goes into the target.

## The loop

### 1. Discover

- Search skill collections, agent configs (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `skills/`), CI setups, docs and write-ups.
- For each candidate, record the repo, its default branch, the head commit SHA at the time you looked, and the path.
- Prefer primary sources such as the repo itself over summaries of it.

### 2. Dissect

- Read the real files at the pinned SHA. Don't rely on the README's description.
- For each mechanism, write down the problem it solves, how it works, the conditions it needs, and where it fails.
- Separate the reusable mechanism from project-specific details.

### 3. Compare

- Compare candidates with each other and with what the target already does.
- Pick the criteria that matter for the target, such as correctness, simplicity, cost, reversibility and fit with existing conventions.
- If the target already does the job well enough, drop the candidate.

### 4. Adapt

- Rewrite the mechanism in the target's terms: its tools, file layout, naming and limits.
- Keep the change small. Bring over one mechanism at a time, not a whole framework.
- Respect the source license. Attribute, and include notices where the license requires them.

### 5. Verify in isolation

- Test the adapted version somewhere it cannot affect the user's live setup, such as a branch, worktree, scratch directory or disposable session.
- Record what was run, the exit codes and the observed result. [probe-network-access.md](probe-network-access.md) shows the expected standard: every command with its exit code, failures included.
- A claim that something works needs evidence from a real run. If it could not be tested, say so.

### 6. Human approval

- Present the proposal with the source, the adaptation, the isolated test evidence, and what would change in the target.
- Apply nothing to the user's existing workflow until a human approves it.

## Fact provenance rules

- Every factual claim about an external project cites a link plus an exact commit SHA or an exact file path at a SHA. Example: `https://github.com/anthropics/skills/tree/719bc4d770751e89b8937629f83a2f87bcdef070`.
- Branch names like `main` are not evidence because they move. In the probe, stablyai/orca `main` changed between two calls a minute apart.
- Listings and counts come from command output, not memory. Cross-check counts with a second source (for example the `gh api` tree endpoint against `git ls-tree`) and check the names item by item.
- Record failed commands and their exit codes as well as the successful ones.
- Label inference as inference. If a fact cannot be sourced, leave it out or mark it unverified.

## Human approval boundary

| skill-hunter may do alone | Needs explicit human approval |
|---|---|
| Read and clone public sources | Editing the user's existing skills, prompts or workflow files |
| Write notes, comparisons and proposals | Changing config, automation, CI or hooks the user relies on |
| Build and test adaptations in an isolated sandbox | Merging, deploying or publishing an adaptation |
| File findings for the user to decide on | Removing or replacing an existing mechanism |

When in doubt, treat the change as needing approval.

## Testbed: tez-loop

tez-loop is the first target. It sends tasks to this repo, checks them with `./scripts/verify-docs.sh`, and delivers results as pull requests for a human to review. That PR review is the approval step for now. Other targets can use the same loop with their own sandbox and approval step.
