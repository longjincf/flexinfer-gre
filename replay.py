from pathlib import Path as P
import csv,hashlib,json,sys,subprocess,math
def read(name):return list(csv.DictReader(open(name,newline='')))
def h(name):return hashlib.sha256(P(name).read_bytes()).hexdigest()
p=json.loads(P('plan.json').read_bytes())
for f,k in [('formal.py','script'),('run.py','runner'),('flags.txt','flags')]:assert h(f)==p[k]
for f,v in p['artifacts'].items():
 if P(f).exists():assert h(f)==v
measure=read('measurements.csv');execution=read('execution.csv')
runs=[r for r in read('runs.csv') if r['phase']=='formal']
assert len(measure)==len(execution)==len(runs)==len(p['order'])==25
for m,e,r,s in zip(measure,execution,runs,p['order']):
 assert m['id']==e['id']==r['id']==s[0] and [r['am'],r['tp']]==s[1:3]
 assert m['model_sha256']==p['model']
 assert m['binary_sha256']==p['binaries']['llama-bench' if r['am']=='ref' else 'flexinfer-bench']
 for k in ['pp','tg']:assert math.isclose(float(r[k+'_tok_s']),s[3]*1e9/int(m[k+'_ns']),rel_tol=1e-10)
 assert int(r['read_B'])==int(e['read_bytes'])==int(m['blocks_512'])*512
 assert float(e['gap_s'])>=p['cooldown_s']
 if r['am']!='ref':
  assert r['release']=='true' and r['direct']=='True' and r['workers']==r['tp']
  assert int(e['nonmain_readers'])==1 if r['tp']=='1' else int(e['nonmain_readers'])>1
 else:assert r['mapped']=='True'
for f in ['summarize.py','plots.py']:subprocess.run([sys.executable,f],check=True)
print('PASS: 25 derived records checked. Original process files require the local archive.')
