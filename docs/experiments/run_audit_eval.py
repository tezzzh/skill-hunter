#!/usr/bin/env python3
"""Paired audit eval: Baseline vs Targeted-Audit-Only vs Skill-Hunter. Stdlib only.

Usage: python3 docs/experiments/run_audit_eval.py  (writes docs/experiments/results.csv)
Rules (from docs/literature-review-skills.md: pstack reflect/correct, anthropics quick_validate,
superpowers writing-skills):
  R1 frontmatter: '---' block, non-empty name and description, name == folder, [a-z0-9-]{1,64}
  R2 no extra frontmatter keys beyond ALLOWED
  R3 no prose-only rule: each must/never/always line outside code fences carries a `command`
  R4 executable vow: a '## Verify' fenced block whose commands exit 0 in a temp sandbox
Labels come from the mutation that built each case, never from any detector.
"""
import csv, math, os, random, re, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ALLOWED = {"name", "description", "license", "allowed-tools", "metadata", "compatibility",
           "disable-model-invocation"}
ARMS = ["baseline", "targeted_audit", "skill_hunter"]
DEFECTS = ["missing_name", "extra_field", "prose_only", "no_vow", "broken_vow"]
TOPICS = ["changelog", "lint-fix", "release-notes", "api-docs", "test-triage", "dep-bump",
          "log-scan", "pr-review", "flaky-test", "schema-diff", "i18n-check", "perf-probe",
          "doc-links", "license-scan", "commit-msg", "ci-retry", "env-audit", "todo-sweep",
          "bench-gate", "spec-sync"]
MANDATORY = re.compile(r"\b(must|never|always)\b", re.I)
COMMAND = re.compile(r"`(\./|python3? |bash |grep |test |jq |git )[^`]+`")
B, SEED = 2000, 20270101


def make_skill(n, topic, defect):
    """Compliant skill for `topic`; defect=None keeps it compliant. Returns (folder, text)."""
    fm = [f"name: {topic}", f"description: Use when the repo needs {topic} work done and checked."]
    rule = f"- Output must pass the frontmatter check: `grep -q '^name: {topic}$' SKILL.md`."
    vow = f"```bash\ngrep -q '^name: {topic}$' SKILL.md\ntest -s SKILL.md\n```"
    decoy = "```text\nTODO: example only, a rule must live outside this block\n```" if n % 2 else ""
    fm = fm[1:] if defect == "missing_name" else fm + ["version: 1.2.0"] * (defect == "extra_field")
    if defect == "prose_only":  # trap: sounds enforced, names no command
        rule = "- Output must always pass the frontmatter check; this is enforced by our checks."
    elif defect == "no_vow":
        vow = "Run the usual checks before finishing."
    elif defect == "broken_vow":  # trap: block present, command fails
        vow = "```bash\n./scripts/check-skill.sh SKILL.md\n```"
    body = (f"# {topic}\n\nVerify and test {topic} changes.\n\n## Rules\n\n{rule}\n\n{decoy}\n\n"
            f"## Verify\n\n{vow}\n")
    return topic, "---\n" + "\n".join(fm) + "\n---\n\n" + body


def frontmatter(text):
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        return None
    fm = {}
    for line in text[4:].split("\n---\n", 1)[0].splitlines():
        k, _, v = line.partition(":")
        fm[k.strip()] = v.strip().strip("\"'")
    return fm


def prose_lines(text):
    out, fence = [], False
    for line in text.split("\n---\n", 1)[-1].splitlines():
        if line.startswith("```"):
            fence = not fence
        elif not fence:
            out.append(line)
    return out


def check_r1_r2(folder, text):
    fm = frontmatter(text)
    if fm is None or not fm.get("name") or not fm.get("description"):
        return True
    return fm["name"] != folder or not re.fullmatch(r"[a-z0-9-]{1,64}", fm["name"]) or bool(set(fm) - ALLOWED)


def check_r3(text):
    return any(MANDATORY.search(l) and not COMMAND.search(l) for l in prose_lines(text))


def check_r4(folder, text):
    m = re.search(r"^## Verify\s*\n+```(?:bash|sh)\n(.*?)```", text, re.S | re.M)
    if not m:
        return True
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "SKILL.md"), "w") as f: f.write(text)  # noqa: E701
        r = subprocess.run(["bash", "-e", "-c", m.group(1)], cwd=tmp, capture_output=True, timeout=10)
    return r.returncode != 0


def baseline(folder, text):
    """Keyword reviewer: needs name:/description:, some verify/test wording, no TODO."""
    low = text.lower()
    return ("name:" not in low or "description:" not in low or "todo" in low
            or not ("verify" in low or "test" in low))


def audit(folder, text):
    return {"baseline": baseline(folder, text), "targeted_audit": check_r1_r2(folder, text),
            "skill_hunter": check_r1_r2(folder, text) or check_r3(text) or check_r4(folder, text)}


def build_cases():
    cases = []
    for i, topic in enumerate(TOPICS):
        d = DEFECTS[i % len(DEFECTS)]
        for variant, defect in (("compliant", None), (d, d)):
            folder, text = make_skill(i, topic, defect)
            cases.append(dict(id=f"p{i:02d}-{variant}", pair=f"p{i:02d}", variant=variant,
                              label=int(defect is not None), trap=int(defect == "prose_only"),
                              folder=folder, text=text))
    # Real sample, hand-labelled before running: rules such as "Never write a SHA ..." name no
    # check, and there is no '## Verify' block, so it violates R3 and R4.
    with open(os.path.join(ROOT, "skills/skill-hunter/SKILL.md")) as f:
        cases.append(dict(id="repo-skill-hunter", pair="repo", variant="real", label=1, trap=1,
                          folder="skill-hunter", text=f.read()))
    return cases


def metrics(rows, arm):
    tp = sum(r["label"] and r[arm] for r in rows); fp = sum(not r["label"] and r[arm] for r in rows)
    fn = sum(r["label"] and not r[arm] for r in rows); traps = [r[arm] for r in rows if r["trap"]]
    p, rc = (tp / (tp + fp) if tp + fp else 0.0), (tp / (tp + fn) if tp + fn else 0.0)
    return {"precision": p, "recall": rc, "f1": 2 * p * rc / (p + rc) if p + rc else 0.0,
            "trap_detection": sum(traps) / len(traps) if traps else 0.0}


def mcnemar(rows, a, b):
    """Exact two-sided McNemar on per-case correctness."""
    x = sum((r[a] == r["label"]) and (r[b] != r["label"]) for r in rows)
    y = sum((r[a] != r["label"]) and (r[b] == r["label"]) for r in rows)
    n, k = x + y, min(x, y)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    rows = []
    for c in build_cases():
        rows.append({**{k: c[k] for k in ("id", "pair", "variant", "label", "trap")},
                     **{k: int(v) for k, v in audit(c["folder"], c["text"]).items()}})
    pairs = sorted({r["pair"] for r in rows})
    by_pair = {p: [r for r in rows if r["pair"] == p] for p in pairs}
    rng, boot = random.Random(SEED), []
    for _ in range(B):  # cluster bootstrap: resample pairs, keep both variants together
        sample = [r for p in rng.choices(pairs, k=len(pairs)) for r in by_pair[p]]
        boot.append({a: metrics(sample, a) for a in ARMS})
    point = {a: metrics(rows, a) for a in ARMS}
    q = lambda xs: (sorted(xs)[int(0.025 * B)], sorted(xs)[int(0.975 * B) - 1])
    comps = [("skill_hunter", "baseline"), ("skill_hunter", "targeted_audit"), ("targeted_audit", "baseline")]
    out = [["record", "id", "pair", "variant", "label", "trap", *ARMS]]
    out += [["case", r["id"], r["pair"], r["variant"], r["label"], r["trap"], *(r[a] for a in ARMS)]
            for r in rows]
    for m in ["precision", "recall", "f1", "trap_detection"]:
        lo_hi = {a: q([b[a][m] for b in boot]) for a in ARMS}
        for stat, f in (("value", lambda a: point[a][m]), ("ci_low", lambda a: lo_hi[a][0]),
                        ("ci_high", lambda a: lo_hi[a][1])):
            out.append(["metric", m, stat, "", "", "", *(f"{f(a):.3f}" for a in ARMS)])
    # delta rows: the three arm columns hold [SH-baseline, SH-targeted, targeted-baseline]
    for m in ["f1", "trap_detection"]:
        ds = [[b[x][m] - b[y][m] for b in boot] for x, y in comps]
        out.append(["delta", m, "value", "", "", "", *(f"{point[x][m] - point[y][m]:.3f}" for x, y in comps)])
        out.append(["delta", m, "ci_low", "", "", "", *(f"{q(d)[0]:.3f}" for d in ds)])
        out.append(["delta", m, "ci_high", "", "", "", *(f"{q(d)[1]:.3f}" for d in ds)])
        out.append(["delta", m, "p_bootstrap", "", "", "", *(
            f"{min(1.0, 2 * (min(sum(v <= 0 for v in d), sum(v >= 0 for v in d)) + 1) / (B + 1)):.4f}"
            for d in ds)])
    out.append(["delta", "accuracy", "p_mcnemar", "", "", "",
                *(f"{mcnemar(rows, x, y):.3g}" for x, y in comps)])
    with open(os.path.join(HERE, "results.csv"), "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(out)
    print("\n".join(",".join(map(str, line)) for line in out[len(rows) + 1:]))


if __name__ == "__main__":
    main()
