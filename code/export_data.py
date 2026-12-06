# -*- coding: utf-8 -*-
"""Export value-free, de-identified notebook-level data for the replication package.
Usage: python export_data.py <run_dir> <out_csv>
Released columns: repo_hash (salted SHA-256, salt not released), creation quarter, last-commit year-month,
whole months elapsed to 2026-12-01, LLM flag, provider/framework usage flags, number of code cells, log(stars+1),
secret indicators by location, safe-practice flag, incompatibility event-type flags and broken flag."""
import os, sys, json, hashlib, secrets, math
import numpy as np, pandas as pd
RUN, OUT = sys.argv[1:3]
df = pd.read_pickle(os.path.join(RUN, "results", "frame.pkl"))
salt = secrets.token_hex(16)  # not saved anywhere
ref = pd.Timestamp("2026-12-01", tz="UTC")
rows = []
for _, r in df.iterrows():
    lc = r.last_commit
    ym = None if lc is None or pd.isna(lc) else pd.Timestamp(lc).strftime("%Y-%m")
    months = None if lc is None or pd.isna(lc) else int((ref - pd.Timestamp(lc)).days // 30.44)
    et = set(r.event_types)
    rows.append({"repo_hash": hashlib.sha256((salt + r.repo).encode()).hexdigest()[:16], "creation_quarter": r.quarter,
                 "last_commit_ym": ym, "months_elapsed": months, "llm": int(r.llm), "openai": int(r.openai), "langchain": int(r.langchain),
                 "anthropic": int(r.anthropic), "google": int(r.google), "n_code_cells": int(r.n_code), "log_stars_plus1": round(math.log1p(r.stars), 6),
                 "secret_provider": int(r.sec_provider), "secret_any": int(r.sec_any), "secret_in_code": int(r.sec_in_code),
                 "secret_in_output": int(r.sec_in_output), "secret_outside_code_only": int(r.sec_outside_code_only),
                 "safe_practice": int(r.safe_any), "ev_retired_model": int("model" in et), "ev_assistants_api": int("assistants_api" in et),
                 "ev_openai_v0": int("openai_v0" in et), "ev_langchain_import": int("langchain_v1_import" in et),
                 "ev_unresolvable_pin": int("langchain_pin_uninstallable" in et), "incompatible": int(r.broken)})
out = pd.DataFrame(rows)
out.to_csv(OUT, index=False)
print(len(out), "rows", out.columns.tolist())
