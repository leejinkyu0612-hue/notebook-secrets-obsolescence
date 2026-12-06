# -*- coding: utf-8 -*-
"""Notebook-aware static scanner for (1) hard-coded secrets and (2) obsolescence markers.

Design rules (fixed before the main run, see S04_연구주제/사전계획.md):
- Secret VALUES are never written to disk. Only provider, rule id, location, length,
  Shannon entropy, placeholder flag and the first 8 hex chars of SHA-256(value) are kept.
- No secret is ever used or validated against a live service.
"""
import json, re, math, hashlib, ast

# ---------------------------------------------------------------- secrets
SECRET_RULES = [
    # (rule_id, provider, regex)  -- provider-specific formats (public documentation / gitleaks rules)
    ("openai_proj", "OpenAI", r"sk-proj-[A-Za-z0-9_\-]{40,}"),
    ("openai_svc", "OpenAI", r"sk-svcacct-[A-Za-z0-9_\-]{40,}"),
    ("openai_legacy", "OpenAI", r"sk-[A-Za-z0-9]{20}T3BlbkFJ[A-Za-z0-9]{20}"),
    ("openrouter", "OpenRouter", r"sk-or-v1-[a-f0-9]{64}"),
    ("anthropic", "Anthropic", r"sk-ant-(?:api|admin)\d{2}-[A-Za-z0-9_\-]{80,}"),
    ("openai_generic", "OpenAI", r"(?<![A-Za-z0-9_\-])sk-[A-Za-z0-9]{40,60}(?![A-Za-z0-9_\-])"),
    ("google_api", "Google", r"AIza[0-9A-Za-z_\-]{35}"),
    ("huggingface", "HuggingFace", r"hf_[A-Za-z]{34}"),
    ("langsmith", "LangChain", r"lsv2_(?:pt|sk)_[a-f0-9]{32}_[a-f0-9]{10}"),
    ("tavily", "Tavily", r"tvly-(?:dev-)?[A-Za-z0-9]{32}"),
    ("groq", "Groq", r"gsk_[A-Za-z0-9]{52}"),
    ("replicate", "Replicate", r"r8_[A-Za-z0-9]{37}"),
    ("pinecone", "Pinecone", r"pcsk_[A-Za-z0-9_]{50,}"),
    ("github_pat", "GitHub", r"(?:ghp|gho|ghs)_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{82}"),
    ("aws_akid", "AWS", r"(?:AKIA|ASIA)[0-9A-Z]{16}"),
]
# generic assignment rule: a credential-like variable name assigned a quoted literal
GENERIC_ASSIGN = re.compile(
    r"(?i)\b([A-Za-z_]{0,30}(?:api[_\-]?key|apikey|secret|token|access[_\-]?key|auth)[A-Za-z_]{0,30})[\"']?\s*[\]\)]?\s*[:=]\s*[rbuf]?[\"']([A-Za-z0-9_\-\.]{20,200})[\"']")
PLACEHOLDER = re.compile(r"(?i)(x{4,}|\.\.\.|your|<|>|example|dummy|sample|test|placeholder|insert|replace|here|fake|changeme|redacted|\*{3,}|0{8,}|1234)")
COMPILED = [(rid, prov, re.compile(rx)) for rid, prov, rx in SECRET_RULES]


def entropy(s):
    if not s:
        return 0.0
    from collections import Counter
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())


def is_placeholder(v):
    if PLACEHOLDER.search(v):
        return True
    core = re.sub(r"^(sk-proj-|sk-|AIza|hf_|lsv2_|tvly-|gsk_|r8_|pcsk_|ghp_)", "", v)
    if len(set(core)) <= 4:
        return True
    return False


def h8(v):
    return hashlib.sha256(v.encode("utf-8", "ignore")).hexdigest()[:8]


def find_secrets(text):
    """Return list of dicts (no values)."""
    out, spans = [], []
    for rid, prov, rx in COMPILED:
        for m in rx.finditer(text):
            if any(a <= m.start() < b for a, b in spans):
                continue
            v = m.group(0)
            spans.append((m.start(), m.end()))
            out.append({"rule": rid, "provider": prov, "len": len(v), "entropy": round(entropy(v), 3),
                        "placeholder": is_placeholder(v), "h8": h8(v)})
    for m in GENERIC_ASSIGN.finditer(text):
        v = m.group(2)
        if any(a <= m.start(2) < b for a, b in spans):
            continue
        e = entropy(v)
        if e < 3.5:
            continue
        name = m.group(1).lower()
        if any(k in name for k in ("tokenizer", "token_len", "max_token", "tokens", "num_token")):
            continue
        spans.append((m.start(2), m.end(2)))
        out.append({"rule": "generic_assign", "provider": "Unknown", "len": len(v), "entropy": round(e, 3),
                    "placeholder": is_placeholder(v), "h8": h8(v)})
    return out


SAFE_PRACTICE = {
    "getpass": re.compile(r"\bgetpass\s*\("),
    "env_get": re.compile(r"os\.environ\.get\(|os\.getenv\(|os\.environ\[[\"'][A-Z_]+[\"']\]\s*(?!=)"),
    "colab_userdata": re.compile(r"userdata\.get\("),
    "dotenv": re.compile(r"load_dotenv\(|from dotenv"),
}

# ---------------------------------------------------------------- obsolescence
MODEL_LITERAL = re.compile(
    r"[\"']((?:models/)?(?:gpt-[0-9][\w\.\-]*|gpt-35-turbo[\w\.\-]*|chatgpt-4o-latest|text-davinci-\d{3}|text-curie-\d{3}|text-babbage-\d{3}|text-ada-\d{3}|code-davinci-\d{3}|code-cushman-\d{3}|davinci-\d{3}|babbage-\d{3}|text-embedding-[\w\-]+|text-similarity-[\w\-]+|text-search-[\w\-]+|o1(?:-[\w\-]+)?|o3(?:-[\w\-]+)?|o4-mini[\w\-]*|claude-[\w\.\-@]+|gemini-[\w\.\-]+|chat-bison[\w@\-]*|text-bison[\w@\-]*|embedding-gecko[\w@\-]*|textembedding-gecko[\w@\-]*))[\"']")
LEGACY_OPENAI_CALL = re.compile(r"\bopenai\.(Completion|ChatCompletion|Embedding|Edit|Image|Moderation|FineTune|Engine)\.(create|acreate|list|retrieve)\b")
ASSISTANTS_CALL = re.compile(r"\.beta\.(assistants|threads)\.")
PIP_LINE = re.compile(r"^\s*[!%]\s*pip3?\s+install\s+(.+)$", re.M)
LC_IMPORT = re.compile(r"^\s*(?:from\s+(langchain(?:\.[\w\.]+)?)\s+import\s+([^\n#]+)|import\s+(langchain(?:\.[\w\.]+)?))", re.M)
# LangChain 1.0 kept only these top-level namespaces in the `langchain` package
LC1_KEPT = ("langchain.agents", "langchain.messages", "langchain.tools", "langchain.chat_models.init_chat_model",
            "langchain.embeddings.init_embeddings", "langchain.rate_limiters")


def pip_pins(code):
    pins = {}
    for m in PIP_LINE.finditer(code):
        for tok in re.split(r"\s+", m.group(1)):
            tok = tok.strip("\"'")
            mm = re.match(r"^([A-Za-z0-9_\-\.]+)\s*(==|<=|<|~=|>=)\s*([0-9][\w\.\*]*)", tok)
            if mm:
                pins[mm.group(1).lower().replace("_", "-")] = mm.group(2) + mm.group(3)
            elif re.match(r"^[A-Za-z][A-Za-z0-9_\-\.]+$", tok) and not tok.startswith("-"):
                pins.setdefault(tok.lower().replace("_", "-"), "unpinned")
    return pins


BINARY_MIME = ("image/", "video/", "audio/", "application/pdf", "application/vnd.jupyter.widget")


def _iter_text(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, list):
        if all(isinstance(x, str) for x in obj):
            yield "".join(obj)
        else:
            for x in obj:
                yield from _iter_text(x)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str) and k.startswith(BINARY_MIME):
                continue  # base64 media payloads are not text (and can match key formats by chance)
            yield from _iter_text(v)


def scan_notebook(raw_bytes):
    """Return a dict of notebook-level features. Never returns secret values."""
    res = {"parse_ok": False}
    try:
        nb = json.loads(raw_bytes.decode("utf-8", "replace"))
    except Exception as e:
        res["parse_error"] = type(e).__name__
        return res
    cells = nb.get("cells")
    if cells is None and "worksheets" in nb:  # nbformat 3
        cells = [c for ws in nb.get("worksheets", []) for c in ws.get("cells", [])]
    cells = cells or []
    res.update({"parse_ok": True, "nbformat": nb.get("nbformat"), "n_cells": len(cells),
                "n_code": sum(1 for c in cells if c.get("cell_type") == "code"),
                "n_with_outputs": sum(1 for c in cells if c.get("outputs")),
                "colab": "colab" in json.dumps(nb.get("metadata", {}))[:20000]})
    code = "\n".join("".join(c.get("source", "")) if isinstance(c.get("source"), list) else (c.get("source") or c.get("input") or "")
                     for c in cells if c.get("cell_type") == "code")
    secrets = []
    for i, c in enumerate(cells):
        ctype = c.get("cell_type")
        src = c.get("source", c.get("input", ""))
        src = "".join(src) if isinstance(src, list) else (src or "")
        for f in find_secrets(src):
            f["loc"] = "source_code" if ctype == "code" else "source_markdown"
            f["cell"] = i
            secrets.append(f)
        for o in c.get("outputs", []) or []:
            for t in _iter_text(o):
                for f in find_secrets(t):
                    f["loc"] = "output"
                    f["cell"] = i
                    secrets.append(f)
        md = c.get("metadata")
        if md:
            for t in _iter_text(md):
                for f in find_secrets(t):
                    f["loc"] = "metadata"
                    f["cell"] = i
                    secrets.append(f)
    for t in _iter_text(nb.get("metadata", {})):
        for f in find_secrets(t):
            f["loc"] = "metadata"
            f["cell"] = -1
            secrets.append(f)
    res["secrets"] = secrets
    res["safe_practice"] = {k: bool(rx.search(code)) for k, rx in SAFE_PRACTICE.items()}
    # obsolescence markers
    res["models"] = sorted(set(m.group(1).replace("models/", "") for m in MODEL_LITERAL.finditer(code)))
    res["legacy_openai_calls"] = sorted(set(m.group(1) for m in LEGACY_OPENAI_CALL.finditer(code)))
    res["assistants_api"] = bool(ASSISTANTS_CALL.search(code))
    res["pins"] = pip_pins(code)
    lc = []
    for m in LC_IMPORT.finditer(code):
        mod = m.group(1) or m.group(3)
        names = [n.strip().split(" as ")[0].strip("() ") for n in (m.group(2) or "").split(",") if n.strip()]
        lc.append({"module": mod, "names": names})
    res["langchain_imports"] = lc
    res["imports_openai"] = bool(re.search(r"^\s*(import openai|from openai)", code, re.M))
    res["uses_llm_api"] = bool(res["imports_openai"] or lc or res["models"] or re.search(
        r"google\.generativeai|from google import genai|anthropic|langchain|llama_index|ChatOpenAI|OpenAI\(", code))
    return res

