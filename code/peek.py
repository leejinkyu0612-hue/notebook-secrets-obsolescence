import pandas as pd, collections, sys
df = pd.read_pickle(sys.argv[1] + '/results/frame.pkl'); l = df[df.llm == 1]
print('llm', len(l), 'sec_prov', l.sec_provider.sum(), 'all sec_prov', df.sec_provider.sum(),
      'outside_code_only', df[df.sec_provider == 1].sec_outside_code_only.sum(), 'in_output', df[df.sec_provider == 1].sec_in_output.sum())
print('broken', l.broken.sum(), round(l.broken.mean(), 4))
print(collections.Counter(e for x in l.event_types for e in x))
print(l.groupby('year').broken.agg(['sum', 'count', 'mean']))
print(collections.Counter(p for x in df[df.sec_provider == 1].sec_providers for p in x))
print('safe', l.safe_any.mean(), 'sec by safe', l.groupby('safe_any').sec_provider.agg(['sum', 'count']))
