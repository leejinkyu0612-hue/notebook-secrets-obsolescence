# -*- coding: utf-8 -*-
"""R3 post hoc: design-based (Taylor linearization) CIs for Hajek ratio estimates with strata = creation quarter,
PSU = repository, first-stage FPC; plus weight-trimmed estimates (cap at 99th percentile).
Usage: python r3_survey.py <run_dir>"""
import os, sys, json, collections
import numpy as np, pandas as pd
RUN = sys.argv[1]; OUT = os.path.join(RUN, "results")
df = pd.read_pickle(os.path.join(OUT, "frame.pkl"))
cand = collections.defaultdict(set)
for l in open(os.path.join(RUN, "candidates.jsonl"), encoding="utf-8"):
    c = json.loads(l)
    if not c.get("archived") and 0 < c.get("size_kb", 0) <= 300000:
        cand[c["quarter"]].add(c["full_name"])
samp = [json.loads(l) for l in open(os.path.join(RUN, "sample.jsonl"), encoding="utf-8")]
nq = collections.Counter(s["quarter"] for s in samp); mi = {s["full_name"]: s.get("n_ipynb", 0) for s in samp}
mc = df.groupby("repo").size().to_dict()
df["w"] = [(len(cand[q]) / nq[q]) * (max(mi.get(r, 0), mc[r]) / mc[r]) for q, r in zip(df.quarter, df.repo)]
df["dom"] = (df.llm == 1).astype(float)


def ratio_ci(y, d, w, use_fpc=True):
    # Hajek domain ratio R = sum(w*d*y)/sum(w*d), linearized z = w*d*(y-R)/sum(w*d)
    R = float((w * d * y).sum() / (w * d).sum())
    z = w * d * (y - R) / (w * d).sum()
    tmp = pd.DataFrame({"z": z, "q": df.quarter, "r": df.repo})
    var = 0.0
    for q, g in tmp.groupby("q"):
        t = g.groupby("r").z.sum()
        n_h = len(t); N_h = len(cand[q])
        if n_h < 2:
            continue
        fpc = (1 - n_h / N_h) if use_fpc else 1.0
        var += fpc * n_h / (n_h - 1) * ((t - t.mean()) ** 2).sum()
    se = var ** 0.5
    return {"est": round(R, 4), "lo": round(R - 1.96 * se, 4), "hi": round(R + 1.96 * se, 4), "se": round(se, 5)}


res = {}
for col in ("sec_provider", "broken"):
    res[col] = ratio_ci(df[col].astype(float), df.dom, df.w)
    cap = np.percentile(df.w[df.llm == 1], 99)
    wt = df.w.clip(upper=cap)
    res[col + "_trim99"] = ratio_ci(df[col].astype(float), df.dom, wt)
w = df.w[df.llm == 1]
for col in ("sec_provider", "broken"):
    res[col + "_nofpc"] = ratio_ci(df[col].astype(float), df.dom, df.w, use_fpc=False)
res["weights_cv"] = round(float(w.std() / w.mean()), 3)
res["cap99"] = round(float(np.percentile(w, 99)), 3)
top = df[df.llm == 1].groupby("repo").w.sum().sort_values(ascending=False)
res["top_repo_weight_share"] = round(float(top.iloc[0] / top.sum()), 4)
json.dump(res, open(os.path.join(OUT, "r3_survey.json"), "w"), indent=1)
print(json.dumps(res, indent=1))

