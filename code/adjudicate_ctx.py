# -*- coding: utf-8 -*-
"""Build MASKED contexts for the adjudication sample (no secret values are written).
For each sampled (tool, file): the flagged token is replaced by <PREFIX4…len=N,classes> and +-60 chars of context are kept,
with any other long high-entropy token in the context masked too. Usage: python adjudicate_ctx.py <run_dir> <nbdir>"""
import os, sys, json, re, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbscan

RUN, NBD = sys.argv[1:3]
samp = json.load(open(os.path.join(RUN, "results", "adjudication_sample.json")))
gl = {}
for x in json.load(open(os.path.join(RUN, "baselines", "gitleaks_findings.json"), encoding="utf-8")):
    gl.setdefault(x["nbfile"], []).append(x)
ds = {}
for x in json.load(open(os.path.join(RUN, "baselines", "detectsecrets_findings.json"), encoding="utf-8")):
    ds.setdefault(x["nbfile"], []).append(x)
TOK = re.compile(r"[A-Za-z0-9_\-\+/=\.]{16,}")


def cls(v):
    c = ("a" if re.search("[a-z]", v) else "") + ("A" if re.search("[A-Z]", v) else "") + ("9" if re.search("[0-9]", v) else "") + ("s" if re.search(r"[_\-\+/=\.]", v) else "")
    return c


def mask_token(v):
    return f"<{v[:4]}…len={len(v)},{cls(v)},H={nbscan.entropy(v):.1f}>"


def mask_all(s):
    return TOK.sub(lambda m: mask_token(m.group(0)), s)


out = []
for tool, files in samp.items():
    for f in files:
        raw = open(os.path.join(NBD, f), "rb").read().decode("utf-8", "replace")
        lines = raw.split("\n")
        items = []
        if tool == "nbscan":
            for rid, prov, rx in nbscan.COMPILED:
                for m in rx.finditer(raw):
                    v = m.group(0)
                    if nbscan.is_placeholder(v):
                        continue
                    ctx = raw[max(0, m.start() - 70):m.start()] + "§" + raw[m.end():m.end() + 50]
                    items.append({"rule": rid, "ctx": mask_all(ctx).replace("§", mask_token(v)).replace("\n", " ")})
                    break
        else:
            src = gl if tool == "gitleaks" else ds
            for x in src.get(f, [])[:3]:
                ln = (x.get("line") or 1) - 1
                s = lines[ln] if 0 <= ln < len(lines) else ""
                items.append({"rule": x.get("rule") or x.get("type"), "ctx": mask_all(s.strip())[:260]})
        out.append({"tool": tool, "file": f, "items": items[:3]})
json.dump(out, open(os.path.join(RUN, "results", "adjudication_contexts.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out))
