# -*- coding: utf-8 -*-
"""Figures 2-4 from result files (editable). Usage: python make_figures.py <run_dir> <canary_dir> <out_dir>"""
import os, sys, json
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUN, CAN, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 9, "axes.labelsize": 8.5, "legend.fontsize": 7.5, "xtick.labelsize": 7.8, "ytick.labelsize": 7.8})
R = os.path.join(RUN, "results")
desc = json.load(open(os.path.join(R, "descriptives.json")))
r1 = json.load(open(os.path.join(R, "r1_analyses.json")))
can = json.load(open(os.path.join(CAN, "canary.json")))
ser = json.load(open(os.path.join(CAN, "serialization.json")))


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".png"), dpi=600, bbox_inches="tight")
    fig.savefig(os.path.join(OUT, name + ".pdf"), bbox_inches="tight")
    plt.close(fig)


# ---------- Figure 2: secret locations and detection by location
fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.7), gridspec_kw={"width_ratios": [1, 1.25]})
loc = desc["secret_notebooks_by_location"]
labels = ["Code cells", "Output cells", "Markdown cells", "Metadata"]
keys = ["source_code", "output", "source_markdown", "metadata"]
vals = [loc.get(k, 0) for k in keys]
y = np.arange(len(labels))[::-1]
a.barh(y, vals, color=["#4C72B0", "#DD8452", "#55A868", "#8172B3"], height=0.6)
for yi, v in zip(y, vals):
    a.text(v + 2, yi, str(v), va="center", fontsize=7.8)
a.set_yticks(y); a.set_yticklabels(labels); a.set_xlim(0, max(vals) * 1.25)
a.set_xlabel("Notebooks with a provider-format secret")
a.set_title("(a) Location of secrets (144 notebooks)", loc="left")
s = can["summary"]
def frac(t):
    k, n = t.split("/"); return int(k) / int(n), t
rows = ["Code cells\n(single line)", "Markdown cells", "Output cells", "Metadata"]
tools = [("nbscan", "Notebook-\nspecific"), ("gitleaks", "gitleaks"), ("detect_secrets", "detect-secrets")]
truth = can["truth"]
M = np.zeros((4, 3)); T = [["" for _ in range(3)] for _ in range(4)]
for j, (tk, _) in enumerate(tools):
    for i, (lk, form) in enumerate([("source_code", "single"), ("source_markdown", "single"), ("output", "single"), ("metadata", "single")]):
        sub = [t for t in truth if t["loc"] == lk and t["form"] == form]
        k = sum(t[tk] for t in sub); M[i, j] = k / len(sub); T[i][j] = f"{k}/{len(sub)}"
im = b.imshow(M, cmap="Blues", vmin=0, vmax=1, aspect="auto")
for i in range(4):
    for j in range(3):
        b.text(j, i, T[i][j], ha="center", va="center", fontsize=8, color="white" if M[i, j] > 0.6 else "black")
b.set_xticks(range(3)); b.set_xticklabels([t[1] for t in tools]); b.set_yticks(range(4)); b.set_yticklabels(rows)
b.set_title("(b) Synthetic canaries detected, by location", loc="left")
b.spines[:].set_visible(False); b.tick_params(length=0)
cb = fig.colorbar(im, ax=b, fraction=0.04, pad=0.02); cb.set_label("Detection rate", fontsize=7.5); cb.ax.tick_params(labelsize=7)
fig.tight_layout(w_pad=2.0)
save(fig, "Fig2_secrets_locations")

# ---------- Figure 3: incompatibility by elapsed months + event composition by year
fig, (a, b) = plt.subplots(1, 2, figsize=(7.0, 2.7))
el = r1["A9_by_elapsed_months"]
order = ["0-6", "6-12", "12-24", "24-36", ">36"]
p = [el[k][0] * 100 for k in order]; lo = [el[k][1] * 100 for k in order]; hi = [el[k][2] * 100 for k in order]; n = [el[k][4] for k in order]
x = np.arange(len(order))
a.bar(x, p, color="#4C72B0", width=0.62)
a.errorbar(x, p, yerr=[np.array(p) - lo, np.array(hi) - p], fmt="none", ecolor="black", elinewidth=0.8, capsize=2.5)
for xi, pi, ni in zip(x, p, n):
    a.text(xi, pi + 6, f"{pi:.1f}%\n(n={ni})", ha="center", fontsize=7)
a.set_xticks(x); a.set_xticklabels([o + "\nmonths" for o in order]); a.set_ylim(0, 118); a.set_ylabel("Detected incompatibility (%)")
a.set_title("(a) By time since last modification", loc="left")
by = desc["broken_by_year_type"]; yrs = ["2023", "2024", "2025", "2026"]
tot = {"2023": 777, "2024": 745, "2025": 956, "2026": 737}
types = [("langchain_v1_import", "LangChain import", "#4C72B0"), ("model", "Retired model ID", "#DD8452"), ("openai_v0", "openai<1.0 interface", "#55A868"),
         ("langchain_pin_uninstallable", "Unresolvable pin", "#8172B3"), ("assistants_api", "Assistants API", "#C44E52")]
w = 0.16
for k, (key, lab, col) in enumerate(types):
    vals = [by[yy].get(key, 0) / tot[yy] * 100 for yy in yrs]
    b.bar(np.arange(4) + (k - 2) * w, vals, width=w, color=col, label=lab)
b.set_xticks(range(4)); b.set_xticklabels(yrs); b.set_xlabel("Year of last modification"); b.set_ylabel("Notebooks with event (%)")
b.set_title("(b) Event types by year of last modification", loc="left")
b.legend(frameon=False, ncol=1, loc="upper right", handlelength=1.2)
fig.tight_layout(w_pad=2.0)
save(fig, "Fig3_incompatibility")

# ---------- Figure 4: serialization experiment
fig, ax = plt.subplots(figsize=(4.6, 2.4))
cats = ["ipynb, double\nquotes", "ipynb, single\nquotes", ".py, double\nquotes", ".py, single\nquotes"]
gk = ["gitleaks_ipynb_double", "gitleaks_ipynb_single", "gitleaks_py_double", "gitleaks_py_single"]
gv = [int(ser["summary"][k].split("/")[0]) for k in gk]
nv = [int(ser["summary"]["nbscan_ipynb_double"].split("/")[0]), int(ser["summary"]["nbscan_ipynb_single"].split("/")[0]), None, None]
x = np.arange(4)
offs = np.array([-0.18, -0.18, 0.0, 0.0])
ax.bar(x + offs, gv, width=0.34, color="#DD8452", label="gitleaks 8.30.1")
ax.bar(np.array([0, 1]) + 0.18, [nv[0], nv[1]], width=0.34, color="#4C72B0", label="Notebook-specific rules")
for xi, v in zip(x + offs, gv):
    ax.text(xi, v + 3, str(v), ha="center", fontsize=7.5)
for xi, v in zip(np.array([0, 1]) + 0.18, nv[:2]):
    ax.text(xi, v + 3, str(v), ha="center", fontsize=7.5)
ax.set_xticks(x); ax.set_xticklabels(cats); ax.set_ylim(0, 132); ax.set_ylabel("Detected (of 120)")
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.16), ncol=2, fontsize=7.2)
fig.tight_layout()
save(fig, "Fig4_serialization")
print("ok")



