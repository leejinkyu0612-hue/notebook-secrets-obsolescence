import json
seen=set(); out=open('main/lc_imports.jsonl','w',encoding='utf-8')
for l in open('main/notebooks.jsonl',encoding='utf-8'):
    r=json.loads(l)
    for i in r.get('langchain_imports',[]) or []:
        k=(i['module'],tuple(i['names']))
        if k in seen: continue
        seen.add(k); out.write(json.dumps({'module':i['module'],'names':i['names']})+'\n')
print('distinct lc imports',len(seen))
