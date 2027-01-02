# skill-hunter

> **Status: experimental, under development.** skill-hunter is a research project. Its rules and evaluation are still changing, and no claim is made yet about whether it works better or worse than other approaches.

skill-hunter (盗贼的极意) is a meta-skill for targeted audit and steal. The user names one source repo and the mechanism in it. skill-hunter pins that source, audits the user's real files against it, and proposes stealing the mechanism only under an explicit vow that carries an executable check and a rollback. It does not explore: it does not search skill indexes or build a pool of candidates.

The skill itself is [skills/skill-hunter/SKILL.md](skills/skill-hunter/SKILL.md).

## Origin: Hunter x Hunter

The name and the rules come from Yoshihiro Togashi's manga *Hunter x Hunter* (《全职猎人》).

**Skill Hunter (盗賊の極意, 盗贼的极意).** Chrollo Lucilfer (库洛洛·鲁西鲁), leader of the Phantom Troupe (幻影旅团), has a Nen ability that steals other people's Nen abilities into a book. The theft only works when he meets every condition: he must see the ability used with his own eyes, ask the owner about it and get an answer, and have the owner press a hand on the book's cover, all within one hour. A stolen ability stays tied to its source: if the original owner dies, it disappears from the book. Using one also costs him something, since he must hold the book open while he does.

**Limitations and Vows (制約と誓約, 制约与誓约).** A core law of Nen: a user who accepts a restriction and vows to keep it gets a stronger ability, and the stricter the vow, the greater the power. Breaking the vow brings backlash. The best-known case is Kurapika, who swore to use his Chain Jail only on Phantom Troupe members and staked his life on that vow.

## How the origin maps to the skill

| Manga | skill-hunter |
|---|---|
| Chrollo must see the ability with his own eyes | **Source witness.** Read the real file at a full 40-character commit SHA from a command run this session. If the original cannot be read, stop. |
| He must ask about the ability and get an answer | **Invariant extraction.** State what the mechanism enforces and one counterexample it rejects. Separate the enforcing check from surface naming. |
| Hand on the cover, within one hour | **Audit constraints.** Every invariant gets one of five verdicts from the user's real files: `compliant`, `prose-only`, `non-compliant`, `n/a`, `insufficient-evidence`. Then paired baseline vs. adapted trials run in a sandbox before any recommendation. |
| A stolen ability stays tied to its owner | **Provenance.** Each adoption keeps its source pin and license attribution. |
| A vow accepted at a stated cost | **Vow.** Each adoption declares what the user forfeits and a check command that fails when the vow is broken, preferably code, types, lint or CI rather than prose. |
| Breaking the vow brings backlash | **Backlash and rollback.** Each adoption names the trigger that forces withdrawal and the exact SHA or version to restore. When it fires, roll back; do not patch the mechanism to keep it alive. |

## Red lines

- **Targeted only.** No discovery mode. Without a named source, ask for one and stop.
- **Fact provenance.** Every claim about an external project cites a link plus an exact commit SHA and path, such as `https://github.com/<owner>/<repo>/blob/<sha>/<path>`. A branch name does not count. What was not read stays `insufficient-evidence`.
- **Human approval boundary.** skill-hunter may read, audit and test in isolation on its own. Changing the user's existing workflow, skills, config or automation needs explicit human approval of that exact proposal.

## Layout

- `skills/<name>/SKILL.md`: skills, each with `name`, `description` and `disable-model-invocation` frontmatter (see [skills/README.md](skills/README.md))
- `docs/`: method notes, probe log and literature reviews (see [docs/README.md](docs/README.md))
- `benchmarks/`: paired audit/vow evaluation scripts, `results.csv`, figure and [benchmarks/report.md](benchmarks/report.md)
- Verification: `./scripts/verify-docs.sh` (see [AGENTS.md](AGENTS.md))

Changes currently arrive as pull requests from tez-loop.
