# -*- coding: utf-8 -*-
"""Exact masked contexts for the gitleaks adjudication sample using StartLine/StartColumn/EndColumn
(gitleaks re-run on the 40 sampled files only, redacted report, deleted after use).
Usage: python adjudicate_gl_exact.py <run_dir> <nbdir> <gitleaks.exe>"""
import os, sys, json, shutil, subprocess, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adjudicate_ctx import mask_all, mask_token  # noqa

RUN, NBD, GL = sys.argv[1:4]
samp = json.load(open(os.path.join(RUN, "results", "adjudication_sample.json")))["gitleaks"]
tmp = tempfile.mkdtemp()
for f in samp:
    shutil.copy(os.path.join(NBD, f), tmp)
rep = os.path.join(tmp, "_r.json")
subprocess.run([GL, "dir", tmp, "--redact=100", "--no-banner", "--report-format", "json", "--report-path", rep, "--exit-code", "0"], capture_output=True)
res = {}
for x in json.load(open(rep, encoding="utf-8")):
    fn = os.path.basename(x["File"])
    if fn.startswith("_"):
        continue
    lines = open(os.path.join(tmp, fn), encoding="utf-8", errors="replace").read().split("\n")
    ln = lines[x["StartLine"] - 1] if x["StartLine"] - 1 < len(lines) else ""
    a, b = max(0, x["StartColumn"] - 1), x["EndColumn"]
    tok = ln[a:b]
    ctx = mask_all(ln[max(0, a - 90):a]) + "§" + mask_all(ln[b:b + 50])
    res.setdefault(fn, []).append({"rule": x["RuleID"], "ctx": ctx.replace("§", mask_token(tok))})
shutil.rmtree(tmp)
out = [{"file": f, "items": res.get(f, [])[:2]} for f in samp]
json.dump(out, open(os.path.join(RUN, "results", "adjudication_contexts_gitleaks_exact.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(os.path.join(RUN, "results", "_adj_view_gl.txt"), "w", encoding="utf-8") as fh:
    for i, x in enumerate(out):
        for it in x["items"]:
            fh.write(f"{40 + i} {it['rule'][:18]} | {it['ctx'][:230]}\n")
print(len(out))
