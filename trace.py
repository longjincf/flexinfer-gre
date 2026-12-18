from pathlib import Path
from collections import Counter
import re,sys
for d in map(Path,sys.argv[1:]):
 lines=(d/'trace').read_text().splitlines()
 main=lines[0].split()[0]
 reads=Counter();volume=Counter();offsets=Counter();invalid=[]
 for line in lines:
  if 'O_DIRECT' in line:print(d,line)
  m=re.match(r'(\d+)\s+pread64\((\d+), .*, (\d+), (\d+)\)\s+= (-?\d+)',line)
  if m:
   pid,fd,n,off,ret=map(int,m.groups())
   if n<4096:continue
   if n%4096 or off%4096 or n!=ret:invalid.append(line)
   reads[pid]+=1;volume[pid]+=n;offsets[off]+=1
 print(d,'main',main,'completed single-line reads',reads,volume,'unique offsets',len(offsets),'multiplicity',Counter(offsets.values()),'bad',invalid[:3])
