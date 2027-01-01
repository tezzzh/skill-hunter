# skill-hunter

skill-hunter (盗贼的极意, "the thief's secret art") is an open, general-purpose meta-skill. It finds good skills and methods in other open-source projects, takes them apart, and compares them. It pulls out the mechanisms worth reusing and adapts them to a target workflow or skill library. The target can be any agent harness, team process or personal skill collection. tez-loop is the first testbed, not the only intended use.

## The loop

1. **Discover**: find candidate skills, prompts, workflows and methods in external repos and write-ups.
2. **Dissect**: read the source at a pinned commit and state what each mechanism does and why it works.
3. **Compare**: set candidates side by side and against what the target already has.
4. **Adapt**: rewrite the chosen mechanism to fit the target's conventions, tools and limits. Don't copy it verbatim.
5. **Verify in isolation**: try the adapted version in a sandbox (a branch, worktree, scratch copy or throwaway session) and record real evidence of the result.
6. **Human approval**: any change to the user's existing workflow or skills waits for an explicit human yes.

The full rules are in [docs/methodology.md](docs/methodology.md).

## Red lines

- **Fact provenance.** Every claim about an external project cites a link plus an exact commit SHA or file path, such as `https://github.com/<owner>/<repo>/blob/<sha>/<path>`. A branch name alone does not count because it moves. Claims without a source are labeled as guesses or dropped.
- **Human approval boundary.** skill-hunter may research, draft and test in isolation on its own. Changing the user's existing workflow, skills, config or automation needs human approval first.

## Layout

- `docs/methodology.md`: the method, provenance rules and approval boundary
- `docs/probe-network-access.md`: probe log of real commands against anthropics/skills and stablyai/orca
- `skills/<name>/SKILL.md`: skills, each with `name` and `description` frontmatter
- Verification: `./scripts/verify-docs.sh` (see [AGENTS.md](AGENTS.md))

Changes currently arrive as pull requests from tez-loop.
