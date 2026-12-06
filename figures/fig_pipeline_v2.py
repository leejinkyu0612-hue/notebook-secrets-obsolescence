# -*- coding: utf-8 -*-
"""Figure 1: study design overview (editable). Usage: python fig_pipeline.py <out_dir> [n_repos n_nb n_llm]"""
import sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

out = sys.argv[1]; os.makedirs(out, exist_ok=True)
nums = sys.argv[2:5] if len(sys.argv) >= 5 else ["n", "n", "n"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5})
fig, ax = plt.subplots(figsize=(7.0, 3.0))
ax.set_xlim(0, 100); ax.set_ylim(0, 44); ax.axis("off")


def box(x, y, w, h, title, body, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec="#333333", lw=0.8))
    ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=8.5, fontweight="bold")
    ax.text(x + w / 2, y + h - 7.0, body, ha="center", va="top", fontsize=6.6, linespacing=1.35)


def arrow(x0, y0, x1, y1):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="-|>", lw=0.9, color="#333333"))


box(1, 23, 22, 19, "1  Sampling", "GitHub repository search\n2023Q1–2026Q3 (15 quarters)\n≤80 repositories / quarter\n≤10 notebooks / repository\n" + f"{int(nums[0]):,} repositories\n{int(nums[1]):,} notebooks", "#eef3fb")
box(27, 23, 22, 19, "2  Secret scan", "code cells · markdown cells\noutput cells · metadata\n15 provider-format rules\n+ generic assignment rule\nsecret values never stored", "#fdf3e7")
box(53, 23, 22, 19, "3  Dependency check", "retired model IDs\n(provider documentation)\nAssistants API (2026-08-26)\nopenai<1.0 interface\nLangChain import oracle\n(clean install, CPython 3.13)", "#edf7ee")
box(79, 23, 20, 19, "4  Analysis", "Wilson and cluster-\nbootstrap CIs\nclustered logistic\nregression\ndesign-weighted estimates\nsensitivity S1–S5", "#f3eefa")
for x in (23.8, 49.8, 75.8):
    arrow(x, 32.5, x + 2.4, 32.5)
box(27, 1, 48, 17, "RQ3  Detector comparison", "notebook-specific rules vs gitleaks 8.30.1 vs detect-secrets 1.5.0\nsame 5,413 files + 60 synthetic canary notebooks\n+ serialization experiment (240 .ipynb/.py pairs)", "#f6f6f6")
arrow(38, 23, 45, 18.6)
ax.text(1, 9.5, f"LLM notebooks analyzed\nfor RQ1 and RQ2: {int(nums[2]):,}", fontsize=7.6, va="center")
fig.tight_layout(pad=0.2)
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(out, f"Fig1_design.{ext}"), dpi=600 if ext == "png" else None)
print("ok")



