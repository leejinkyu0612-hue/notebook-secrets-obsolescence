# Pre-specified analysis plan (사전계획) v1 — committed before the main data collection

Study: Hard-coded secrets and obsolescence in public instructional Jupyter notebooks that use LLM APIs
Author: Jinkyu Lee (sole author). Plan date: 2026-12-06 (KST). Reference date for obsolescence: 2026-12-01.

## 1. Population and sampling (fixed)
- Sampling frame: public, non-fork, non-archived GitHub repositories whose primary language is Jupyter Notebook,
  created 2023-01-01 to 2026-09-30 (15 calendar quarters), matched by the GitHub repository search query
  `<I> <L> in:name,description,topics language:"Jupyter Notebook" created:<quarter> fork:false`
  for I in {tutorial, course, workshop, lecture, bootcamp} and L in {llm, openai, langchain, gpt} (20 queries per quarter,
  first 100 results each; union of hits). Repository size 1 KB to 300 MB.
- Stratified random sample: up to 80 repositories per creation quarter (seed 20261206; per-quarter seed "20261206-<quarter>").
- Within each repository: up to 10 .ipynb files from the default-branch HEAD (excluding .ipynb_checkpoints, files > 20 MB),
  sampled with seed "20261206-<repo>".
- Unit of analysis: notebook. Analytic subset for RQ2: notebooks that reference a hosted LLM API or framework
  (`uses_llm_api` in nbscan.py). Clustering: repository.

## 2. Measures (fixed; code in EXP_실험/code, committed with this plan)
- Secret candidate: a match of a provider-specific format rule (OpenAI, Anthropic, Google, Hugging Face, LangSmith, Tavily,
  Groq, Replicate, Pinecone, OpenRouter, GitHub, AWS) or of a generic credential-assignment rule (entropy >= 3.5 bits/char).
  Placeholder filter as in nbscan.is_placeholder. Location: code source, markdown source, saved output, metadata.
  Values are never stored or used; only rule, location, length, entropy and SHA-256 prefix (8 hex).
- Primary secret outcome: notebook contains >= 1 non-placeholder provider-format secret (any location).
- Safe-practice indicators: getpass, os.environ.get/os.getenv, google.colab userdata.get, python-dotenv.
- Obsolescence events (as of 2026-12-01):
  (a) retired model ID: exact match of a quoted model literal with an identifier listed by the provider as shut down
      (retirements.py; OpenAI, Anthropic, Google). Provider "redirected" models are reported separately (not counted as broken).
  (b) retired API: OpenAI Assistants API calls (`.beta.assistants`, `.beta.threads`), shut down 2026-08-26.
  (c) client-interface break: module-level legacy OpenAI calls (openai.ChatCompletion/Completion/Embedding/... .create)
      without a pip pin of openai < 1.0 in the notebook.
  (d) import break: a `from langchain... import ...` statement that does not resolve in a clean environment created by
      `pip install langchain openai` (import_oracle.py; langchain 1.5.2, langchain-core 1.9.1, openai 3.65.0, Python 3.13),
      unless the notebook pins langchain to < 1.0. Pinned legacy versions are checked separately for installability on
      CPython 3.13 with binary wheels only and dependencies resolved (pip install --dry-run --only-binary=:all:, pin_check.py); a pin that cannot be installed counts as broken.
- Primary obsolescence outcome: notebook has >= 1 event among (a)-(d) dated on or before 2026-12-01.
- Event date for survival analysis: earliest date among the notebook's events (model shutdown date, 2026-08-26,
  2023-11-06 for openai 1.0.0, 2025-10-17 for langchain 1.0.0) that is after the notebook's last commit date.
  Time origin: last commit touching the notebook (GitHub GraphQL history). Censoring: 2026-12-01.

## 3. Hypotheses / expectations (pre-specified, directional)
- H1 (RQ1): Among notebooks with a provider-format secret, a non-zero share has secrets only outside code source
  (outputs, markdown, metadata) — i.e., source-only scanning would miss them. Report share with Wilson 95% CI.
- H2 (RQ1): Secret presence is lower when any safe-practice indicator is present (logistic regression, cluster-robust SE by repo;
  covariates: last-commit year, number of code cells (log), repo stars (log1p)). Association only.
- H3 (RQ2): Probability of the primary obsolescence outcome increases with notebook age (last-commit cohort year);
  same model family as H2 with provider-usage indicators (OpenAI, LangChain, Anthropic, Google) as controls.
- H4 (RQ2): Kaplan-Meier time-to-first-break from last commit; report median and 12-month break probability with 95% CI;
  compare cohorts with log-rank test (exploratory beyond the main estimate).
- RQ3 (detector comparison): run gitleaks 8.30.1 (default rules, --no-git on the notebook files) and detect-secrets 1.5.0
  (default plugins) on the same files. Report per-tool counts, overlap (Jaccard on notebook-level flags), and precision on a
  stratified adjudication sample of up to 120 findings (40 per tool where available) using a written codebook on masked
  context (provider prefix, length, entropy, variable name, placeholder words). Wilson 95% CI for precision.
- RQ3b (synthetic canary benchmark, known ground truth): generate random, non-functional strings in each provider format
  covered by the rule set and place them in synthetic notebooks at four locations (code source, markdown source, saved
  stream/display output, cell or notebook metadata) and in two source forms (single-line assignment; value split across
  JSON source-list lines by an f-string/concatenation). Run all three detectors and report recall by location and form
  (exact counts). The notebook-aware rule set was written by the author, so canary formats follow its own rules; the
  benchmark therefore tests location handling, not format coverage, and this is stated as a limitation.

## 4. Sensitivity analyses (pre-specified)
- S1: one notebook per repository (random) instead of up to 10.
- S2: entropy threshold for the generic rule at 3.0 and 4.0.
- S3: treat provider "redirected" models as broken.
- S4: use repository HEAD commit date instead of file last-commit date as time origin.
- S5: count only exact identifier matches (drop the Gemini family-suffix rule in retirements.lookup).

## 5. Ethics and data handling
- No secret is validated against any service. No values stored. Repository and owner names are not reported; shared data
  use salted hashes of repository IDs. Aggregates only. Notebook files fetched for baseline tools are kept in a temporary
  folder outside the repository and deleted after scanning.

## 6. Deviations
Any change after this commit is logged in EXP_실험/deviations.md with time and reason, and labeled exploratory in the paper.



