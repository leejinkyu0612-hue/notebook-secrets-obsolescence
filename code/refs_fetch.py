# -*- coding: utf-8 -*-
"""Fetch Crossref metadata for the DOIs used in the paper and format author-year references (Springer basic style).
Usage: python refs_fetch.py <out_md>"""
import json, sys, urllib.request, time
DOIS = {
 "Meli2019": "10.14722/ndss.2019.23418", "Basak2023b": "10.1109/MSR59073.2023.00053", "Basak2022": "10.1109/SecDev53368.2022.00026",
 "Basak2023a": "10.1109/ESEM56168.2023.10304853", "Basak2023c": "10.1109/ICSE48619.2023.00141", "Huang2024": "10.1145/3660818",
 "Yun2026": "10.1145/3744916.3773117", "Zhou2025": "10.1109/SP61157.2025.00122", "Pimentel2019": "10.1109/MSR.2019.00077",
 "Pimentel2021": "10.1007/s10664-021-09961-9", "Rule2018": "10.1145/3173574.3173606", "Wang2021": "10.1109/ICSE43902.2021.00144",
 "Grotov2022": "10.1145/3524842.3528447", "Samuel2024": "10.1093/gigascience/giad113", "DeSantana2024": "10.1145/3641539",
 "Wang2025b": "10.1109/TSE.2025.3574500", "Nguyen2025": "10.1109/MSR66628.2025.00070", "Quaranta2022": "10.1145/3522664.3528612",
 "Angermeir2026": "10.1145/3744916.3773207", "Sawant2018": "10.1007/s10664-017-9554-9", "Brito2018": "10.1109/SANER.2018.8330214",
 "Robbes2012": "10.1145/2393596.2393662", "Wang2025a": "10.1109/ICSE55347.2025.00245", "Maddula2026": "10.21203/rs.3.rs-11603167/v1",
 "Chen2025": "10.1145/3715007", "Ma2024": "10.1145/3644815.3644950", "Wang2025c": "10.1145/3708531", "Zhu2021": "10.1109/ASE51524.2021.9678889",
 "Zhang2021": "10.1109/TSE.2019.2906315", "Ragkhitwetsagul2021": "10.1109/TSE.2019.2900307", "Rule2019": "10.1371/journal.pcbi.1007007",
 "Johnson2020": "10.1145/3368308.3415397", "Subotic2022": "10.1109/ICSE-SEIP55303.2022.9794067", "Yang2022": "10.1145/3551349.3556918",
 "McHugh2012": "10.11613/BM.2012.031", "Robinson2022": "10.1145/3524610.3527871", "Soltaniani2026": "10.1007/s10664-026-10929-w",
 "Jayasuriya2024": "10.1007/s10664-024-10563-4", "Tan2023": "10.1007/s10664-023-10397-6", "Venkatesh2024": "10.1007/s10664-024-10525-w",
 "Mohayeji2025": "10.1007/s10664-025-10638-w", "Nocera2026": "10.1007/s10664-026-10890-8", "Wilson1927": "10.1080/01621459.1927.10502953",
 "Kaplan1958": "10.1080/01621459.1958.10501452",
}
out = {}
for k, doi in DOIS.items():
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request("https://api.crossref.org/works/" + doi, headers={"User-Agent": "refcheck (mailto:leejinkyu0612@naver.com)"}), timeout=40))["message"]
        au = r.get("author", [])
        names = [f"{a.get('family','')} {''.join(x[0] for x in a.get('given','').replace('-', ' ').split() if x)}".strip() for a in au]
        yr = (r.get("published-print") or r.get("published-online") or r.get("issued"))["date-parts"][0][0]
        venue = (r.get("container-title") or [""])[0] or (r.get("publisher") or "")
        vol = r.get("volume", ""); iss = r.get("issue", ""); pg = r.get("page", "") or r.get("article-number", "")
        out[k] = {"doi": doi, "authors": names, "year": yr, "title": r.get("title", [""])[0], "venue": venue, "volume": vol, "issue": iss, "pages": pg, "ok": True}
    except Exception as e:
        out[k] = {"doi": doi, "ok": False, "err": str(e)[:100]}
    time.sleep(0.3)
json.dump(out, open(sys.argv[1].replace(".md", ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
lines = []
for k, r in sorted(out.items(), key=lambda kv: (kv[1].get("authors", ["zzz"])[0] if kv[1].get("ok") and kv[1].get("authors") else "zzz", kv[1].get("year", 0))):
    if not r.get("ok"):
        lines.append(f"[FAILED {k} {r['doi']}]"); continue
    a = r["authors"]
    au = ", ".join(a[:6]) + (", et al." if len(a) > 6 else "")
    vi = f" {r['volume']}" if r["volume"] else ""
    vi += f"({r['issue']})" if r["issue"] else ""
    pg = f":{r['pages']}" if r["pages"] else ""
    lines.append(f"{au} ({r['year']}) {r['title']}. {r['venue']}{vi}{pg}. https://doi.org/{r['doi']}")
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(lines) + "\n")
print(sum(1 for r in out.values() if r.get("ok")), "of", len(out), "ok")
