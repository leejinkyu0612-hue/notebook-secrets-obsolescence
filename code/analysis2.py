# -*- coding: utf-8 -*-
"""Pre-specified estimates (plan v1, sections 3-4). Usage: python analysis2.py <run_dir>
Requires results/frame.pkl from analysis.py. Writes results/main.json and results/sensitivity.json."""
import os, sys, json, math, random
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor"))
import statsmodels.api as sm
import statsmodels.formula.api as smf
from analysis import wilson, derive, load
import retirements as R

RUN = sys.argv[1]
OUT = os.path.join(RUN, "results")
REF = pd.Timestamp(R.REF_DATE, tz="UTC")
df = pd.read_pickle(os.path.join(OUT, "frame.pkl"))
llm = df[df.llm == 1].copy()
res = {}


def prop(sub, col):
    k, n = int(sub[col].sum()), int(len(sub))
    p, lo, hi = wilson(k, n)
    return {"k": k, "n": n, "p": p, "lo": lo, "hi": hi}


# ---------------- RQ1
res["rq1_sec_provider_all"] = prop(df, "sec_provider")
res["rq1_sec_provider_llm"] = prop(llm, "sec_provider")
res["rq1_sec_any_llm"] = prop(llm, "sec_any")
res["rq1_repos_with_secret"] = {"k": int(df.groupby("repo").sec_provider.max().sum()), "n": int(df.repo.nunique())}
sec = df[df.sec_provider == 1]
res["rq1_H1_outside_code_only"] = prop(sec, "sec_outside_code_only") if len(sec) else None
res["rq1_in_output"] = prop(sec, "sec_in_output") if len(sec) else None
prov = {}
for lst in sec.sec_providers:
    for p in lst:
        prov[p] = prov.get(p, 0) + 1
res["rq1_providers_notebooks"] = prov
res["rq1_safe_practice_llm"] = prop(llm, "safe_any")


def logit(data, formula, label):
    try:
        d = data.dropna(subset=["year"]).copy()
        d["log_code"] = np.log1p(d.n_code); d["log_stars"] = np.log1p(d.stars)
        d["year_c"] = d.year.astype(int) - 2023
        groups = pd.factorize(d.repo)[0]
        m = smf.logit(formula, data=d).fit(disp=0, cov_type="cluster", cov_kwds={"groups": groups}, maxiter=200)
        ci = m.conf_int()
        return {"model": label, "n": int(m.nobs), "n_clusters": int(len(set(groups))), "events": int(d[formula.split("~")[0].strip()].sum()),
                "terms": {k: {"OR": round(float(np.exp(m.params[k])), 3), "lo": round(float(np.exp(ci.loc[k, 0])), 3),
                              "hi": round(float(np.exp(ci.loc[k, 1])), 3), "p": round(float(m.pvalues[k]), 4)} for k in m.params.index if k != "Intercept"},
                "pseudo_r2": round(float(m.prsquared), 4)}
    except Exception as e:
        return {"model": label, "error": f"{type(e).__name__}: {e}"}


res["H2_logit_secret"] = logit(llm, "sec_provider ~ safe_any + year_c + log_code + log_stars", "H2")
# ---------------- RQ2
res["rq2_broken_llm"] = prop(llm, "broken")
et = {}
for lst in llm.event_types:
    for e in lst:
        et[e] = et.get(e, 0) + 1
res["rq2_event_types_notebooks"] = et
res["rq2_redirected_only"] = int(((llm.get("redirected_model", 0) == 1) & (llm.broken == 0)).sum()) if "redirected_model" in llm else 0
res["rq2_by_year"] = {int(y): prop(g, "broken") for y, g in llm.dropna(subset=["year"]).groupby("year")}
res["H3_logit_broken"] = logit(llm, "broken ~ year_c + openai + langchain + anthropic + google + log_code + log_stars", "H3")


# ---------------- H4 survival
def surv_frame(data, origin="last_commit"):
    rows = []
    for _, r in data.iterrows():
        t0 = r[origin]
        if t0 is None or pd.isna(t0):
            continue
        t0 = pd.Timestamp(t0)
        if t0.tzinfo is None:
            t0 = t0.tz_localize("UTC")
        dates = [pd.Timestamp(e[2], tz="UTC") for e in r["events"]]
        after = [d for d in dates if d > t0]
        before = [d for d in dates if d <= t0]
        if before:   # already broken when last modified -> time 0 event
            rows.append({"T": 0.0, "E": 1, "year": t0.year}); continue
        if after:
            rows.append({"T": (min(after) - t0).days / 30.44, "E": 1, "year": t0.year})
        else:
            rows.append({"T": max((REF - t0).days, 0) / 30.44, "E": 0, "year": t0.year})
    return pd.DataFrame(rows)


try:
    from lifelines import KaplanMeierFitter
    from lifelines.statistics import multivariate_logrank_test
    sf = surv_frame(llm)
    kmf = KaplanMeierFitter().fit(sf["T"], sf["E"])
    med = kmf.median_survival_time_
    s12 = float(kmf.survival_function_at_times(12).iloc[0])
    ci = kmf.confidence_interval_survival_function_
    idx = ci.index[ci.index <= 12].max()
    res["H4_km"] = {"n": int(len(sf)), "events": int(sf.E.sum()), "time0_broken": int(((sf["T"] == 0) & (sf.E == 1)).sum()),
                    "median_months": None if math.isinf(med) else round(float(med), 2),
                    "break_prob_12m": round(1 - s12, 4),
                    "break_prob_12m_ci": [round(1 - float(ci.loc[idx].iloc[1]), 4), round(1 - float(ci.loc[idx].iloc[0]), 4)]}
    lr = multivariate_logrank_test(sf["T"], sf["year"], sf["E"])
    res["H4_logrank_by_year"] = {"stat": round(float(lr.test_statistic), 3), "p": float(lr.p_value), "df": int(lr.degrees_of_freedom)}
    sf.to_csv(os.path.join(OUT, "tables", "survival_frame.csv"), index=False)
except Exception as e:
    res["H4_km"] = {"error": f"{type(e).__name__}: {e}"}

# ---------------- RQ3 detector comparison (notebook-level flags on files scanned by all tools)
bdir = os.path.join(RUN, "baselines")
if os.path.exists(bdir):
    nbs = [json.loads(l) for l in open(os.path.join(RUN, "notebooks.jsonl"), encoding="utf-8")]
    files = {n["nbfile"]: n for n in nbs if n.get("nbfile") and n.get("parse_ok")}
    g = {}
    for x in json.load(open(os.path.join(bdir, "gitleaks_findings.json"), encoding="utf-8")):
        g.setdefault(x["nbfile"], []).append(x["rule"])
    dsr = {}
    for x in json.load(open(os.path.join(bdir, "detectsecrets_findings.json"), encoding="utf-8")):
        dsr.setdefault(x["nbfile"], []).append(x["type"])
    A = {f for f, n in files.items() if any(s["rule"] != "generic_assign" and not s["placeholder"] for s in n.get("secrets", []))}
    G = set(g) & set(files); Dd = set(dsr) & set(files)
    jac = lambda a, b: round(len(a & b) / len(a | b), 4) if (a | b) else None
    res["rq3_flags"] = {"files": len(files), "nbscan": len(A), "gitleaks": len(G), "detect_secrets": len(Dd),
                        "jaccard_nb_gl": jac(A, G), "jaccard_nb_ds": jac(A, Dd), "jaccard_gl_ds": jac(G, Dd),
                        "only_nbscan": len(A - G - Dd), "only_gitleaks": len(G - A - Dd), "only_ds": len(Dd - A - G), "all3": len(A & G & Dd)}
    dtypes = {}
    for f in Dd:
        for t in set(dsr[f]):
            dtypes[t] = dtypes.get(t, 0) + 1
    res["rq3_detectsecrets_types_files"] = dtypes
    gtypes = {}
    for f in G:
        for t in set(g[f]):
            gtypes[t] = gtypes.get(t, 0) + 1
    res["rq3_gitleaks_rules_files"] = gtypes
    # adjudication sample (stratified, seed fixed): up to 40 files per tool
    rng = random.Random(20261206)
    samp = {}
    for name, S in (("nbscan", A), ("gitleaks", G), ("detect_secrets", Dd)):
        L = sorted(S); rng.shuffle(L); samp[name] = L[:40]
    json.dump(samp, open(os.path.join(OUT, "adjudication_sample.json"), "w"), indent=1)

json.dump(res, open(os.path.join(OUT, "main.json"), "w"), indent=1, default=str)

# ---------------- sensitivity S1-S5
sens = {}
rng = np.random.default_rng(20261206)
one = llm.groupby("repo", group_keys=False).apply(lambda g: g.sample(1, random_state=int(rng.integers(1e9))))
sens["S1_one_per_repo"] = {"sec_provider": prop(one, "sec_provider"), "broken": prop(one, "broken")}
nbs_all, samp_all, orc, pins = load()
okn = [n for n in nbs_all if n.get("fetch") == "ok" and n.get("parse_ok") and n.get("uses_llm_api")]
for thr in (3.0, 4.0):
    k = sum(derive(n, orc, pins, entropy_thr=thr)["sec_any"] for n in okn)
    sens[f"S2_entropy_{thr}"] = {"sec_any": {"k": k, "n": len(okn), "p": round(k / len(okn), 4) if okn else None}}
k = sum(derive(n, orc, pins, redirected_broken=True)["broken"] for n in okn)
sens["S3_redirected_as_broken"] = {"k": k, "n": len(okn), "p": round(k / len(okn), 4) if okn else None}
k = sum(derive(n, orc, pins, family=False)["broken"] for n in okn)
sens["S5_exact_only"] = {"k": k, "n": len(okn), "p": round(k / len(okn), 4) if okn else None}
try:
    head = {s["full_name"]: s.get("head_date") for s in samp_all}
    llm2 = llm.copy(); llm2["head"] = llm2.repo.map(head).apply(lambda x: pd.Timestamp(x) if x else None)
    sf2 = surv_frame(llm2, origin="head")
    from lifelines import KaplanMeierFitter
    k2 = KaplanMeierFitter().fit(sf2["T"], sf2["E"])
    sens["S4_head_origin"] = {"n": int(len(sf2)), "break_prob_12m": round(1 - float(k2.survival_function_at_times(12).iloc[0]), 4)}
except Exception as e:
    sens["S4_head_origin"] = {"error": str(e)}
json.dump(sens, open(os.path.join(OUT, "sensitivity.json"), "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str)[:6000])
print(json.dumps(sens, indent=1, default=str))
