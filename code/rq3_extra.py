# -*- coding: utf-8 -*-
"""RQ3 supplementary (exploratory, after adjudication): adjudication precision, overlap details and the
quote-style mechanism for gitleaks misses. Usage: python rq3_extra.py <run_dir> <nbdir>"""
import os, sys, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbscan
from analysis import wilson

RUN, NBD = sys.argv[1:3]
R = os.path.join(RUN, "results")
lab = json.load(open(os.path.join(R, "adjudication_labels.json"), encoding="utf-8"))
out = {"precision": {}}
for tool in ("nbscan", "gitleaks", "detect_secrets"):
    L = [x["label"] for x in lab["labels"] if x["tool"] == tool]
    tp = L.count("TP"); fp = L.count("FP"); ind = L.count("IND")
    p, lo, hi = wilson(tp, tp + fp)
    out["precision"][tool] = {"TP": tp, "FP": fp, "indeterminate": ind, "precision": p, "lo": lo, "hi": hi}
nbs = [json.loads(l) for l in open(os.path.join(RUN, "notebooks.jsonl"), encoding="utf-8")]
files = {n["nbfile"]: n for n in nbs if n.get("nbfile") and n.get("parse_ok")}
G = {x["nbfile"] for x in json.load(open(os.path.join(RUN, "baselines", "gitleaks_findings.json"), encoding="utf-8"))}
A = {f for f, n in files.items() if any(s["rule"] != "generic_assign" and not s["placeholder"] for s in n.get("secrets", []))}
out["nbscan_and_gitleaks"] = len(A & G)
out["nbscan_not_gitleaks"] = len(A - G)
# quote style of provider-format secrets in code source (raw JSON): preceded by \" (escaped double quote) or '
q = {"dq_only": [0, 0], "sq_or_other": [0, 0]}  # [n_notebooks, n_detected_by_gitleaks]
for f in sorted(A):
    raw = open(os.path.join(NBD, f), "rb").read().decode("utf-8", "replace")
    n = files[f]
    if not any(s["loc"] == "source_code" and s["rule"] != "generic_assign" and not s["placeholder"] for s in n["secrets"]):
        continue
    styles = set()
    for rid, prov, rx in nbscan.COMPILED:
        for m in rx.finditer(raw):
            if nbscan.is_placeholder(m.group(0)):
                continue
            after = raw[m.end():m.end() + 2]
            styles.add("dq" if after.startswith('\\"') else "other")
    key = "dq_only" if styles == {"dq"} else "sq_or_other"
    q[key][0] += 1; q[key][1] += int(f in G)
out["code_source_secret_quote_style"] = {k: {"notebooks": v[0], "gitleaks_detected": v[1]} for k, v in q.items()}
json.dump(out, open(os.path.join(R, "rq3_extra.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
