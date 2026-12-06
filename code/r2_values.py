# -*- coding: utf-8 -*-
"""Values for the R2 author checks (post hoc). Usage: python r2_values.py <run_dir>"""
import os, sys, json, collections
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analysis import wilson
RUN = sys.argv[1]; OUT = os.path.join(RUN, "results")
df = pd.read_pickle(os.path.join(OUT, "frame.pkl")); llm = df[df.llm == 1].copy()
res = {}
# 25/127 outside-only among LLM notebooks with secrets: Wilson + stratified cluster bootstrap
s = llm[llm.sec_provider == 1]
res["outside_only_llm"] = {"k": int(s.sec_outside_code_only.sum()), "n": len(s), "wilson": wilson(int(s.sec_outside_code_only.sum()), len(s))}
rng = np.random.default_rng(20261206)
reps = {q: {r: g for r, g in gq.groupby("repo")} for q, gq in llm.groupby("quarter")}
vals = []
for _ in range(2000):
    parts = []
    for q, rep in reps.items():
        ks = list(rep); pick = rng.choice(len(ks), size=len(ks), replace=True); parts.extend(rep[ks[i]] for i in pick)
    b = pd.concat(parts); bb = b[b.sec_provider == 1]
    if len(bb): vals.append(bb.sec_outside_code_only.mean())
res["outside_only_llm"]["boot"] = [round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4)]
# provider-side vs environment-dependent incompatibility
prov = {"model", "assistants_api"}; env = {"openai_v0", "langchain_v1_import", "langchain_pin_uninstallable"}
def cls(ev):
    t = set(ev); p = bool(t & prov); e = bool(t & env)
    return "both" if p and e else "provider_only" if p else "environment_only" if e else "neither"
c = collections.Counter(cls(x) for x in llm.event_types)
res["incompat_split"] = {k: [v, round(v / len(llm), 4)] for k, v in c.items()}
# weight distribution and Kish effective sample size (LLM notebooks)
cand = collections.defaultdict(set)
for l in open(os.path.join(RUN, "candidates.jsonl"), encoding="utf-8"):
    cc = json.loads(l)
    if not cc.get("archived") and 0 < cc.get("size_kb", 0) <= 300000:
        cand[cc["quarter"]].add(cc["full_name"])
samp = [json.loads(l) for l in open(os.path.join(RUN, "sample.jsonl"), encoding="utf-8")]
nq = collections.Counter(x["quarter"] for x in samp); mi = {x["full_name"]: x.get("n_ipynb", 0) for x in samp}
mc = df.groupby("repo").size().to_dict()
w = np.array([(len(cand[q]) / nq[q]) * (max(mi.get(r, 0), mc[r]) / mc[r]) for q, r in zip(llm.quarter, llm.repo)])
res["weights"] = {"min": round(float(w.min()), 3), "p25": round(float(np.percentile(w, 25)), 3), "median": round(float(np.median(w)), 3),
                  "p75": round(float(np.percentile(w, 75)), 3), "max": round(float(w.max()), 3), "kish_ess": round(float(w.sum() ** 2 / (w ** 2).sum()), 1), "n": len(w)}
json.dump(res, open(os.path.join(OUT, "r2_values.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
