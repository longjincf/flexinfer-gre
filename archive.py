"""Create a private checksum manifest once, then verify it without changing raw data."""
import hashlib,sys
from pathlib import Path as P
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=P('SHA256SUMS')
if sys.argv[1]=='seal':
 with manifest.open('x') as f:
  for p in sorted([p for p in P('.').iterdir() if p.is_file() and p!=manifest and p.suffix not in ['.gguf','.bundle']]+[p for p in P('raw').rglob('*') if p.is_file()]):
   f.write(h(p)+'  '+str(p)+'\n')
elif sys.argv[1]=='check':
 lines=manifest.read_text().splitlines()
 for line in lines:
  expected,path=line.split('  ',1)
  if h(P(path))!=expected:raise ValueError(path)
 print('PASS',len(lines),'files')
else:raise ValueError('use seal or check')
