# -*- coding: utf-8 -*-
"""Values requested by the R1 revision's author checks (post hoc). Usage: python r1b_analyses.py <run_dir> <nbdir> <py311_pin_json>"""
import os, sys, json, re, hashlib, collections
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor"))
from analysis import wilson, derive, load
import statsmodels.formula.api as smf

RUN, NBD, P311 = sys.argv[1:4]
OUT = os.path.join(RUN, "results")
df = pd.read_pickle(os.path.join(OUT, "frame.pkl"))
nbs, samp, orc, pins = load()
ok = [n for n in nbs if n.get("fetch") == "ok" and n.get("parse_ok")]
res = {}
llm_idx = [i for i, n in enumerate(ok) if n.get("uses_llm_api")]
llm = df[df.llm == 1].copy()

# 13: location breakdown among LLM notebooks with secrets
c = collections.Counter()
for i in llm_idx:
    n = ok[i]
    ls = {s["loc"] for s in n.get("secrets", []) if s["rule"] != "generic_assign" and not s["placeholder"]}
    for l in ls:
        c[l] += 1
    if ls and "source_code" not in ls:
        c["outside_only"] += 1
res["loc_llm127"] = dict(c)

# 12: hosted-API evidence vs framework-only
def hosted(n):
    code_models = n.get("models", [])
    return bool(n.get("imports_openai") or code_models or n.get("legacy_openai_calls") or n.get("assistants_api"))
llm["hosted"] = [int(hosted(ok[i])) for i in llm_idx]
res["hosted_split"] = {str(h): {"n": int(len(g)), "sec": wilson(int(g.sec_provider.sum()), len(g)), "incompat": wilson(int(g.broken.sum()), len(g))} for h, g in llm.groupby("hosted")}

# 14: pins evaluated on CPython 3.11
p311 = json.load(open(P311))
k311 = sum(derive(ok[i], orc, p311)["broken"] for i in llm_idx)
res["incompat_py311_pins"] = wilson(k311, len(llm_idx)) + (k311, len(llm_idx))

# 15: H3 excluding the LangChain import component from the outcome
llm["broken_wo_lc"] = [int(any(e[0] not in ("langchain_v1_import", "langchain_pin_uninstallable") for e in ev)) for ev in llm.events]
d = llm.dropna(subset=["year"]).copy(); d["year_c"] = d.year.astype(int) - 2023; d["log_code"] = np.log1p(d.n_code); d["log_stars"] = np.log1p(d.stars)
g = pd.factorize(d.repo)[0]
m = smf.logit("broken_wo_lc ~ year_c + openai + langchain + anthropic + google + log_code + log_stars", data=d).fit(disp=0, cov_type="cluster", cov_kwds={"groups": g})
ci = m.conf_int()
res["H3_wo_lc"] = {"events": int(d.broken_wo_lc.sum()), "n": int(len(d)), "terms": {k: [round(float(np.exp(m.params[k])), 3), round(float(np.exp(ci.loc[k, 0])), 3), round(float(np.exp(ci.loc[k, 1])), 3)] for k in m.params.index if k != "Intercept"}}

# 20: repeated S1 draws and near-duplicate code
rng = np.random.default_rng(20261206)
s_sec, s_brk = [], []
for b in range(200):
    one = llm.groupby("repo", group_keys=False).apply(lambda gg: gg.iloc[[int(rng.integers(len(gg)))]])
    s_sec.append(one.sec_provider.mean()); s_brk.append(one.broken.mean())
res["S1_repeated_200"] = {"sec_mean": round(float(np.mean(s_sec)), 4), "sec_range": [round(float(np.min(s_sec)), 4), round(float(np.max(s_sec)), 4)],
                          "incompat_mean": round(float(np.mean(s_brk)), 4), "incompat_range": [round(float(np.min(s_brk)), 4), round(float(np.max(s_brk)), 4)]}
def codehash(n):
    raw = json.loads(open(os.path.join(NBD, n["nbfile"]), "rb").read().decode("utf-8", "replace"))
    cells = raw.get("cells") or []
    code = "\n".join(("".join(c.get("source", "")) if isinstance(c.get("source"), list) else (c.get("source") or "")) for c in cells if c.get("cell_type") == "code")
    code = re.sub(r"\s+", " ", code).strip()
    return hashlib.sha256(code.encode()).hexdigest()
llm["chash"] = [codehash(ok[i]) for i in llm_idx]
dd = llm.drop_duplicates("chash")
res["near_dup_codehash"] = {"n": int(len(dd)), "removed": int(len(llm) - len(dd)), "sec": wilson(int(dd.sec_provider.sum()), len(dd)), "incompat": wilson(int(dd.broken.sum()), len(dd))}

# 22: model-ID events whose literal occurs only in commented lines
only_comment = 0; model_nb = 0
for i in llm_idx:
    n = ok[i]
    evm = [e for e in df.iloc[i].events if e[0] == "model"]
    if not evm:
        continue
    model_nb += 1
    raw = json.loads(open(os.path.join(NBD, n["nbfile"]), "rb").read().decode("utf-8", "replace"))
    lines = []
    for cc in raw.get("cells") or []:
        if cc.get("cell_type") == "code":
            s = cc.get("source", ""); s = "".join(s) if isinstance(s, list) else (s or "")
            lines.extend(s.split("\n"))
    ids = {e[3] for e in evm}
    live = any(any(("'" + mid + "'" in ln or '"' + mid + '"' in ln) and not ln.lstrip().startswith("#") for ln in lines) for mid in ids)
    if not live:
        only_comment += 1
res["model_events_comment_only"] = {"notebooks_with_model_event": model_nb, "only_in_comments": only_comment}

# 19: IPW by year with bootstrap CI (repository resampling within quarter)
cand = collections.defaultdict(set)
for l in open(os.path.join(RUN, "candidates.jsonl"), encoding="utf-8"):
    cc = json.loads(l)
    if not cc.get("archived") and 0 < cc.get("size_kb", 0) <= 300000:
        cand[cc["quarter"]].add(cc["full_name"])
nq = collections.Counter(s["quarter"] for s in samp); mi = {s["full_name"]: s.get("n_ipynb", 0) for s in samp}
mc = df.groupby("repo").size().to_dict()
df["w"] = [(len(cand[q]) / nq[q]) * (max(mi.get(r, 0), mc[r]) / mc[r]) for q, r in zip(df.quarter, df.repo)]
L = df[df.llm == 1]
def wmean(d, col): return float((d.w * d[col]).sum() / d.w.sum())
reps = {q: {r: gg for r, gg in g2.groupby("repo")} for q, g2 in L.groupby("quarter")}
bs_s, bs_b = [], []
for _ in range(1000):
    parts = []
    for q, rep in reps.items():
        keys = list(rep); pick = rng.choice(len(keys), size=len(keys), replace=True); parts.extend(rep[keys[j]] for j in pick)
    B = pd.concat(parts); bs_s.append(wmean(B, "sec_provider")); bs_b.append(wmean(B, "broken"))
res["ipw_ci"] = {"sec": [round(wmean(L, "sec_provider"), 4), round(float(np.percentile(bs_s, 2.5)), 4), round(float(np.percentile(bs_s, 97.5)), 4)],
                 "incompat": [round(wmean(L, "broken"), 4), round(float(np.percentile(bs_b, 2.5)), 4), round(float(np.percentile(bs_b, 97.5)), 4)]}
res["ipw_by_year"] = {int(y): {"sec": round(wmean(g3, "sec_provider"), 4), "incompat": round(wmean(g3, "broken"), 4)} for y, g3 in L.dropna(subset=["year"]).groupby("year")}
res["pins_breakdown"] = {"langchain": sum(1 for k in pins if k.startswith("langchain")), "openai": sum(1 for k in pins if k.startswith("openai"))}
json.dump(res, open(os.path.join(OUT, "r1b_analyses.json"), "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
