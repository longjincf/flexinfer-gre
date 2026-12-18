"""Supplementary archive and cross-process checks, independent of the runner."""
from pathlib import Path as P
import json,hashlib,datetime,random,csv
def sha(f):return hashlib.sha256(P(f).read_bytes()).hexdigest()
def obj(p):return json.loads(P(p).read_bytes())
def date(s):return datetime.datetime.fromisoformat(s)
p=obj('plan.json')
for f,h in {**p['artifacts'],'formal.py':p['script'],'run.py':p['runner'],'env.txt':p['device'],'flags.txt':p['flags']}.items():
 assert sha(f)==h,f
end=date(p['frozen'])
rand=random.Random(p['seed']);expected=[];results=[]
for block in range(1,6):
 b=['0.5','1.5'];rand.shuffle(b)
 g=[[(a,'0'),(a,'1')] for a in b]
 for v in g:rand.shuffle(v)
 g.insert(rand.randrange(3),[('ref','-')])
 expected+=['b0%d_%s_%s'%(block,a,t) for a,t in sum(g,[])]
assert expected==[o[0] for o in p['order']]
assert set(expected)=={d.name for d in P('raw').glob('b0*')}
for id,am,tp,n,r,kind,build,model in p['order']:
 d=P('raw')/id;q=obj(d/'request.json');a=obj(d/'actual.json')
 assert end<date(q['requested'])<=date(a['start'])<date(a['end'])
 gap=(date(a['start'])-end).total_seconds();assert gap>=p['cooldown_s']
 end=date(a['end'])
 assert q['sha']==p['model'] and q['plan']==sha('plan.json') and q['commit']==p['commit']
 assert a['hashes']['request.json']==sha(d/'request.json')
 assert a['cmd']==q['cmd'] and q['affinity']==a['affinity']==p['affinity']
 assert a['seen'] and q['stat']==a['stat']
 assert all(a['loaded'][k]==v for k,v in q['libs'].items())
 assert not a['rc'] and not a['timeout']
 err=(d/'stderr').read_text()
 data=obj(d/'stdout');assert data==obj(d/'result.json')
 assert all(x['build_commit']==q['commit'][:8] and not x['gpu_info'] and x['n_threads']==4 and x['n_gpu_layers']==0 for x in data)
 assert err.count('graph has 902 nodes')==7 and 'add_bos_token bool             = true' in err
 assert all(err.count(s)==2 for s in ('n_ctx      = 32','n_batch    = 32','n_ubatch   = 32'))
 assert [(x['n_prompt'],x['n_gen']) for x in data]==[(4,0),(0,4)]
 for x in data:
  assert len(x['samples_ns'])==1 and abs(4e9/x['samples_ns'][0]-x['avg_ts'])<0.00001
 io=int(dict(x.split(': ') for x in a['io'].splitlines())['read_bytes'])
 assert io==512*a['inblock']
 readers=[size for k,size in a['threads_io'].items() if int(k)!=a['pid'] and size]
 if am!='ref':
  assert ('effective weight budget=%.3f GB'%p['expected_GiB'][am]) in err
  assert any(int(flag,8)&0o40000 for flag in a['flags'])
  assert not a['mapped'] and a['direct']
 else:assert a['mapped'] and not a['direct']
 results.append(dict(id=id,gap_s=round(gap,3),read_bytes=io,main_sample_B=a['threads_io'][str(a['pid'])],nonmain_readers=len(readers),max_nonmain_sample_B=max(readers,default=0),actual_sha256=sha(d/'actual.json')))
with open('execution.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=results[0]);w.writeheader();w.writerows(results)
print('Frozen inputs, order, context, rows, counters and mappings checked',len(results))
