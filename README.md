# notebook-secrets-obsolescence

Replication package for an empirical study of hard-coded secrets and obsolescence in public instructional Jupyter notebooks that use LLM APIs.

- PREREGISTRATION.md: analysis plan committed before the main data collection.
- code/: notebook-aware scanner (nbscan.py), stratified GitHub sampler (collect.py), provider retirement table (retirements.py), import-resolution oracle (import_oracle.py), baseline runners (baselines.py), analysis (analysis.py).
- sources/: text copies of provider deprecation pages used to build the retirement table (access dates in file names).
- data/: value-free, de-identified notebook-level features (added after collection). Secret values are never stored; repository identifiers are salted hashes.

License: MIT (code). Provider documentation excerpts remain the property of their owners and are included for verification only.

