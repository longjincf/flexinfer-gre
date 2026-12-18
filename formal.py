from run import *
import random
if sys.argv[1]=='freeze':
 assert not P('plan.json').exists()
 build,n,lo,hi,model=sys.argv[2:]
 rng=random.Random(9070)
 order=[]
 for block in range(1,6):
  budgets=[lo,hi];rng.shuffle(budgets)
  groups=[[(a,'0'),(a,'1')] for a in budgets]
  for group in groups:rng.shuffle(group)
  groups.insert(rng.randrange(3),[('ref','-')])
  for a,t in sum(groups,[]):order.append(['b0%d_%s_%s'%(block,a,t),a,t,int(n),1,'bench',build,model])
 save(P('plan.json'),dict(frozen=now(),seed=9070,order=order,model=sha(model),filename=model,commit=read('commit.txt').strip(),runner=sha('run.py'),script=sha('formal.py'),flags=sha('flags.txt'),device=sha('env.txt'),patch=sha(build+'.diff') if build!='src' else None,threads=4,affinity=list(range(6)),batch=64,ubatch=64,ngl=0,context=int(n),runtime_ctx_batch_ubatch=[32,32,32],expected_GiB={'0.5':0.772,'1.5':1.216},pilot_read_projection_GB=[9.4,12.5],approx_total_GB=220,approx_wall_min=12,alpha='descriptive only, direction by median vs 1 and report all pairs',artifacts={k:sha(k) for k in ['build.sh','align.py','input.txt','offsets.txt','tokens.json','verify.py']},binaries={str(k.name):sha(k) for k in (list(P(build+'/host/bin').glob('*-bench'))+list(P(build+'/host/lib').glob('*.so')))},clock='local ISO8601, elapsed monotonic',retry='no automatic retry, new id required',prompt='bench std::rand default, BOS if enabled',warmup='pp full, tg one',cooldown_s=3,timeout_s=150,stop='first nonzero, IO error, >85C before run or free disk <8 GiB',statistic='median and linear Q1/Q3 of within-block tg1/tg0, all five complete comparable blocks required',cache='no eviction; model SHA256 before each process',command_template='run.py run(*order[i]), LD_LIBRARY_PATH=<build>/host/lib'))
elif sys.argv[1]=='execute':
 import shutil
 plan=json.loads(read('plan.json'))
 assert plan['runner']==sha('run.py') and plan['script']==sha('formal.py') and plan['model']==sha(plan['filename'])
 for args in plan['order']:
  time.sleep(3)
  assert int(read('/sys/class/hwmon/hwmon1/temp1_input'))<=85000 and shutil.disk_usage('.').free>8*2**30
  if run(*args) or re.search('short read|failed to read',read(P('raw')/args[0]/'stderr')):break
