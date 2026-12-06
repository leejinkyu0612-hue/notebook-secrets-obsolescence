# -*- coding: utf-8 -*-
"""Additional analyses requested in review round R1 (post hoc; reported as such).
Usage: python r1_analyses.py <run_dir>"""
import os, sys, json, math, random, collections
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analysis import wilson

RUN = sys.argv[1]; OUT = os.path.join(RUN, "results")
df = pd.read_pickle(os.path.join(OUT, "frame.pkl"))
nbs = [json.loads(l) for l in open(os.path.join(RUN, "notebooks.jsonl"), encoding="utf-8")]
samp = [json.loads(l) for l in open(os.path.join(RUN, "sample.jsonl"), encoding="utf-8")]
ok = [n for n in nbs if n.get("fetch") == "ok" and n.get("parse_ok")]
assert len(ok) == len(df)
df["blob_sha"] = [n["blob_sha"] for n in ok]
df["nbfile"] = [n.get("nbfile") for n in ok]
llm = df[df.llm == 1].copy()
res = {}

# A1 stratified repository-level cluster bootstrap (2,000 replicates, strata = creation quarter)
rng = np.random.default_rng(20261206)
def boot(data, fn, B=2000):
    groups = {q: g for q, g in data.groupby("quarter")}
    reps_by_q = {q: {r: gg for r, gg in g.groupby("repo")} for q, g in groups.items()}
    vals = []
    for _ in range(B):
        parts = []
        for q, rep in reps_by_q.items():
            keys = list(rep)
            pick = rng.choice(len(keys), size=len(keys), replace=True)
            parts.extend(rep[keys[i]] for i in pick)
        vals.append(fn(pd.concat(parts)))
    return [round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4)]
res["A1_boot_sec_llm"] = {"p": round(llm.sec_provider.mean(), 4), "ci": boot(llm, lambda d: d.sec_provider.mean())}
res["A1_boot_broken_llm"] = {"p": round(llm.broken.mean(), 4), "ci": boot(llm, lambda d: d.broken.mean())}
sec_all = df[df.sec_provider == 1]
res["A1_boot_outside_only"] = {"p": round(sec_all.sec_outside_code_only.mean(), 4),
                               "ci": boot(df, lambda d: d[d.sec_provider == 1].sec_outside_code_only.mean() if (d.sec_provider == 1).any() else np.nan)}

# A7 inverse-probability weighted prevalence (frame = search union per quarter)
cand = collections.defaultdict(set)
for l in open(os.path.join(RUN, "candidates.jsonl"), encoding="utf-8"):
    c = json.loads(l)
    if not c.get("archived") and 0 < c.get("size_kb", 0) <= 300000:
        cand[c["quarter"]].add(c["full_name"])
nq = collections.Counter(s["quarter"] for s in samp)
mi = {s["full_name"]: s.get("n_ipynb", 0) for s in samp}
mcount = df.groupby("repo").size().to_dict()
w = []
for _, r in df.iterrows():
    Nh, nh = len(cand[r.quarter]), nq[r.quarter]
    Mi, m = mi.get(r.repo, 0), mcount[r.repo]
    w.append((Nh / nh) * (max(Mi, m) / m))
df["w"] = w
l2 = df[df.llm == 1]
res["A7_ipw"] = {"sec_provider": round(float((l2.w * l2.sec_provider).sum() / l2.w.sum()), 4),
                 "broken": round(float((l2.w * l2.broken).sum() / l2.w.sum()), 4),
                 "frame_sizes": {q: len(v) for q, v in sorted(cand.items())}}

# A5 duplicates: keep first occurrence of identical blob content
dd = llm.drop_duplicates("blob_sha")
res["A5_dedup"] = {"n": len(dd), "removed": int(len(llm) - len(dd)), "sec": wilson(int(dd.sec_provider.sum()), len(dd)), "broken": wilson(int(dd.broken.sum()), len(dd))}

# A8 notebooks modified after the reference date (head fetched 2026-12-06)
after = llm[llm.last_commit.apply(lambda t: t is not None and pd.Timestamp(t) > pd.Timestamp("2026-12-01", tz="UTC"))]
res["A8_modified_after_ref"] = {"n": len(after), "excluded_broken": wilson(int(llm.drop(after.index).broken.sum()), len(llm) - len(after))}

# A9 elapsed months since last modification (descriptive replacement for KM headline)
ref = pd.Timestamp("2026-12-01", tz="UTC")
llm["months"] = llm.last_commit.apply(lambda t: (ref - pd.Timestamp(t)).days / 30.44 if t is not None else np.nan)
bins = [-1, 6, 12, 24, 36, 100]; labels = ["0-6", "6-12", "12-24", "24-36", ">36"]
llm["mbin"] = pd.cut(llm.months, bins=bins, labels=labels)
res["A9_by_elapsed_months"] = {str(k): wilson(int(g.broken.sum()), len(g)) + (int(g.broken.sum()), len(g)) for k, g in llm.groupby("mbin", observed=True)}

# A2/E2/E3 oracle variants
def orc_stats(p):
    d = json.load(open(os.path.join(RUN, p), encoding="utf-8")); return {"statements": len(d), "resolve": sum(x["ok"] for x in d)}
res["A2_oracle"] = {"E1_py313_langchain_openai": orc_stats("lc_oracle.json"), "E3_py313_plus_classic_community_openai": orc_stats("lc_oracle_e3.json"),
                    "E2_py311_langchain_openai": orc_stats("lc_oracle_py311.json")}
p311 = json.load(open(os.path.join(os.path.dirname(RUN.rstrip("/\\")) or ".", "main_py311", "pin_check.json"))) if os.path.exists(os.path.join(os.path.dirname(RUN.rstrip("/\\")) or ".", "main_py311", "pin_check.json")) else {}
p313 = json.load(open(os.path.join(RUN, "pin_check.json")))
res["A2_pins"] = {"py313_installable": sum(v["installable"] for v in p313.values()), "py311_installable": sum(v["installable"] for v in p311.values()), "distinct": len(p313)}

# A4 baselines on parsed text vs raw JSON (notebook-level flags)
def flags(dirn):
    g = {os.path.splitext(x["nbfile"])[0] for x in json.load(open(os.path.join(RUN, dirn, "gitleaks_findings.json"), encoding="utf-8"))}
    d = {os.path.splitext(x["nbfile"])[0] for x in json.load(open(os.path.join(RUN, dirn, "detectsecrets_findings.json"), encoding="utf-8"))}
    return g, d
A = {os.path.splitext(n["nbfile"])[0] for n in ok if any(s["rule"] != "generic_assign" and not s["placeholder"] for s in n.get("secrets", []))}
g0, d0 = flags("baselines"); g1, d1 = flags("baselines_parsed")
PF = {os.path.splitext(n["nbfile"])[0] for n in ok}
g0, d0, g1, d1 = g0 & PF, d0 & PF, g1 & PF, d1 & PF
J = lambda a, b: round(len(a & b) / len(a | b), 4) if (a | b) else None
res["A4_parsed_vs_raw"] = {"gitleaks_raw": len(g0), "gitleaks_parsed": len(g1), "ds_raw": len(d0), "ds_parsed": len(d1),
                           "nbscan": len(A), "nbscan_and_gitleaks_raw": len(A & g0), "nbscan_and_gitleaks_parsed": len(A & g1),
                           "jaccard_nb_gl_parsed": J(A, g1), "jaccard_nb_ds_parsed": J(A, d1)}
json.dump(res, open(os.path.join(OUT, "r1_analyses.json"), "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))

