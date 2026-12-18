"""Replay public aggregate tables with Python 3. No raw logs needed."""
import csv,statistics as st,json,hashlib
from pathlib import Path as P
def table(p):
 with open(p,newline='') as f:return list(csv.DictReader(f))
def save(p,rows):
 with open(p,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
def med(g,k):return st.median(float(x[k]) for x in g)
plan=json.loads(P('plan.json').read_text())
raw=table('runs.csv')
v={x['id']:x for x in table('verdicts.csv')}
formal=[x for x in raw if x['phase']=='formal']
assert [x['id'] for x in formal]==[x[0] for x in plan['order']]
assert all(x['model']==plan['model'][:12] and int(x['n'])==plan['context'] and x['reps']=='1' for x in formal)
assert len({x['id'] for x in raw})==len(raw)==len(v)
def accepted(x):
 a=v[x['id']]
 return a['identity']==a['execution']=='PASS' and (x['am']=='ref' or a['performance']=='PASS') and x['rc']=='0'
pairs=[];summary=[]
for am in ['0.5','1.5','ref']:
 rows=[x for x in formal if x['am']==am and accepted(x)]
 if am=='ref':
  summary.append(dict(am=am,effective_GiB='',n_pairs='',n_process=len(rows),median_sync='',median_thread='',median_mmap=med(rows,'tg_tok_s') if rows else '',ratio_median='',q1='',q3='',IQR='',wins=''))
  continue
 ratios=[];both=[]
 for i in range(1,6):
  g=sorted([x for x in rows if x['id'].startswith('b0%d_'%i)],key=lambda x:x['tp'])
  if len(g)!=2:continue
  a,b=g
  assert a['tp']=='0' and b['tp']=='1'
  assert all(a[k]==b[k] for k in ['effective_GiB','VmLck_KiB','locked_plan_GiB','model','n','reps'])
  assert float(a['effective_GiB'])==plan['expected_GiB'][am]
  ratio=float(b['tg_tok_s'])/float(a['tg_tok_s']);ratios.append(ratio);both+=g
  pairs.append(dict(block=i,am=am,effective_GiB=a['effective_GiB'],sync_tok_s=a['tg_tok_s'],thread_tok_s=b['tg_tok_s'],ratio=ratio,sync_B=a['read_B'],thread_B=b['read_B'],sync_KiB=a['rss_KiB'],thread_KiB=b['rss_KiB']))
 assert len(ratios)==5,'incomplete, no confirmatory summary'
 q1,m,q3=st.quantiles(ratios,n=4,method='inclusive')
 summary.append(dict(am=am,effective_GiB=both[0]['effective_GiB'],n_pairs=5,n_process=10,median_sync=med(both[::2],'tg_tok_s'),median_thread=med(both[1::2],'tg_tok_s'),median_mmap='',ratio_median=m,q1=q1,q3=q3,IQR=q3-q1,wins=sum(r>1 for r in ratios)))
save('pairs.csv',pairs);save('summary.csv',summary)
for row in summary:print(row)
