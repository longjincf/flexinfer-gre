from pathlib import Path
from collections import Counter,defaultdict
import re,json
offsets={int(v[4]):(v[0],(int(v[2])+4095)//4096*4096) for s in Path('offsets.txt').read_text().splitlines()[2:] if (v:=s.split())}
def parse(d):
 lines=(d/'trace').read_text().splitlines()
 pending={};per_thread=Counter();byoff=Counter();mis=[];opens=0;bylayer=Counter()
 for line in lines:
  tid,s=line.split(maxsplit=1)
  if 'O_DIRECT' in s and re.search(r'= \d+$',s):opens+=1
  if s.startswith('pread64(') and '<unfinished' in s:
   pending[tid]=s.split('<unfinished')[0];continue
  if s.startswith('<... pread64 resumed>'):s=pending.pop(tid)+s.split('resumed>')[1]
  if not s.startswith('pread64('):continue
  m=re.match(r'pread64\((\d+), .*, (\d+), (\d+)\)\s+= (-?\d+)',s)
  if not m:mis.append('unparsed');continue
  fd,n,off,ret=map(int,m.groups())
  if n==784 and off==64:continue
  if off not in offsets or n!=offsets[off][1] or ret!=n or off%4096:mis.append([n,off,ret]);continue
  per_thread[tid]+=n;byoff[off]+=1
  name=offsets[off][0]
  if name.startswith('blk.'):bylayer[name.split('.')[1]]+=n
 assert opens and not pending and not mis
 return dict(direct_opens=opens,records=sum(byoff.values()),unique_offsets=len(byoff),read_bytes=sum(per_thread.values()),main_B=per_thread[lines[0].split()[0]],other_B=sorted([v for k,v in per_thread.items() if k!=lines[0].split()[0]],reverse=True),offset_multiplicity=dict(Counter(byoff.values())),invalid=len(mis))
print(json.dumps({d.name:parse(d) for d in sorted(Path('raw').glob('trace?'))},indent=2))
