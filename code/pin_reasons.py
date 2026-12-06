import json, re, sys, collections
d = json.load(open(sys.argv[1] + '/pin_check.json'))
c = collections.Counter()
rows = []
for k, v in sorted(d.items()):
    if k.startswith('langchain') and not v['installable']:
        m = re.search(r'No matching distribution found for ([^\s]+)', v['err'])
        dep = m.group(1) if m else 'other'
        pkg = re.split(r'[<>=!~\[]', dep)[0]
        c[pkg] += 1
        rows.append((k, dep))
for r in rows:
    print(r)
print(c)
json.dump({"rows": rows, "by_package": c}, open(sys.argv[1] + '/results/pin_reasons.json', 'w'), indent=1)
