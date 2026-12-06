# -*- coding: utf-8 -*-
"""R2 validation sample for the incompatibility classification (post hoc): stratified random sample of LLM notebooks
(40 retired-model, 40 import, 20 client-interface, all 6 Assistants, 30 without events); prints the code lines that
triggered each event (long tokens masked). Usage: python incompat_validate_ctx.py <run_dir> <nbdir>"""
import os, sys, json, re, random
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from adjudicate_ctx import mask_all
RUN, NBD = sys.argv[1:3]
df = pd.read_pickle(os.path.join(RUN, "results", "frame.pkl"))
nbs = [json.loads(l) for l in open(os.path.join(RUN, "notebooks.jsonl"), encoding="utf-8")]
ok = [n for n in nbs if n.get("fetch") == "ok" and n.get("parse_ok")]
df["nbfile"] = [n.get("nbfile") for n in ok]
llm = df[df.llm == 1]
rng = random.Random(20261207)
def has(t): return llm[llm.event_types.apply(lambda x: t in x)].index.tolist()
strata = {"model": rng.sample(has("model"), 40), "langchain_v1_import": rng.sample(has("langchain_v1_import"), 40),
          "openai_v0": rng.sample(has("openai_v0"), 20), "assistants_api": has("assistants_api"),
          "none": rng.sample(llm[llm.broken == 0].index.tolist(), 30)}
out = []
for st, idxs in strata.items():
    for i in idxs:
        r = df.loc[i]; raw = json.loads(open(os.path.join(NBD, r.nbfile), "rb").read().decode("utf-8", "replace"))
        lines = []
        for c in raw.get("cells") or []:
            if c.get("cell_type") == "code":
                s = c.get("source", ""); s = "".join(s) if isinstance(s, list) else (s or ""); lines.extend(s.split("\n"))
        ev = [e for e in r.events if e[0] == st] if st != "none" else []
        hits = []
        if st == "model":
            ids = {e[3] for e in ev}
            hits = [ln for ln in lines if any(("'" + m + "'" in ln or '"' + m + '"' in ln) for m in ids)][:3]
        elif st == "langchain_v1_import":
            hits = [ln for ln in lines if re.match(r"\s*(from|import)\s+langchain(\.|\s)", ln)][:3]
        elif st == "openai_v0":
            hits = [ln for ln in lines if re.search(r"openai\.(Completion|ChatCompletion|Embedding|Edit|Image|Moderation|FineTune|Engine)\.", ln)][:2]
            hits += [ln for ln in lines if re.search(r"pip\s+install.*openai", ln)][:1]
        elif st == "assistants_api":
            hits = [ln for ln in lines if ".beta.assistants" in ln or ".beta.threads" in ln][:2]
        else:
            hits = [ln for ln in lines if re.search(r"model\s*=|model_name\s*=|engine\s*=", ln)][:3]
        out.append({"stratum": st, "idx": int(i), "year": None if pd.isna(r.year) else int(r.year), "lines": [mask_all(h.strip())[:200] for h in hits]})
json.dump(out, open(os.path.join(RUN, "results", "incompat_validation_ctx.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(os.path.join(RUN, "results", "_incompat_view.txt"), "w", encoding="utf-8") as f:
    for k, x in enumerate(out):
        f.write(f"{k} [{x['stratum']}] " + " || ".join(x["lines"]) + "\n")
print(len(out))
