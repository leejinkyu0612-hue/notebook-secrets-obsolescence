# -*- coding: utf-8 -*-
"""Stratified sampling of public instructional LLM notebooks on GitHub + in-memory scanning.

Usage: python collect.py <out_dir> [--per-quarter N] [--max-nb N] [--quarters 2023Q1,2023Q2] [--pilot]
Outputs (no secret values, repository names hashed in the shareable files):
  candidates.jsonl   search hits (full_name kept only in private file, see README)
  sample.jsonl       sampled repositories with metadata
  notebooks.jsonl    one row per scanned notebook (features from nbscan.scan_notebook)
  api_log.jsonl      every HTTP call (url without token, status, time)
"""
import os, sys, json, time, random, hashlib, urllib.request, urllib.parse, urllib.error, subprocess, argparse, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbscan

INST = ["tutorial", "course", "workshop", "lecture", "bootcamp"]
LLM = ["llm", "openai", "langchain", "gpt"]
SEED = 20261206


def token():
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()


TOK = token()
LOG = None


def http(url, accept="application/vnd.github+json", data=None, raw=False, tries=4):
    hdr = {"User-Agent": "nb-obsolescence-study", "Accept": accept}
    if "api.github.com" in url:
        hdr["Authorization"] = "Bearer " + TOK
    for k in range(tries):
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers=hdr, data=data)
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                LOG.write(json.dumps({"t": datetime.datetime.now().isoformat(timespec="seconds"), "url": url[:300], "status": r.status, "sec": round(time.time() - t0, 2), "bytes": len(body)}) + "\n")
                rem = r.headers.get("X-RateLimit-Remaining")
                if rem is not None and int(rem) < 3:
                    reset = int(r.headers.get("X-RateLimit-Reset", time.time() + 60))
                    time.sleep(max(1, reset - time.time() + 2))
                return body if raw else json.loads(body)
        except urllib.error.HTTPError as e:
            LOG.write(json.dumps({"t": datetime.datetime.now().isoformat(timespec="seconds"), "url": url[:300], "status": e.code, "sec": round(time.time() - t0, 2)}) + "\n")
            if e.code in (403, 429):
                reset = e.headers.get("X-RateLimit-Reset")
                wait = max(5, int(reset) - time.time() + 2) if reset else 30 * (k + 1)
                time.sleep(min(wait, 300))
                continue
            if e.code in (404, 409, 451):
                return None
            time.sleep(3 * (k + 1))
        except Exception as e:
            LOG.write(json.dumps({"t": datetime.datetime.now().isoformat(timespec="seconds"), "url": url[:300], "status": "ERR " + type(e).__name__}) + "\n")
            time.sleep(3 * (k + 1))
    return None


def quarters(spec):
    out = []
    for q in spec:
        y, n = int(q[:4]), int(q[-1])
        a = datetime.date(y, 3 * n - 2, 1)
        b = (datetime.date(y + (n == 4), (3 * n) % 12 + 1, 1) - datetime.timedelta(days=1))
        out.append((q, a.isoformat(), b.isoformat()))
    return out


def search_quarter(q, a, b):
    hits = {}
    for i in INST:
        for l in LLM:
            qq = f'{i} {l} in:name,description,topics language:"Jupyter Notebook" created:{a}..{b} fork:false'
            url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode({"q": qq, "per_page": 100})
            r = http(url)
            time.sleep(2.2)  # search API: 30 requests/min
            for it in (r or {}).get("items", []):
                hits.setdefault(it["full_name"], {"full_name": it["full_name"], "id": it["id"], "created_at": it["created_at"],
                                                  "pushed_at": it["pushed_at"], "stars": it["stargazers_count"], "forks": it["forks_count"],
                                                  "size_kb": it["size"], "default_branch": it["default_branch"], "archived": it["archived"],
                                                  "topics": it.get("topics", []), "quarter": q, "queries": []})["queries"].append(f"{i}+{l}")
    return list(hits.values())


GQL = """query($o:String!,$n:String!,$b:String!){%s}"""


def last_commit_dates(full, branch, paths):
    o, n = full.split("/", 1)
    parts = []
    for k, p in enumerate(paths):
        parts.append('p%d: repository(owner:$o,name:$n){ref(qualifiedName:$b){target{... on Commit{history(first:1,path:%s){totalCount nodes{committedDate}}}}}}' % (k, json.dumps(p)))
    q = GQL % " ".join(parts)
    body = json.dumps({"query": q, "variables": {"o": o, "n": n, "b": branch}}).encode()
    r = http("https://api.github.com/graphql", data=body)
    out = {}
    if not r or "data" not in r or r["data"] is None:
        return out
    for k, p in enumerate(paths):
        try:
            h = r["data"]["p%d" % k]["ref"]["target"]["history"]
            out[p] = {"last": h["nodes"][0]["committedDate"] if h["nodes"] else None, "n_commits": h["totalCount"]}
        except Exception:
            out[p] = {"last": None, "n_commits": None}
    return out


def main():
    global LOG
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--per-quarter", type=int, default=40)
    ap.add_argument("--max-nb", type=int, default=10)
    ap.add_argument("--quarters", default="")
    ap.add_argument("--nbdir", default="")  # temp dir for baseline tools; deleted after baseline run
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    LOG = open(os.path.join(a.out, "api_log.jsonl"), "a", encoding="utf-8")
    qs = a.quarters.split(",") if a.quarters else [f"{y}Q{n}" for y in range(2023, 2027) for n in range(1, 5)][:15]
    rng = random.Random(SEED)
    cand_f = open(os.path.join(a.out, "candidates.jsonl"), "a", encoding="utf-8")
    samp_f = open(os.path.join(a.out, "sample.jsonl"), "a", encoding="utf-8")
    nb_f = open(os.path.join(a.out, "notebooks.jsonl"), "a", encoding="utf-8")
    for q, d0, d1 in quarters(qs):
        hits = search_quarter(q, d0, d1)
        for h in hits:
            cand_f.write(json.dumps(h, ensure_ascii=False) + "\n")
        elig = [h for h in hits if not h["archived"] and 0 < h["size_kb"] <= 300000]
        elig.sort(key=lambda h: h["full_name"].lower())
        rng_q = random.Random(f"{SEED}-{q}")
        pick = rng_q.sample(elig, min(a.per_quarter, len(elig)))
        print(f"{q}: hits={len(hits)} eligible={len(elig)} sampled={len(pick)}", flush=True)
        import threading
        from concurrent.futures import ThreadPoolExecutor
        lock = threading.Lock()

        def work(h):
            full, br = h["full_name"], h["default_branch"]
            bi = http(f"https://api.github.com/repos/{full}/branches/{urllib.parse.quote(br)}")
            if not bi:
                h["status"] = "branch_unavailable"
                with lock:
                    samp_f.write(json.dumps(h, ensure_ascii=False) + "\n")
                return
            sha = bi["commit"]["sha"]
            h["head_sha"] = sha
            h["head_date"] = bi["commit"]["commit"]["committer"]["date"]
            tr = http(f"https://api.github.com/repos/{full}/git/trees/{sha}?recursive=1")
            nbs = [t for t in (tr or {}).get("tree", []) if t.get("type") == "blob" and t["path"].lower().endswith(".ipynb")
                   and ".ipynb_checkpoints" not in t["path"] and t.get("size", 0) <= 20_000_000]
            h["n_ipynb"] = len(nbs)
            h["tree_truncated"] = bool((tr or {}).get("truncated"))
            nbs.sort(key=lambda t: t["path"])
            chosen = random.Random(f"{SEED}-{full}").sample(nbs, min(a.max_nb, len(nbs)))
            dates = last_commit_dates(full, br, [t["path"] for t in chosen]) if chosen else {}
            h["status"] = "ok"
            rows = []
            for t in chosen:
                url = f"https://raw.githubusercontent.com/{full}/{sha}/" + urllib.parse.quote(t["path"])
                raw = http(url, accept="*/*", raw=True)
                row = {"repo": full, "repo_id": h["id"], "quarter": q, "path": t["path"], "blob_sha": t["sha"], "size": t.get("size"),
                       "last_commit": (dates.get(t["path"]) or {}).get("last"), "n_commits": (dates.get(t["path"]) or {}).get("n_commits")}
                if raw is None:
                    row["fetch"] = "fail"
                else:
                    row["fetch"] = "ok"
                    row.update(nbscan.scan_notebook(raw))
                    if a.nbdir:
                        pth = os.path.join(a.nbdir, hashlib.sha256((full + "/" + t["path"]).encode()).hexdigest()[:16] + ".ipynb")
                        open(pth, "wb").write(raw)
                        row["nbfile"] = os.path.basename(pth)
                rows.append(row)
            with lock:
                samp_f.write(json.dumps(h, ensure_ascii=False) + "\n")
                for row in rows:
                    nb_f.write(json.dumps(row, ensure_ascii=False) + "\n")
                nb_f.flush(); samp_f.flush(); LOG.flush()

        with ThreadPoolExecutor(max_workers=6) as ex:
            list(ex.map(work, pick))

    print("done", flush=True)


if __name__ == "__main__":
    main()
