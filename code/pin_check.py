# -*- coding: utf-8 -*-
"""Installability of pinned legacy versions on Python 3.13 (pip --dry-run, no install).
Usage: python pin_check.py <run_dir>  -> writes <run_dir>/pin_check.json  {"langchain==0.0.300": {"installable": bool, "err": str}}"""
import os, sys, json, subprocess
RUN = sys.argv[1]
pins = set()
for l in open(os.path.join(RUN, "notebooks.jsonl"), encoding="utf-8"):
    r = json.loads(l)
    for pkg in ("langchain", "openai"):
        v = (r.get("pins") or {}).get(pkg)
        if v and v != "unpinned":
            pins.add(pkg + v)
out = {}
p = os.path.join(RUN, "pin_check.json")
if os.path.exists(p):
    out = json.load(open(p, encoding="utf-8"))
env = dict(os.environ, PIP_DISABLE_PIP_VERSION_CHECK="1")
for spec in sorted(pins):
    if spec in out:
        continue
    q = subprocess.run([sys.executable, "-m", "pip", "install", "--isolated", "--dry-run", "--only-binary=:all:", "--quiet", spec],
                       capture_output=True, text=True, env=env, timeout=300)
    q2 = None  # binary-only resolution with dependencies on this CPython 3.13 interpreter
    ok = q.returncode == 0 or (q2 is not None and q2.returncode == 0)
    out[spec] = {"installable": ok, "wheel": q.returncode == 0, "err": "" if ok else (q2 or q).stderr.strip()[-300:]}
    json.dump(out, open(p, "w", encoding="utf-8"), indent=1)
print(len(out), "pins;", sum(v["installable"] for v in out.values()), "installable")

