# -*- coding: utf-8 -*-
"""Chapter-by-chapter style pass helpers (stages 12, 16, 17-2).
prompts: python stylepass.py prompts <stage_dir> <fewshot.txt> <mode: 12|16|17-2>
check:   python stylepass.py check <stage_dir>
Uses <stage_dir>/split (from ver5_tools/chapters.py split) and <stage_dir>/edit/<name>.md (ChatGPT outputs)."""
import json, os, re, sys

HEAD_STYLE = """아래 [Fewshot]은 Empirical Software Engineering(Springer)에 실제로 실린 논문들의 서술 방식이야. 이 fewshot 문체로 아래 [다듬을 챕터]의 서술 문체를 다시 써줘! 단어 하나하나 차근차근 꼼꼼히 검토해서 정교하게 수정해줘.
- 내용, 주장 수준, 수치, 통계값, 인용(저자·연도), 표·그림 번호, RQ·H 번호는 절대 바꾸지 마! 새로운 주장·수치·인용을 추가하지 마!
- 분량은 원문 이하로(문장을 늘리지 말 것), 논문 전체 20쪽 이내를 유지해줘!
- 미국식 철자(analyze, modeling, normalized)를 유지해줘.
- [[KEEP_숫자]] 표시는 표·그림 자리야. 글자 하나 바꾸지 말고 원래 위치에 그대로 둬!
- 마크다운 제목(#, ##, ###)과 **굵게** 표기, 문단 나눔(빈 줄)은 원문과 같은 개수·같은 순서로 유지해줘!

출력 형식(꼭 지켜줘):
1) 다시 쓴 챕터 전체를 ```markdown 코드블록 하나에 넣어줘.
2) 그 아래에 바꾼 문장만 표로 정리해줘(원문 / 수정문 / 이유).

[Fewshot]
"""
HEAD_172 = """아래 fewshot은 Empirical Software Engineering에 실제로 실린 논문들의 서술 방식이야. 이 문체를 그대로 따라서 아래 챕터를 Empirical Software Engineering 투고용으로 깔끔하게 다듬어줘!
- 내용, 주장 수준, 수치, 통계값, 인용 번호, 표·그림 번호는 절대 바꾸지 마!
- 새로운 주장이나 수치를 추가하지 마!
- 분량은 원문보다 늘리지 말고, 논문 전체 20쪽 이내를 유지해줘!
- 해당 저널에서 일반적으로 쓰는 용어와 시제, 문장 길이, 문단 구성을 따라줘!
- 단어 하나하나 꼼꼼하게 검토해서 정교하게 다듬어줘!
- 바꾼 문장만 따로 표로 정리해줘(원문 / 수정문 / 이유)!
(추가 형식 조건: 미국식 철자 유지. [[KEEP_숫자]] 표시는 표·그림 자리이니 그대로 둘 것. 제목·**굵게**·문단 나눔은 원문과 같은 개수·순서. 다듬은 챕터 전체를 ```markdown 코드블록 하나에 넣고, 그 아래에 표.)

[Fewshot]
"""
NUM = re.compile(r"(?<![A-Za-z])\d+(?:[.,]\d+)*")
BRIT = re.compile(r"\b(modell\w*|analys(e|ed|ing)\b|normalis\w*|organis\w*|characteris\w*|colour\w*|behaviour\w*|favour\w*|summaris\w*|optimis\w*|minimis\w*|recognis\w*|emphasis(e|ed|es|ing)\b)", re.I)


def words(t): return len(re.findall(r"[A-Za-z0-9]+", t))


def sig(p):
    return (sorted(NUM.findall(p)), sorted(re.findall(r"\b(?:19|20)\d{2}[a-z]?\b", p)), re.findall(r"\[\[KEEP_\d+\]\]", p),
            re.findall(r"(?m)^#{1,4} .*$", p), p.count("**"), sorted(re.findall(r"\b(?:RQ|H)\d\b", p)))


def prompts(S, few, mode):
    meta = json.load(open(os.path.join(S, "split", "_meta.json"), encoding="utf-8"))
    os.makedirs(os.path.join(S, "prompts"), exist_ok=True)
    head = HEAD_172 if mode == "17-2" else HEAD_STYLE
    fw = open(few, encoding="utf-8").read().strip()
    for m in meta:
        if not m["edit"]:
            continue
        ch = open(os.path.join(S, "split", m["name"] + ".md"), encoding="utf-8").read().strip()
        open(os.path.join(S, "prompts", m["name"] + ".txt"), "w", encoding="utf-8").write(head + fw + "\n\n[다듬을 챕터]\n" + ch + "\n")
        print(m["name"])


def check(S):
    meta = json.load(open(os.path.join(S, "split", "_meta.json"), encoding="utf-8"))
    os.makedirs(os.path.join(S, "edit_checked"), exist_ok=True)
    rep = ["| 챕터 | 원문 단어 | 결과 단어 | 문단 수(원문/ChatGPT) | 채택 | 되돌림 | 이유 |", "|-|-|-|-|-|-|-|"]
    ta = tb = 0
    for m in meta:
        if not m["edit"]:
            continue
        a = open(os.path.join(S, "split", m["name"] + ".md"), encoding="utf-8").read().strip()
        ep = os.path.join(S, "edit", m["name"] + ".md")
        if not os.path.exists(ep):
            open(os.path.join(S, "edit_checked", m["name"] + ".md"), "w", encoding="utf-8").write(a + "\n")
            rep.append(f"| {m['name']} | {words(a)} | {words(a)} | - | 0 | 전체 | 결과 없음 |"); ta += words(a); tb += words(a); continue
        b = open(ep, encoding="utf-8").read().strip()
        pa = [x for x in re.split(r"\n\s*\n", a) if x.strip()]
        pb = [x for x in re.split(r"\n\s*\n", b) if x.strip()]
        out, kept, rev, why = [], 0, 0, []
        if len(pa) != len(pb):
            out = pa; rev = len(pa); why.append(f"문단 수 불일치 {len(pa)}≠{len(pb)}")
        else:
            for i, (x, y) in enumerate(zip(pa, pb)):
                r = [n for n, k in zip(("숫자", "인용연도", "KEEP", "제목", "굵게", "RQ/H"), range(6)) if sig(x)[k] != sig(y)[k]]
                if len(BRIT.findall(y)) > len(BRIT.findall(x)): r.append("영국식")
                if r:
                    out.append(x); rev += 1; why.append(f"문단{i+1}: " + ",".join(r))
                else:
                    out.append(y); kept += 1
            while words("\n\n".join(out)) > words(a):
                inc = [(words(out[i]) - words(pa[i]), i) for i in range(len(pa)) if out[i] != pa[i] and words(out[i]) > words(pa[i])]
                if not inc: break
                d, i = max(inc); out[i] = pa[i]; kept -= 1; rev += 1; why.append(f"문단{i+1}: 분량(+{d})")
        res = "\n\n".join(out) + "\n"
        open(os.path.join(S, "edit_checked", m["name"] + ".md"), "w", encoding="utf-8").write(res)
        ta += words(a); tb += words(res)
        rep.append(f"| {m['name']} | {words(a)} | {words(res)} | {len(pa)}/{len(pb)} | {kept} | {rev} | {'; '.join(why) or '-'} |")
    rep.append(f"\n대상 단어 수 합계: {ta} → {tb}")
    open(os.path.join(S, "챕터별_검증.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print("\n".join(rep))


if __name__ == "__main__":
    if sys.argv[1] == "prompts":
        prompts(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        check(sys.argv[2])
