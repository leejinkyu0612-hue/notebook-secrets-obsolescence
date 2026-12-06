# -*- coding: utf-8 -*-
"""Descriptive tables for the paper (no new hypotheses). Usage: python descriptives.py <run_dir>"""
import os, sys, json, collections
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analysis import wilson, load, derive
import retirements as R

RUN = sys.argv[1]; OUT = os.path.join(RUN, "results")
df = pd.read_pickle(os.path.join(OUT, "frame.pkl")); llm = df[df.llm == 1]
nbs, samp, orc, pins = load()
ok = [n for n in nbs if n.get("fetch") == "ok" and n.get("parse_ok")]
d = {}
d["fetch_fail"] = sum(1 for n in nbs if n.get("fetch") != "ok")
d["parse_fail"] = sum(1 for n in nbs if n.get("fetch") == "ok" and not n.get("parse_ok"))
d["repos_by_quarter"] = collections.Counter(s["quarter"] for s in samp)
d["llm_repos"] = int(llm.repo.nunique())
d["nb_per_repo_median"] = float(df.groupby("repo").size().median())
d["last_commit_year_llm"] = {int(k): int(v) for k, v in llm.year.value_counts().sort_index().items()}
# secrets
loc = collections.Counter(); rule = collections.Counter(); distinct = set()
for n in ok:
    for s in n.get("secrets", []):
        if s["rule"] != "generic_assign" and not s["placeholder"]:
            loc[s["loc"]] += 1; rule[s["rule"]] += 1; distinct.add(s["h8"])
d["secret_matches_by_location"] = dict(loc); d["secret_matches_by_rule"] = dict(rule)
d["distinct_secret_strings"] = len(distinct)
nb_loc = collections.Counter()
for n in ok:
    ls = {s["loc"] for s in n.get("secrets", []) if s["rule"] != "generic_assign" and not s["placeholder"]}
    for l in ls:
        nb_loc[l] += 1
d["secret_notebooks_by_location"] = dict(nb_loc)
d["placeholder_only_notebooks"] = int(df.sec_ph_only.sum())
d["secret_by_year_llm"] = {int(y): wilson(int(g.sec_provider.sum()), len(g)) + (int(g.sec_provider.sum()), len(g)) for y, g in llm.dropna(subset=["year"]).groupby("year")}
d["safe_by_year_llm"] = {int(y): round(float(g.safe_any.mean()), 4) for y, g in llm.dropna(subset=["year"]).groupby("year")}
d["secret_given_safe"] = {int(k): [int(g.sec_provider.sum()), len(g)] for k, g in llm.groupby("safe_any")}
# obsolescence
d["llm_uses"] = {k: int(llm[k].sum()) for k in ("openai", "langchain", "anthropic", "google")}
ids = collections.Counter(); prov = collections.Counter()
for evs in llm.events:
    seen = set()
    for e in evs:
        if e[0] == "model" and e[3] not in seen:
            ids[e[3]] += 1; prov[e[1]] += 1; seen.add(e[3])
d["retired_model_ids_top15"] = ids.most_common(15)
d["retired_model_notebooks_by_provider"] = dict(prov)
d["lc_statements_distinct"] = len(orc); d["lc_statements_resolve"] = sum(1 for v in orc.values() if v["ok"])
lcmods = collections.Counter(k[0] for k, v in orc.items() if not v["ok"])
d["lc_failing_modules_top10"] = lcmods.most_common(10)
d["pins_distinct"] = len(pins); d["pins_installable"] = sum(v["installable"] for v in pins.values())
d["pins_langchain"] = {k: v["installable"] for k, v in pins.items() if k.startswith("langchain")}
d["lc_pinned_legacy_notebooks"] = int(llm.get("lc_pinned_legacy", pd.Series(dtype=float)).fillna(0).sum())
d["n_event_types_per_broken"] = collections.Counter(len(x) for x in llm[llm.broken == 1].event_types)
d["broken_by_year_type"] = {int(y): dict(collections.Counter(e for x in g.event_types for e in x)) for y, g in llm.dropna(subset=["year"]).groupby("year")}
d["both_secret_and_broken"] = int(((llm.sec_provider == 1) & (llm.broken == 1)).sum())
json.dump(d, open(os.path.join(OUT, "descriptives.json"), "w"), indent=1, default=str)
print(json.dumps(d, indent=1, default=str))
