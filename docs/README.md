# Docs

Notes for this project go in this folder.

- [methodology.md](methodology.md): the skill-hunter Targeted Audit & Steal loop, provenance rules and approval boundary
- [probe-network-access.md](probe-network-access.md): network probe and top-level listings of anthropics/skills and stablyai/orca
- [literature-review-skills.md](literature-review-skills.md): source-level review of open-source skill ecosystems (pstack, superpowers, anthropics/skills, vercel-labs/agent-skills)
- [literature-review-papers.md](literature-review-papers.md): seven core papers (Voyager, ExpeL, AWM, SkillWeaver, GEPA, SkillsBench, Demystifying Agent Skills) checked against arXiv, with design constraints and gaps for skill-hunter
- [literature-review.md](literature-review.md): rounds 2 and 3 of the literature review, with a strong-baseline comparison for targeted audit, architecture drift and Policy-as-Code, and an exhaustive public benchmark search
- [empirical-study-plan.md](empirical-study-plan.md): frozen Wave 2 plan covering RQs, the three-tier real corpus, annotation protocol, statistics, figures, case studies and Wave 3 example criteria (not yet run)
- [../benchmarks/wave2/pilot_report.md](../benchmarks/wave2/pilot_report.md): Wave 2 pilot with 8 real atomic items (6 T2 from the pinned seed repos, 2 redacted T3 tez-loop records), the extraction, redaction and blind-annotation scripts, per-item timings and batch-size advice. Pipeline only; no labels or results
- [../benchmarks/wave2/batch1_report.md](../benchmarks/wave2/batch1_report.md): Wave 2 stage 2A with four annotation-boundary rulings (plan §6.7), the out-of-repo SHA cache with timings before and after, 12 new T2 items from 4 pinned repos covering all five labels, measured per-item selection time, and the revised plan for 48 items
- [../benchmarks/report.md](../benchmarks/report.md): paired evaluation of targeted audit and executable vow checks (Constraints & Vows), with results, bootstrap CIs and figures
