import re,sys,glob,os
P=sys.argv[1]
items=[l.strip() for l in open(P+r"\S00_업무기록근거\민감정보_제거목록.md",encoding="utf-8") if l.strip() and not l.startswith("#")]
targets=glob.glob(P+r"\S19_투고용\*.md")+[f for f in glob.glob(P+r"\S21_GitHub\notebook-secrets-obsolescence\**\*",recursive=True) if os.path.isfile(f) and ".git" not in f]
hits=[]
for f in targets:
    try: t=open(f,encoding="utf-8",errors="ignore").read()
    except: continue
    for it in items:
        if it.startswith("re:"):
            if re.search(it[3:],t): hits.append((os.path.basename(f),it))
        elif it.lower() in t.lower(): hits.append((os.path.basename(f),it))
print(len(targets),"files;",len(hits),"hits"); [print(h) for h in hits[:30]]
