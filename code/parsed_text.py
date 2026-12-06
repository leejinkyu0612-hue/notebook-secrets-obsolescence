# -*- coding: utf-8 -*-
"""R1 additional analysis (post hoc): write a parsed-text version of each notebook (cell sources and text outputs/metadata,
binary MIME payloads skipped, JSON escaping removed) so that gitleaks and detect-secrets can be run on the same
content the notebook-aware scanner sees. Usage: python parsed_text.py <nbdir> <outdir>"""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbscan

src, dst = sys.argv[1:3]
os.makedirs(dst, exist_ok=True)
n = 0
for f in glob.glob(os.path.join(src, "*.ipynb")):
    try:
        nb = json.loads(open(f, "rb").read().decode("utf-8", "replace"))
    except Exception:
        continue
    cells = nb.get("cells") or [c for ws in nb.get("worksheets", []) for c in ws.get("cells", [])]
    parts = []
    for c in cells:
        s = c.get("source", c.get("input", ""))
        parts.append("".join(s) if isinstance(s, list) else (s or ""))
        for o in c.get("outputs", []) or []:
            parts.extend(nbscan._iter_text(o))
        if c.get("metadata"):
            parts.extend(nbscan._iter_text(c["metadata"]))
    parts.extend(nbscan._iter_text(nb.get("metadata", {})))
    open(os.path.join(dst, os.path.basename(f)[:-6] + ".txt"), "w", encoding="utf-8").write("\n".join(p for p in parts if isinstance(p, str)))
    n += 1
print(n)
