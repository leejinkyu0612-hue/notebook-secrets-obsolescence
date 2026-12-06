# -*- coding: utf-8 -*-
"""Numeric cross-check: every number in a manuscript must appear in the source corpus (result JSONs, analysis notes,
reference metadata) after normalization. Usage: python numcheck.py <manuscript.md> <out.txt> <source files...>"""
import re, sys, json

ms, outp, *srcs = sys.argv[1:]
def nums(t):
    t = t.replace("\u2013", "-").replace("\u2212", "-")
    out = set()
    for m in re.finditer(r"(?<![A-Za-z_])(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)", t):
        s = m.group(1).replace(",", "")
        out.add(s)
    return out
src_text = ""
for s in srcs:
    src_text += open(s, encoding="utf-8", errors="replace").read() + "\n"
S = nums(src_text)
# also add percentage forms of proportions in JSON (0.0395 -> 3.95, 39.5) and rounded variants
extra = set()
for x in list(S):
    try:
        v = float(x)
    except Exception:
        continue
    for k in (100,):
        for d in (0, 1, 2):
            extra.add(f"{round(v * k, d):.{d}f}" if d else str(int(round(v * k))))
    for d in (0, 1, 2, 3):
        extra.add(f"{round(v, d):.{d}f}" if d else str(int(round(v))))
S |= extra
text = open(ms, encoding="utf-8").read()
body = text.split("## References")[0]
M = nums(body)
missing = sorted(x for x in M if x not in S and not (len(x) == 4 and x.startswith(("19", "20"))))
open(outp, "w", encoding="utf-8").write("\n".join(missing) + "\n")
print(len(M), "numbers;", len(missing), "not found:", missing[:80])
