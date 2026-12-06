# notebook-secrets-obsolescence

Replication package for "Secret exposure and outdated dependencies in educational Jupyter notebooks for large language models on GitHub: an empirical study" (Jinkyu Lee).

- PREREGISTRATION.md: analysis plan committed before the main data collection (commit 474f9f6, 2026-12-06 11:03 KST). DEVIATIONS.md lists the one implementation change.
- code/: notebook-specific scanner (nbscan.py), stratified GitHub sampler (collect.py), provider retirement table (retirements.py), import-resolution check (import_oracle.py), pin installability (pin_check.py), detector runners (baselines.py, parsed_text.py), synthetic canary and serialization experiments (canary.py, serialization_exp.py), analyses (analysis.py, analysis2.py, descriptives.py, r1_analyses.py, r1b_analyses.py, r2_values.py, r3_survey.py, rq3_extra.py), data export (export_data.py), number check (numcheck.py).
- data/notebooks_value_free.csv: one row per analyzed notebook (5,413 rows). Repository identifiers are salted hashes (salt not released); dates are year-month; derived variables log(stars+1) and months elapsed reproduce Table 3 and Fig. 3a. No secret value, string hash, file path or repository name is included.
- results/: JSON outputs of all analyses, manual labels (masked-context codebook labels), import-check and pin results.
- sources/: provider deprecation pages used for the retirement table (access dates in file names). The gitleaks default configuration is referenced by URL in sources/README_sources.md.
- figures/: scripts that regenerate Figs. 1-4 from results/.

Ethics: no credential was validated against any service; raw notebook files were processed locally and deleted after analysis.

License: MIT (code). Provider documentation excerpts remain the property of their owners and are included for verification only.
