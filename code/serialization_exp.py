# -*- coding: utf-8 -*-
"""R1 controlled experiment (post hoc): same random, non-functional key strings in the same code line,
serialized either as a .ipynb code cell or as a .py file, with double or single quotes.
12 formats x 2 quote styles x 10 replicates = 240 pairs. Usage: python serialization_exp.py <work_dir> <gitleaks.exe> <out_json>"""
import os, sys, json, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canary, nbscan

work, gl, outp = sys.argv[1:4]
if os.path.exists(work):
    shutil.rmtree(work)
os.makedirs(work)
truth = []
k = 0
for fmt, gen in canary.FORMATS.items():
    for q in ('"', "'"):
        for rep in range(10):
            v = gen()
            line = f"API_KEY = {q}{v}{q}\n"
            base = f"s{k:04d}"; k += 1
            json.dump(canary.nb([canary.code(["import os\n", line])]), open(os.path.join(work, base + ".ipynb"), "w", encoding="utf-8"), indent=1)
            open(os.path.join(work, base + ".py"), "w", encoding="utf-8").write("import os\n" + line)
            truth.append({"base": base, "format": fmt, "quote": "double" if q == '"' else "single"})
rep = os.path.join(work, "_r.json")
subprocess.run([gl, "dir", work, "--redact=100", "--no-banner", "--report-format", "json", "--report-path", rep, "--exit-code", "0"], capture_output=True)
hits = {os.path.basename(x["File"]) for x in json.load(open(rep, encoding="utf-8"))}
for t in truth:
    t["gitleaks_ipynb"] = t["base"] + ".ipynb" in hits
    t["gitleaks_py"] = t["base"] + ".py" in hits
    r = nbscan.scan_notebook(open(os.path.join(work, t["base"] + ".ipynb"), "rb").read())
    t["nbscan_ipynb"] = any(s["rule"] != "generic_assign" and not s["placeholder"] for s in r["secrets"])
shutil.rmtree(work)
summ = {}
for key in ("gitleaks_ipynb", "gitleaks_py", "nbscan_ipynb"):
    for q in ("double", "single"):
        sub = [t for t in truth if t["quote"] == q]
        summ[f"{key}_{q}"] = f"{sum(t[key] for t in sub)}/{len(sub)}"
fmt_tab = {}
for fmt in canary.FORMATS:
    sub = [t for t in truth if t["format"] == fmt]
    fmt_tab[fmt] = {k2: f"{sum(t[k2] for t in sub if t['quote'] == 'double')}/10 dq, {sum(t[k2] for t in sub if t['quote'] == 'single')}/10 sq" for k2 in ("gitleaks_ipynb", "gitleaks_py")}
json.dump({"summary": summ, "by_format": fmt_tab, "truth": truth}, open(outp, "w"), indent=1)
print(json.dumps(summ, indent=1)); print(json.dumps(fmt_tab, indent=1))
