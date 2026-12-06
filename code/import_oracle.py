# -*- coding: utf-8 -*-
"""Import-resolution oracle.
For each distinct LangChain import statement observed in the corpus, check whether it resolves in a
clean environment that contains only what `pip install langchain openai` installs today
(langchain 1.5.2, langchain-core 1.9.1, openai 3.65.0 on Python 3.13; see oracle_install_report.json).
The check runs in a separate interpreter started with -S -I (no site-packages) so that nothing else leaks in.
Usage: python import_oracle.py <oracle_dir> <in_jsonl: {"module":..,"names":[..]}> <out_json>
"""
import sys, json, subprocess

CHILD = r'''
import sys, json, importlib
sys.path.insert(0, sys.argv[1])
items = json.loads(sys.stdin.read())
out = []
for it in items:
    mod, names = it["module"], it["names"]
    r = {"module": mod, "names": names}
    try:
        m = importlib.import_module(mod)
        r["module_ok"] = True
        miss = []
        for n in names:
            if n in ("*", ""):
                continue
            if not hasattr(m, n):
                try:
                    importlib.import_module(mod + "." + n)
                except Exception:
                    miss.append(n)
        r["missing"] = miss
        r["ok"] = not miss
    except Exception as e:
        r["module_ok"] = False
        r["ok"] = False
        r["error"] = type(e).__name__ + ": " + str(e)[:160]
    out.append(r)
print(json.dumps(out))
'''


def main():
    odir, inp, outp = sys.argv[1:4]
    items = [json.loads(l) for l in open(inp, encoding="utf-8") if l.strip()]
    res = []
    for k in range(0, len(items), 200):
        chunk = items[k:k + 200]
        p = subprocess.run([sys.executable, "-S", "-I", "-c", CHILD, odir], input=json.dumps(chunk), capture_output=True, text=True, timeout=900)
        if p.returncode != 0:
            raise SystemExit(p.stderr[-2000:])
        res.extend(json.loads(p.stdout.strip().splitlines()[-1]))
    json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(res), "checked;", sum(r["ok"] for r in res), "resolve")


if __name__ == "__main__":
    main()
