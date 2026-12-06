# -*- coding: utf-8 -*-
"""Provider retirement table (reference date 2026-12-01).
Sources (saved in EXP_실험/sources):
  OA  = OpenAI Deprecations page, Wayback snapshot 2026-08-11 (openai_deprecations_wayback_20260811212519.*)
        + live page 2026-12-06 (openai_deprecations_live_20261206.html)
  AN  = Anthropic model deprecations page, accessed 2026-12-06 (anthropic_model_deprecations_20261206.*)
  GO  = Google Gemini API deprecations page, accessed 2026-12-06 (google_gemini_deprecations_20261206.*)
status: 'shutdown' = requests fail after the date; 'redirected' = provider silently routes requests
to another model after the date (code runs but the model changes).
Only identifiers explicitly listed by the provider are included (no inference of unlisted aliases).
"""
REF_DATE = "2026-12-01"

_OA = [
    ("2023-03-23", "code-davinci-002 code-davinci-001 code-cushman-002 code-cushman-001"),
    ("2024-01-04", "text-ada-001 text-babbage-001 text-curie-001 text-davinci-001 text-davinci-002 text-davinci-003 ada babbage curie davinci "
                   "text-davinci-edit-001 code-davinci-edit-001 text-similarity-ada-001 text-search-ada-doc-001 text-search-ada-query-001 "
                   "code-search-ada-code-001 code-search-ada-text-001 text-similarity-babbage-001 text-search-babbage-doc-001 "
                   "text-search-babbage-query-001 code-search-babbage-code-001 code-search-babbage-text-001 text-similarity-curie-001 "
                   "text-search-curie-doc-001 text-search-curie-query-001 text-similarity-davinci-001 text-search-davinci-doc-001 text-search-davinci-query-001"),
    ("2024-09-13", "gpt-3.5-turbo-0301 gpt-3.5-turbo-0613 gpt-3.5-turbo-16k-0613"),
    ("2024-12-06", "gpt-4-vision-preview gpt-4-1106-vision-preview"),
    ("2025-06-06", "gpt-4-32k gpt-4-32k-0613 gpt-4-32k-0314"),
    ("2025-07-14", "gpt-4.5-preview"),
    ("2025-07-28", "o1-preview"),
    ("2025-10-10", "gpt-4o-realtime-preview-2024-10-01 gpt-4o-audio-preview-2024-10-01"),
    ("2025-10-27", "o1-mini text-moderation-007 text-moderation-stable text-moderation-latest"),
    ("2026-02-12", "codex-mini-latest"),
    ("2026-02-17", "chatgpt-4o-latest"),
    ("2026-03-26", "gpt-4-0314 gpt-4-0125-preview gpt-4-turbo-preview"),
    ("2026-05-07", "gpt-4o-realtime-preview gpt-4o-realtime-preview-2025-06-03 gpt-4o-realtime-preview-2024-12-17 gpt-4o-mini-realtime-preview gpt-4o-audio-preview gpt-4o-mini-audio-preview"),
    ("2026-05-12", "dall-e-2 dall-e-3"),
    ("2026-07-23", "computer-use-preview computer-use-preview-2025-03-11 gpt-4o-mini-search-preview-2025-03-11 gpt-4o-search-preview-2025-03-11 "
                   "gpt-5-chat-latest gpt-5-codex gpt-5.1-chat-latest gpt-5.1-codex gpt-5.1-codex-max gpt-5.1-codex-mini o3-deep-research "
                   "o3-deep-research-2025-06-26 o4-mini-deep-research o4-mini-deep-research-2025-06-26 gpt-5.2-codex"),
    ("2026-08-10", "gpt-5.2-chat-latest gpt-5.3-chat-latest"),
    ("2026-09-24", "sora-2 sora-2-pro sora-2-2025-10-06 sora-2-2025-12-08 sora-2-pro-2025-10-06"),
    ("2026-09-28", "gpt-3.5-turbo-instruct babbage-002 davinci-002 gpt-3.5-turbo-1106"),
    ("2026-10-23", "gpt-3.5-turbo-0125 gpt-3.5-turbo gpt-4-0613 gpt-4 gpt-4-1106-preview gpt-4-turbo gpt-4-turbo-2024-04-09 gpt-4.1-nano "
                   "gpt-4.1-nano-2025-04-14 gpt-4o-2024-05-13 gpt-image-1 o1 o1-2024-12-17 o1-pro o1-pro-2025-03-19 o3-mini o3-mini-2025-01-31 "
                   "o4-mini o4-mini-2025-04-16"),
]
_AN = [
    ("2024-11-06", "claude-1.0 claude-1.1 claude-1.2 claude-1.3 claude-instant-1.0 claude-instant-1.1 claude-instant-1.2"),
    ("2025-07-21", "claude-2.0 claude-2.1 claude-3-sonnet-20240229"),
    ("2025-10-28", "claude-3-5-sonnet-20240620 claude-3-5-sonnet-20241022"),
    ("2026-01-05", "claude-3-opus-20240229"),
    ("2026-02-19", "claude-3-7-sonnet-20250219 claude-3-5-haiku-20241022"),
    ("2026-04-20", "claude-3-haiku-20240307"),
    ("2026-06-15", "claude-sonnet-4-20250514 claude-opus-4-20250514"),
    ("2026-08-05", "claude-opus-4-1-20250805"),
    ("2026-11-30", "claude-sonnet-4-5-20250929 claude-sonnet-4-5"),
]
_GO_SHUT = [
    # GC = Gemini API changelog (google_gemini_changelog_20261206.*): 2025-02-18 "Gemini 1.0 Pro is no longer supported";
    # 2025-09-29 "The following Gemini 1.5 models are now shut down: gemini-1.5-pro, gemini-1.5-flash-8b, gemini-1.5-flash".
    ("2025-02-18", "gemini-1.0-pro gemini-pro"),
    ("2025-09-29", "gemini-1.5-pro gemini-1.5-flash-8b gemini-1.5-flash"),
    ("2025-11-18", "gemini-2.5-flash-preview-05-20"),
    ("2025-12-02", "gemini-2.5-pro-preview-03-25 gemini-2.5-pro-preview-05-06 gemini-2.5-pro-preview-06-05"),
    ("2025-12-09", "gemini-2.0-flash-lite-preview gemini-2.0-flash-lite-preview-02-05"),
    ("2026-02-17", "gemini-2.5-flash-preview-09-2025"),
    ("2026-03-09", "gemini-3-pro-preview"),
    ("2026-03-31", "gemini-2.5-flash-lite-preview-09-2025"),
    ("2026-05-25", "gemini-3.1-flash-lite-preview"),
    ("2026-06-01", "gemini-2.0-flash gemini-2.0-flash-001 gemini-2.0-flash-lite gemini-2.0-flash-lite-001"),
    ("2026-07-28", "gemini-2.5-computer-use-preview-10-2025"),
]
_GO_REDIR = [
    ("2026-12-01", "gemini-2.5-pro gemini-2.5-flash"),
]


# family rule: versioned suffixes of a listed family id (e.g. gemini-1.5-pro-002, gemini-1.5-flash-latest, gemini-1.0-pro-001)
FAMILY_SUFFIX = ("-001", "-002", "-latest", "-exp-0827", "-exp-0801")
FAMILY_IDS = ("gemini-1.0-pro", "gemini-1.5-pro", "gemini-1.5-flash", "gemini-1.5-flash-8b")


def lookup(model, rows, family=True):
    m = model.lower().strip()
    if m in rows:
        return rows[m], "exact"
    if family:
        for f in FAMILY_IDS:
            for suf in FAMILY_SUFFIX:
                if m == f + suf:
                    return rows[f], "family"
    return None, None


def table():
    rows = {}
    for src, prov, lst, status in (("OA", "OpenAI", _OA, "shutdown"), ("AN", "Anthropic", _AN, "shutdown"),
                                   ("GO", "Google", _GO_SHUT, "shutdown"), ("GO", "Google", _GO_REDIR, "redirected")):
        for d, ids in lst:
            for m in ids.split():
                rows[m] = {"model": m, "provider": prov, "date": d, "status": status, "source": src}
    return rows


# API / interface retirements (server side) and client-library breaking changes
API_EVENTS = {
    "assistants_api": {"date": "2026-08-26", "status": "shutdown", "source": "OA (2025-08-20 announcement: Assistants API removed 2026-08-26)"},
    "openai_v0_interface": {"date": "2023-11-06", "status": "client_break", "source": "PyPI openai 1.0.0 upload 2023-11-06T16:20Z; openai-python v1 migration guide (module-level openai.ChatCompletion etc. removed)"},
    "langchain_v1_imports": {"date": "2025-10-17", "status": "client_break", "source": "PyPI langchain 1.0.0 upload 2025-10-17T20:53Z; LangChain v1 release notes / migration guide (legacy chains, prompts, memory, llms, vectorstores moved to langchain-classic / community packages)"},
}

