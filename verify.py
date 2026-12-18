import json,hashlib,csv,sys,re,shutil,tempfile
from pathlib import Path as P
def load(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def identity(d):
 try:
  q=load(d/'request.json');a=load(d/'actual.json')
  if q['id']!=a['id'] or d.name!=q['id']:return 'REJECT: id'
  for name,h in a['hashes'].items():
   if digest(d/name)!=h:return 'REJECT: '+name
  if not {'request.json','stdout','stderr','samples.json','result.json'}<=set(a['hashes']):return 'INDETERMINATE: inventory'
  if q['commit']!='20084147b094aaf4f948303162934c862fcfc605' or q['env']!=digest(P('env.txt')) or q['flags']!=digest(P('flags.txt')):return 'REJECT: source/environment'
  if q['patch'] and q['patch']!=digest(P(q['build']+'.diff')):return 'REJECT: diff'
  if q['plan'] and q['plan']!=digest(P('plan.json')):return 'REJECT: plan'
  if q['kind']=='trace':return 'INDETERMINATE: tracer parent'
  if q['stat']!=a['stat']:return 'REJECT: model changed'
  if a['cmd'] and a['cmd']!=q['cmd']:return 'REJECT: argv'
  for f,h in q['libs'].items():
   if f in a['loaded'] and h!=a['loaded'][f]:return 'REJECT: binary '+P(f).name
  if q['plan']:
   plan=load(P('plan.json'))
   for f,h in q['libs'].items():
    if P(f).name in plan['binaries'] and h!=plan['binaries'][P(f).name]:return 'REJECT: frozen build'
   if q['sha']!=plan['model'] or q['commit']!=plan['commit']:return 'REJECT: frozen identity'
  if not a['cmd'] or not a['seen'] or set(q['libs'])-set(a['loaded']):return 'INDETERMINATE: process mapping'
  if q['sha'] not in P('input.txt').read_text():return 'INDETERMINATE: input'
  return 'PASS'
 except (OSError,ValueError,KeyError):return 'INDETERMINATE: missing or unreadable'
def tests(d):
 with tempfile.TemporaryDirectory() as t:
  c=shutil.copytree(d,P(t)/d.name)
  assert identity(c)=='PASS'
  (c/'stdout').unlink();x=identity(c);assert x.startswith('INDETERMINATE')
  shutil.copyfile(d/'stdout',c/'stdout')
  a=load(c/'actual.json');a['loaded'][a['cmd'][0]]='0'*64;(c/'actual.json').write_text(json.dumps(a))
  y=identity(c);assert y.startswith('REJECT')
  print('missing stdout',x,'wrong executable',y)
def coverage(d,q,a):
 if a['timeout']:return 'INDETERMINATE: deadline'
 if a['rc']:return 'REJECT: process failed'
 if q['kind']=='trace':return 'UNSUPPORTED: separate syscall audit'
 err=(d/'stderr').read_text(errors='replace')
 if re.search('short read|failed to read|failed to decode|decode returned',err):return 'REJECT: runtime error'
 if not a['affinity'] or not a['cmd']:return 'INDETERMINATE: process observation'
 if a['affinity']!=q['affinity'] or a['cmd'][a['cmd'].index('-ngl')+1]!='0':return 'REJECT: CPU settings'
 if '0 layers will be loaded on gpus, 28 layers will be loaded on cpu' not in err:return 'INDETERMINATE: layer log'
 if q['kind']=='cli' and ('-> greedy' not in err or '--seed' not in a['cmd'] or a['cmd'][a['cmd'].index('--seed')+1]!='42'):return 'INDETERMINATE: sampler'
 if q['kind']=='bench':
  r=load(d/'result.json');n=int(q['n'])
  if q['plan']:
   if re.findall(r'n_ctx + = (\d+)',err)!=['32','32'] or err.count('layers will be loaded on gpus')!=1:return 'INDETERMINATE: model/context'
   if q['am']!='ref':
    if not re.search(r'requested_memory=%.3f GB'%float(q['am']),err):return 'INDETERMINATE: planning input'
    if any(x['n_threads_prefetch']!=int(q['tp']) or x['available_mem']!=float(q['am']) for x in r):return 'REJECT: requested parameters'
  if not r:return 'INDETERMINATE: rows'
  if [(x['n_prompt'],x['n_gen']) for x in r]!=[(n,0),(0,n)]:return 'REJECT: tests'
  if any(x['cuda'] or x['vulkan'] or x['gpu_blas'] or x['n_gpu_layers'] or x['n_threads']!=4 or x['n_batch']!=64 or x['n_ubatch']!=64 or x['use_mmap']!=(q['am']=='ref') or x['model_filename']!=q['model'] or len(x['samples_ns'])!=int(q['r']) or min(x['samples_ns'])<=0 for x in r):return 'REJECT: benchmark settings'
 if q['am']=='ref':return 'PASS' if a['mapped'] else 'INDETERMINATE: mmap unobserved'
 if 'release_after_use=false' in err:return 'UNSUPPORTED: resident'
 mode='threaded read' if q['tp']=='1' else 'synchronous read'
 if 'weight loading mode='+mode not in err or '] prefetch threads='+q['tp']+',' not in err or 'release_after_use=true' not in err:return 'INDETERMINATE: mode evidence'
 if not a['direct'] or 'Using O_DIRECT' not in err:return 'INDETERMINATE: direct fd'
 if not a['io'] or int(re.search('read_bytes: (\\d+)',a['io'])[1])<=q['stat'][1]:return 'INDETERMINATE: repeated reads'
 readers=[v for k,v in a['threads_io'].items() if int(k)!=a['pid'] and v>0]
 if q['tp']=='1' and (len(readers)!=1 or max(readers)<q['stat'][1]):return 'INDETERMINATE: single reader'
 if q['tp']=='0' and len(readers)<2:return 'INDETERMINATE: compute readers'
 return 'PASS'
def correct(d,q):
 if q['kind']!='cli':return 'UNSUPPORTED: benchmark emits no predictions'
 ref=P('raw/textref/stdout')
 if not ref.exists() or not ref.read_bytes().strip():return 'INDETERMINATE: no reference'
 if d.name=='textref':return 'UNSUPPORTED: reference'
 x,y=(d/'stdout').read_bytes(),ref.read_bytes()
 if x==y:return 'PASS'
 return 'REJECT: first differing byte '+str(next((i for i,(a,b) in enumerate(zip(x,y)) if a!=b),min(len(x),len(y))))
def audit(d):
 i=identity(d)
 try:
  q=load(d/'request.json');a=load(d/'actual.json')
  c=coverage(d,q,a);o=correct(d,q)
  perf='UNSUPPORTED: outside plan'
  if q['plan']:
   plan=load(P('plan.json'))
   spec=[q[k] for k in ('id','am','tp','n','r','kind','build')]+[P(q['model']).name]
   if spec not in plan['order'] or q['sha']!=plan['model'] or q['patch']!=plan['patch']:perf='REJECT: plan conflict'
   elif i!='PASS' or c!='PASS':perf='INDETERMINATE: prerequisite'
   elif q['am']=='ref':perf='UNSUPPORTED: unconstrained mmap'
   else:
    peer=P('raw')/(d.name[:-1]+str(1-int(q['tp'])))
    b=load(peer/'actual.json');z=load(peer/'request.json')
    def state(folder):
     s=(folder/'stderr').read_text()
     lock=max(int(x[3][0]) for x in load(folder/'samples.json') if len(x[3])==2)
     return [lock]+[re.findall(k,s) for k in (r'effective weight budget=([\d.]+)',r'retained per layer: (.+)',r'n_ctx + = (\d+)',r'n_batch + = (\d+)',r'n_ubatch + = (\d+)')]
    if identity(peer)!='PASS' or coverage(peer,z,b)!='PASS':perf='INDETERMINATE: peer'
    elif state(d)!=state(peer) or any(z[k]!=q[k] for k in ('sha','libs','plan','n','r','am','affinity')):perf='REJECT: paired configuration'
    elif not all(state(d)):perf='INDETERMINATE: residency/context'
    else:perf='PASS'
  return [d.name,i,c,o,perf]
 except (OSError,ValueError,KeyError,IndexError,TypeError,AttributeError):
  return [d.name,i,'INDETERMINATE: incomplete','INDETERMINATE: incomplete','INDETERMINATE: incomplete']
if __name__=='__main__':
 from collections import Counter
 ds=sorted(P('raw').iterdir())
 rows=[audit(d) for d in ds]
 with open('verdicts.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow(['id','identity','execution','output','performance']);w.writerows(rows)
 for col in zip(*rows): 
  if col[0]!=rows[0][0]:print(Counter(col))
 tests(next(d for d in ds if identity(d)=='PASS'))
