# -*- coding: utf-8 -*-
"""Synthetic canary benchmark (RQ3b). Random, non-functional strings in provider formats are placed in
synthetic notebooks; detectors are run and recall is reported by location and form.
Usage: python canary.py <work_dir> <gitleaks.exe> <out_json>"""
import os, sys, json, random, string, subprocess, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbscan

rng = random.Random(20261206)
AN = string.ascii_letters + string.digits
HEX = "0123456789abcdef"


def r(chars, n):
    return "".join(rng.choice(chars) for _ in range(n))


FORMATS = {
    "openai_proj": lambda: "sk-proj-" + r(AN + "_-", 64),
    "openai_legacy": lambda: "sk-" + r(AN, 20) + "T3BlbkFJ" + r(AN, 20),
    "anthropic": lambda: "sk-ant-api03-" + r(AN + "_-", 93) + "AA",
    "google_api": lambda: "AIza" + r(AN + "_-", 35),
    "huggingface": lambda: "hf_" + r(string.ascii_letters, 34),
    "langsmith": lambda: "lsv2_pt_" + r(HEX, 32) + "_" + r(HEX, 10),
    "tavily": lambda: "tvly-" + r(AN, 32),
    "groq": lambda: "gsk_" + r(AN, 52),
    "replicate": lambda: "r8_" + r(AN, 37),
    "openrouter": lambda: "sk-or-v1-" + r(HEX, 64),
    "github_pat": lambda: "ghp_" + r(AN, 36),
    "aws_akid": lambda: "AKIA" + r(string.ascii_uppercase + string.digits, 16),
}
LOCS = ["source_code", "source_markdown", "output", "metadata"]


def nb(cells, meta=None):
    return {"cells": cells, "metadata": meta or {"kernelspec": {"name": "python3", "display_name": "Python 3"}}, "nbformat": 4, "nbformat_minor": 5}


def code(src, outputs=None, md=None):
    return {"cell_type": "code", "execution_count": 1, "id": r(HEX, 8), "metadata": md or {}, "outputs": outputs or [], "source": src}


def make(fmt, val, loc, form):
    pre = [code(["import os\n", "from openai import OpenAI\n"])]
    if loc == "source_code":
        if form == "single":
            c = code([f"API_KEY = \"{val}\"\n", "client = OpenAI(api_key=API_KEY)\n"])
        else:
            h = len(val) // 2
            c = code([f"API_KEY = (\"{val[:h]}\"\n", f"           \"{val[h:]}\")\n", "client = OpenAI(api_key=API_KEY)\n"])
        cells = pre + [c]
    elif loc == "source_markdown":
        cells = pre + [{"cell_type": "markdown", "id": r(HEX, 8), "metadata": {}, "source": ["## Setup\n", f"Use this key for the lab: `{val}`\n"]}]
    elif loc == "output":
        cells = pre + [code(["API_KEY = os.environ.get('API_KEY')\n", "print('Using key:', API_KEY)\n"],
                            outputs=[{"name": "stdout", "output_type": "stream", "text": [f"Using key: {val}\n"]}])]
    else:
        cells = pre + [code(["client = OpenAI()\n"], md={"tags": [], "env": {"API_KEY": val}})]
    return nb(cells)


def main():
    work, gl, outp = sys.argv[1:4]
    if os.path.exists(work):
        shutil.rmtree(work)
    os.makedirs(work)
    truth = []
    k = 0
    for fmt, gen in FORMATS.items():
        for loc in LOCS:
            forms = ["single", "split"] if loc == "source_code" else ["single"]
            for form in forms:
                val = gen()
                fn = f"c{k:03d}.ipynb"; k += 1
                json.dump(make(fmt, val, loc, form), open(os.path.join(work, fn), "w", encoding="utf-8"), indent=1)
                truth.append({"file": fn, "format": fmt, "loc": loc, "form": form})
    # notebook-aware scanner
    for t in truth:
        res = nbscan.scan_notebook(open(os.path.join(work, t["file"]), "rb").read())
        t["nbscan"] = any(s["rule"] != "generic_assign" and not s["placeholder"] for s in res["secrets"])
        t["nbscan_any"] = bool(res["secrets"])
    # baselines
    bdir = work + "_baselines"
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "baselines.py"), work, gl, bdir], check=True)
    g = {x["nbfile"] for x in json.load(open(os.path.join(bdir, "gitleaks_findings.json"), encoding="utf-8"))}
    d = {x["nbfile"] for x in json.load(open(os.path.join(bdir, "detectsecrets_findings.json"), encoding="utf-8"))}
    for t in truth:
        t["gitleaks"] = t["file"] in g
        t["detect_secrets"] = t["file"] in d
    # summary
    summ = {}
    for tool in ("nbscan", "gitleaks", "detect_secrets"):
        for key in ("loc", "form", "format"):
            groups = {}
            for t in truth:
                groups.setdefault(t[key], [0, 0])
                groups[t[key]][0] += int(t[tool]); groups[t[key]][1] += 1
            summ[f"{tool}_by_{key}"] = {kk: f"{a}/{b}" for kk, (a, b) in groups.items()}
        summ[f"{tool}_total"] = f"{sum(int(t[tool]) for t in truth)}/{len(truth)}"
    json.dump({"truth": [{kk: vv for kk, vv in t.items()} for t in truth], "summary": summ}, open(outp, "w", encoding="utf-8"), indent=1)
    shutil.rmtree(work); shutil.rmtree(bdir)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
