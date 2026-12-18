"""Generate compact, path-free derived measurements for public replay."""
from pathlib import Path as P
import csv,json,hashlib
def load(p):return json.loads(p.read_bytes())
plan=load(P('plan.json'))
rows=[]
for run,*_ in plan['order']:
 d=P('raw')/run
 a=load(d/'actual.json');q=load(d/'request.json')
 pp,tg=load(d/'result.json')
 rows.append(dict(id=run,model_sha256=q['sha'],binary_sha256=a['loaded'][a['cmd'][0]],pp_ns=pp['samples_ns'][0],tg_ns=tg['samples_ns'][0],blocks_512=a['inblock'],n_ctx=32,n_batch_actual=32,n_ubatch_actual=32,request_sha256=a['hashes']['request.json'],stdout_sha256=a['hashes']['stdout'],stderr_sha256=a['hashes']['stderr']))
with open('measurements.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
