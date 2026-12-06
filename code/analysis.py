# -*- coding: utf-8 -*-
"""Main analysis (pre-specified plan v1). Usage: python analysis.py <run_dir>
Reads notebooks.jsonl, sample.jsonl, lc_oracle.json, pin_check.json, baselines/*.json in <run_dir>.
Writes results/*.json and results/tables/*.csv. No secret values are read or written."""
import os, sys, json, math, random, collections, datetime
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor"))
import retirements as R

RUN = sys.argv[1]
OUT = os.path.join(RUN, "results"); os.makedirs(os.path.join(OUT, "tables"), exist_ok=True)
REF = pd.Timestamp(R.REF_DATE, tz="UTC")
RT = R.table()


def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None, None)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(p, 4), round(c - h, 4), round(c + h, 4))


def load():
    nbs = [json.loads(l) for l in open(os.path.join(RUN, "notebooks.jsonl"), encoding="utf-8")]
    samp = [json.loads(l) for l in open(os.path.join(RUN, "sample.jsonl"), encoding="utf-8")]
    orc = {}
    p = os.path.join(RUN, "lc_oracle.json")
    if os.path.exists(p):
        for r in json.load(open(p, encoding="utf-8")):
            orc[(r["module"], tuple(r["names"]))] = r
    pins = {}
    p = os.path.join(RUN, "pin_check.json")
    if os.path.exists(p):
        pins = json.load(open(p, encoding="utf-8"))
    return nbs, samp, orc, pins


def langchain_pinned_lt1(spec):
    if not spec or spec == "unpinned":
        return False
    v = spec.lstrip("=<>~")
    try:
        major = int(v.split(".")[0])
    except Exception:
        return False
    return spec.startswith(("==", "<=", "~=")) and major < 1 or spec.startswith("<") and major <= 1


def openai_pinned_lt1(spec):
    if not spec or spec == "unpinned":
        return False
    v = spec.lstrip("=<>~")
    try:
        major = int(v.split(".")[0])
    except Exception:
        return False
    return spec.startswith(("==", "<=", "~=")) and major < 1 or spec.startswith("<") and major <= 1


def derive(nb, orc, pins, entropy_thr=3.5, family=True, redirected_broken=False):
    d = {}
    secs = nb.get("secrets", [])
    prov = [s for s in secs if s["rule"] != "generic_assign" and not s["placeholder"]]
    gen = [s for s in secs if s["rule"] == "generic_assign" and not s["placeholder"] and s["entropy"] >= entropy_thr]
    d["sec_provider"] = int(bool(prov))
    d["sec_any"] = int(bool(prov or gen))
    d["sec_ph_only"] = int(bool(secs) and not prov and not gen)
    locs = set(s["loc"] for s in prov)
    d["sec_in_code"] = int("source_code" in locs)
    d["sec_outside_code_only"] = int(bool(prov) and "source_code" not in locs)
    d["sec_in_output"] = int("output" in locs)
    d["sec_providers"] = sorted(set(s["provider"] for s in prov))
    d["n_distinct_secrets"] = len(set(s["h8"] for s in prov))
    sp = nb.get("safe_practice", {})
    d["safe_any"] = int(any(sp.values()))
    # obsolescence events
    ev = []
    for m in nb.get("models", []):
        row, how = R.lookup(m, RT, family=family)
        if row and pd.Timestamp(row["date"], tz="UTC") <= REF:
            if row["status"] == "shutdown" or (redirected_broken and row["status"] == "redirected"):
                ev.append(("model", row["provider"], row["date"], m, how))
            elif row["status"] == "redirected":
                d["redirected_model"] = 1
    if nb.get("assistants_api"):
        ev.append(("assistants_api", "OpenAI", "2026-08-26", "assistants", "api"))
    pin = nb.get("pins", {})
    if nb.get("legacy_openai_calls") and not openai_pinned_lt1(pin.get("openai")):
        ev.append(("openai_v0", "OpenAI", "2023-11-06", ",".join(nb["legacy_openai_calls"]), "client"))
    lc = nb.get("langchain_imports", [])
    lc_broken = [i for i in lc if not orc.get((i["module"], tuple(i["names"])), {"ok": True}).get("ok", True)]
    lcpin = pin.get("langchain")
    if lc_broken:
        if langchain_pinned_lt1(lcpin):
            ok = pins.get("langchain" + lcpin, {}).get("installable")
            if ok is False:
                ev.append(("langchain_pin_uninstallable", "LangChain", "2025-10-17", lcpin, "pin"))
            d["lc_pinned_legacy"] = 1
        else:
            ev.append(("langchain_v1_import", "LangChain", "2025-10-17", f"{len(lc_broken)} imports", "import"))
    d["lc_import_any"] = int(bool(lc))
    d["events"] = ev
    d["broken"] = int(bool(ev))
    d["event_types"] = sorted(set(e[0] for e in ev))
    return d


def main():
    nbs, samp, orc, pins = load()
    ok = [n for n in nbs if n.get("fetch") == "ok" and n.get("parse_ok")]
    res = {"n_repos_sampled": len(samp), "n_repos_ok": sum(1 for s in samp if s.get("status") == "ok"),
           "n_repos_with_nb": sum(1 for s in samp if s.get("n_ipynb", 0) > 0),
           "n_nb_fetched": len(nbs), "n_nb_parsed": len(ok), "n_nb_llm": sum(1 for n in ok if n.get("uses_llm_api"))}
    rows = []
    stars = {s["full_name"]: s.get("stars", 0) for s in samp}
    for n in ok:
        d = derive(n, orc, pins)
        lc_date = pd.Timestamp(n["last_commit"]) if n.get("last_commit") else None
        rows.append({"repo": n["repo"], "quarter": n["quarter"], "llm": int(bool(n.get("uses_llm_api"))),
                     "last_commit": lc_date, "year": lc_date.year if lc_date is not None else None,
                     "n_code": n.get("n_code", 0), "stars": stars.get(n["repo"], 0),
                     "openai": int(bool(n.get("imports_openai") or any(m.startswith(("gpt", "o1", "o3", "o4", "text-", "code-", "dall")) for m in n.get("models", [])))),
                     "langchain": d["lc_import_any"],
                     "anthropic": int(any(m.startswith("claude") for m in n.get("models", []))),
                     "google": int(any(m.startswith("gemini") for m in n.get("models", []))),
                     **{k: v for k, v in d.items() if k not in ("events",)}, "events": d["events"]})
    df = pd.DataFrame(rows)
    df.to_pickle(os.path.join(OUT, "frame.pkl"))
    json.dump(res, open(os.path.join(OUT, "counts.json"), "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
