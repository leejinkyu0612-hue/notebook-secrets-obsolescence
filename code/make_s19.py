# -*- coding: utf-8 -*-
"""Stage 19 (EMSE submission files): declarations from 00_투고정보_확정.md, figure paths to S19 figures,
LaTeX-style math converted to plain text, two AI-declaration variants (auto-submission / author-approved).
Usage: python make_s19.py <final_md> <out_dir> <variant: auto|approved>"""
import sys, re, os
src, out, variant = sys.argv[1:4]
m = open(src, encoding="utf-8").read()
URL = "https://github.com/leejinkyu0612-hue/notebook-secrets-obsolescence"
CI = ("The author is the founder and CEO of HappyAI (Seoul, Republic of Korea). No HappyAI product is promoted in this work. "
      "The author declares no other competing interests.")
FU = "This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors."
AI_HEAD = ("During the preparation of this work, the author used ChatGPT (OpenAI) and Claude (Anthropic) to assist with literature search and organization, "
           "drafting, language editing, code generation, AI-assisted labeling of masked excerpts (Section 3.7), and structured internal review of the manuscript. "
           "All experiments were executed with the released code, and all reported numbers are taken from logged outputs. "
           "All references were checked against their original sources (DOI or publisher page). ")
AI_APPROVED = "The author directed the study, reviewed the content, and takes full responsibility for the content of the publication. Generative AI tools are not listed as authors."
AI_AUTO = ("The author defined the research problem from the author's own professional practice, set the study design and the automated verification rules "
           "applied to every reported number and reference, and takes full responsibility for the content of the publication. Generative AI tools are not listed as authors.")
AI = AI_HEAD + (AI_APPROVED if variant == "approved" else AI_AUTO)
m = re.sub(r"\*\*Use of generative AI\*\*[^\n]*", "**Declaration of generative AI and AI-assisted technologies** " + AI, m)
# competing interests / funding verbatim from template
m = re.sub(r"\*\*Competing interests\*\*[^\n]*", "**Competing interests** " + CI, m)
m = re.sub(r"\*\*Funding\*\*[^\n]*", "**Funding** " + FU, m)
# figure paths
m = re.sub(r"\]\([^)]*?/figures/(Fig\d)_[^)]*?\.png\)", lambda mm: f"](figures/{mm.group(1)}.png)", m)
# simple LaTeX math to plain text
def plain(x):
    x = x.replace("\\times", "×").replace("\\sum", "Σ").replace("\\hat p_w", "p̂_w").replace("\\hat{p}_w", "p̂_w")
    x = re.sub(r"_\{([^}]*)\}", r"_\1", x); x = re.sub(r"\^\{([^}]*)\}", r"^\1", x)
    x = x.replace("\\", "").replace("{", "").replace("}", "")
    return x
m = re.sub(r"(?<!`)\$([^$\n`]+)\$(?!`)", lambda mm: plain(mm.group(1)), m)
# inline code -> plain text (Word manuscript)
m = re.sub(r"`([^`\n]+)`", r"\1", m)
assert URL in m, "repository URL missing"
os.makedirs(out, exist_ok=True)
name = "Lee_EMSE_manuscript" + ("" if variant == "auto" else "_approved")
open(os.path.join(out, name + ".md"), "w", encoding="utf-8").write(m)
print(name, "figs", len(re.findall(r"!\[", m)), "math left", len(re.findall(r"\$", m)), "AI", variant)

