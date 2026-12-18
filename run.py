import os,sys,time,signal,hashlib,subprocess as sp,json,re,resource,datetime
from pathlib import Path as P
root=P.cwd()
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def now():return datetime.datetime.now().astimezone().isoformat()
def read(p):
 try:return P(p).read_text()
 except OSError:return ''
def run(id,am,tp,n=4,r=1,kind='bench',build='src',model='model.gguf'):
 d=P('raw')/id;d.mkdir(parents=True)
 h=root/build/'host';exe=h/'bin'/(('llama-' if am=='ref' else 'flexinfer-')+('cli' if kind=='cli' else 'bench'))
 env=dict(os.environ,LD_LIBRARY_PATH=str(h/'lib'),LC_ALL='C')
 model=(root/model).resolve()
 cmd=[str(exe),'-m',str(model),'-ngl','0','-t','4','-b','64','-ub','64','-n',str(n)]
 if am!='ref':cmd+=['-am',am,'-tp',tp]
 if kind=='cli':cmd+=['-p','The capital of France is','-c','128','--seed','42','--temp','0','--no-display-prompt']
 else:cmd+=['-p',str(n),'-r',str(r),'-o','json','-v']
 if kind=='trace':cmd=['strace','-f','-s','2','-e','trace=openat,pread64,clone,clone3','-o',str(d/'trace')]+cmd
 libs=re.findall(r'=> (/\S+)',sp.check_output(['ldd',exe],env=env,text=True))
 files={str(P(p).resolve()):sha(p) for p in [exe,*libs]}
 st=model.stat();meta=[st.st_ino,st.st_size,st.st_mtime_ns]
 req=dict(id=id,am=am,tp=tp,n=n,r=r,kind=kind,build=build,cmd=cmd,affinity=list(range(6)),libs=files,model=str(model),stat=meta,sha=sha(model),commit=read('commit.txt').strip(),env=sha('env.txt'),flags=sha('flags.txt'),patch=sha(build+'.diff') if P(build+'.diff').exists() else None,plan=sha('plan.json') if id.startswith('b0') else None,requested=now())
 save(d/'request.json',req)
 def setup():
  os.sched_setaffinity(0,range(6));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 start=now();t=time.monotonic()
 with open(d/'stdout','wb') as out,open(d/'stderr','wb') as err:
  p=sp.Popen(cmd,env=env,stdout=out,stderr=err,preexec_fn=setup,start_new_session=True)
  proc=P('/proc')/str(p.pid);iofd=open(proc/'io');samples=[];paths=set();direct=set();actual=[];aff=[];timed=False;seen=False;perthread={};mapped=False
  while not os.waitid(os.P_PID,p.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT):
   dt=time.monotonic()-t
   if dt>150 and not timed:os.killpg(p.pid,signal.SIGKILL);timed=True
   try:
    maps=read(proc/'maps')
    if str(exe) in maps:
     actual=read(proc/'cmdline').rstrip('\0').split('\0');aff=sorted(os.sched_getaffinity(p.pid))
     paths.update(x.split()[-1] for x in maps.splitlines() if '/' in x and ('.so' in x or str(exe) in x))
     for f in (proc/'fd').iterdir():
      if os.readlink(f)==str(model):
       seen=True;direct.add(re.search(r'flags:\s+(\d+)',read(proc/'fdinfo'/f.name))[1])
     mapped|=str(model) in maps
     seen|=mapped
     for task in (proc/'task').iterdir():
      v=re.search(r'read_bytes: (\d+)',read(task/'io'))
      if v:perthread[task.name]=int(v[1])
    status=read(proc/'status')
    samples.append([round(dt,3),read('/sys/class/hwmon/hwmon1/temp1_input').strip(),[read('/sys/devices/system/cpu/cpu%d/cpufreq/scaling_cur_freq'%i).strip() for i in range(6)],re.findall(r'(?:VmLck|Threads):\s+(\d+)',status),re.findall(r'read_bytes: (\d+)',read(proc/'io'))])
   except (OSError,TypeError):pass
   time.sleep(.15)
  io=iofd.read();iofd.close();_,status,u=os.wait4(p.pid,0);p.returncode=os.waitstatus_to_exitcode(status)
 elapsed=time.monotonic()-t
 save(d/'samples.json',samples)
 err=read(d/'stderr')
 try:rows=json.loads(read(d/'stdout'))
 except ValueError:rows=[]
 save(d/'result.json',rows)
 data=dict(pid=p.pid,threads_io=perthread,mapped=mapped,id=id,start=start,end=now(),seconds=elapsed,rc=p.returncode,timeout=timed,inblock=u.ru_inblock,rss_kib=u.ru_maxrss,major=u.ru_majflt,minor=u.ru_minflt,io=io,cmd=actual,affinity=aff,loaded={k:sha(k) for k in paths if P(k).is_file()},seen=seen,flags=list(direct),direct=any(int(k,8)&os.O_DIRECT for k in direct),stat=[model.stat().st_ino,model.stat().st_size,model.stat().st_mtime_ns],planning=[s for s in err.splitlines() if '[FlexInfer]' in s or 'layers will' in s or 'Using O_DIRECT' in s],hashes={f.name:sha(f) for f in d.iterdir()})
 save(d/'actual.json',data);print(id,p.returncode,round(elapsed,2),io.splitlines()[4:5],flush=True)
 return p.returncode
if __name__=='__main__':sys.exit(run(*sys.argv[1:]))
