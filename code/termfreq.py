# -*- coding: utf-8 -*-
"""Step 13: document frequency of candidate terms in the prior-work corpus (41 PDFs + 14 EMSE PDFs).
Usage: python termfreq.py <pdf_dir1> <pdf_dir2> <out_json>"""
import sys, glob, os, json, re
import fitz
d1, d2, outp = sys.argv[1:4]
docs = {}
for f in glob.glob(os.path.join(d1, "*.pdf")) + glob.glob(os.path.join(d2, "*.pdf")):
    try:
        docs[os.path.basename(f)] = re.sub(r"\s+", " ", " ".join(p.get_text() for p in fitz.open(f)).lower().replace("-\n", ""))
    except Exception:
        pass
TERMS = ["credential-shaped string", "credential", "credentials", "secret", "secrets", "hard-coded", "hardcoded", "secret leakage", "credential leakage",
         "secret detection", "secret scanner", "secret detection tool", "api key", "api keys", "computational notebook", "jupyter notebook", "notebooks",
         "deprecation", "deprecated", "retirement", "retired", "shutdown", "breaking change", "breaking changes", "incompatibility", "incompatibilities",
         "obsolescence", "obsolete", "outdated", "executability", "reproducibility", "non-executable", "dependency", "dependencies",
         "mining software repositories", "empirical study", "cell-level", "notebook-aware", "saved output", "output cell", "cell output",
         "instructional", "educational", "tutorial", "tutorials", "precision", "recall", "false positive", "false positives",
         "stratified", "cluster bootstrap", "inverse probability", "design weight", "survey weight", "effective sample size",
         "threats to validity", "construct validity", "external validity", "large language model", "llm", "large language models",
         "llm api", "hosted model", "model retirement", "serialization", "json escaping", "escaped", "placeholder", "static analysis"]
res = {t: sum(1 for txt in docs.values() if t in txt) for t in TERMS}
json.dump({"n_docs": len(docs), "df": res}, open(outp, "w"), indent=1)
print(len(docs)); print(json.dumps(res, indent=0))
