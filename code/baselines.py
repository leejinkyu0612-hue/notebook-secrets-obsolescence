# -*- coding: utf-8 -*-
"""Run gitleaks (redacted) and detect-secrets on the temporary notebook folder; keep only notebook-level,
value-free findings. Usage: python baselines.py <nbdir> <gitleaks.exe> <out_dir>"""
import os, sys, json, subprocess, glob, hashlib

nbdir, gl, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
# --- gitleaks: directory mode, redacted report
rep = os.path.join(out, "_gitleaks_tmp.json")
subprocess.run([gl, "dir", nbdir, "--redact=100", "--no-banner", "--report-format", "json", "--report-path", rep, "--exit-code", "0", "--max-target-megabytes", "25"],
               capture_output=True, text=True)
gl_rows = []
for f in json.load(open(rep, encoding="utf-8")) if os.path.exists(rep) else []:
    gl_rows.append({"nbfile": os.path.basename(f.get("File", "")), "rule": f.get("RuleID"), "line": f.get("StartLine"),
                    "entropy": f.get("Entropy")})
os.remove(rep) if os.path.exists(rep) else None
json.dump(gl_rows, open(os.path.join(out, "gitleaks_findings.json"), "w", encoding="utf-8"), indent=1)
# --- detect-secrets: scan files (stores hashed_secret only); drop hashed values before saving
vend = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vendor")
code = ("import sys,json;sys.path.append(r'%s');from detect_secrets import SecretsCollection;from detect_secrets.settings import default_settings;"
        "files=sys.argv[1:];sc=SecretsCollection()\nwith default_settings():\n  [sc.scan_file(f) for f in files]\nprint(json.dumps(sc.json()))") % vend
files = sorted(glob.glob(os.path.join(nbdir, "*.ipynb")) + glob.glob(os.path.join(nbdir, "*.txt")))
ds_rows = []
from concurrent.futures import ThreadPoolExecutor


def _run(chunk):
    p = subprocess.run([sys.executable, "-c", code] + chunk, capture_output=True, text=True, timeout=7200)
    if p.returncode != 0:
        print(p.stderr[-800:]); return {}
    return json.loads(p.stdout.strip().splitlines()[-1])


with ThreadPoolExecutor(max_workers=16) as ex:
    results = list(ex.map(_run, [files[k:k + 40] for k in range(0, len(files), 40)]))
for res in results:
    for fpath, lst in res.items():
        for x in lst:
            ds_rows.append({"nbfile": os.path.basename(fpath), "type": x.get("type"), "line": x.get("line_number")})
json.dump(ds_rows, open(os.path.join(out, "detectsecrets_findings.json"), "w", encoding="utf-8"), indent=1)
print("gitleaks", len(gl_rows), "detect-secrets", len(ds_rows), "files", len(files))


