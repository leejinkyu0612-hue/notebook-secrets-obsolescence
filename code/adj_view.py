import json, sys
d = json.load(open(sys.argv[1] + '/results/adjudication_contexts.json', encoding='utf-8'))
with open(sys.argv[1] + '/results/_adj_view.txt', 'w', encoding='utf-8') as f:
    for i, x in enumerate(d):
        it = x['items'][0] if x['items'] else {'rule': '-', 'ctx': '(no ctx)'}
        f.write(f"{i} {x['tool'][:3]} {it['rule'][:24]} | {it['ctx'][:210]}\n")
print(len(d))
