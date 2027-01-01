#!/usr/bin/env python3
"""Plot results.csv -> figures/audit_vow_comparison.png (300 DPI, 95% bootstrap CI error bars).

Usage: <python-with-matplotlib> docs/experiments/plot_results.py
"""
import csv, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS = ["baseline", "targeted_audit", "skill_hunter"]
LABELS = ["Baseline (keywords)", "Targeted-Audit-Only", "Skill-Hunter (audit + vows)"]
METRICS = ["precision", "recall", "f1", "trap_detection"]
MNAMES = ["Precision", "Recall", "F1", "Prose-only trap\ndetection"]
COLORS = ["#9e9e9e", "#4c72b0", "#c44e52"]

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except Exception as e:  # missing or wrong-architecture install
    sys.exit(f"matplotlib unavailable in {sys.executable}: {type(e).__name__}. See report.md.")

with open(os.path.join(HERE, "results.csv")) as f:
    rows = list(csv.reader(f))
idx = [rows[0].index(a) for a in ARMS]
vals = {(r[1], r[2]): [float(r[i]) for i in idx] for r in rows if r[0] == "metric"}

fig, ax = plt.subplots(figsize=(7.2, 3.8))
w = 0.26
for j, (lab, col) in enumerate(zip(LABELS, COLORS)):
    ys = [vals[(m, "value")][j] for m in METRICS]
    err = [[y - vals[(m, "ci_low")][j] for m, y in zip(METRICS, ys)],
           [vals[(m, "ci_high")][j] - y for m, y in zip(METRICS, ys)]]
    ax.bar([i + (j - 1) * w for i in range(len(METRICS))], ys, w, yerr=err, capsize=3, color=col,
           edgecolor="black", linewidth=0.6, error_kw={"elinewidth": 0.9}, label=lab)
ax.set_xticks(range(len(METRICS)))
ax.set_xticklabels(MNAMES)
ax.set_ylim(0, 1.05)
ax.set_ylabel("Score (point estimate, 95% bootstrap CI)")
for side in ("top", "right"):
    ax.spines[side].set_visible(False)
ax.grid(axis="y", linestyle=":", linewidth=0.6)
ax.set_axisbelow(True)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False, fontsize=8.5)
fig.tight_layout()
os.makedirs(os.path.join(HERE, "figures"), exist_ok=True)
out = os.path.join(HERE, "figures", "audit_vow_comparison.png")
fig.savefig(out, dpi=300, bbox_inches="tight")
print(out)
