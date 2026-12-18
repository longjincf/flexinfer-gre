import sys,struct,hashlib,math,json
def parse(f):
 def num(t): return struct.unpack('<'+t,f.read(struct.calcsize('<'+t)))[0]
 def string():return f.read(num('Q'))
 def value(t):
  if t==8:return string()
  if t==9:
   k,n=num('I'),num('Q')
   for _ in range(n):value(k)
   return n
  return num('BbHhIif?xxQqd'[t])
 assert f.read(4)==b'GGUF' and num('I')==3
 nt,nk=num('Q'),num('Q')
 meta={}
 for i in range(nk):
  k=string().decode();v=value(num('I'))
  if k in ['general.alignment','general.architecture','general.file_type','tokenizer.ggml.model','tokenizer.ggml.pre','tokenizer.ggml.tokens','llama.block_count']:meta[k]=str(v)
 end=f.tell();a=int(meta.get('general.alignment',32)); rows=[]
 for i in range(nt):
  name=string().decode();n=math.prod(num('Q') for _ in range(num('I')));t=num('I');p=f.tell();off=num('Q')
  size=n*{0:1024,1:512,8:272,12:144,14:210}[t]//256
  rows.append([name,t,size,p,off])
 base=(f.tell()+a-1)//a*a
 print(meta,nt,base,rows[:3],sum((base+x[4])%4096!=0 for x in rows),sum(x[2]%4096!=0 for x in rows),flush=True)
 return nk,end,rows,base
with open(sys.argv[1],'rb') as f:
 nk,end,rows,base=parse(f)
 if len(sys.argv)==2:quit()
 f.seek(0);header=bytearray(f.read(rows[-1][3]+8)); assert b'general.alignment' not in header
 struct.pack_into('<Q',header,16,nk+1);off=0
 for name,t,size,pos,_ in rows:
  struct.pack_into('<Q',header,pos,off);off+=(size+4095)//4096*4096
 header[end:end]=struct.pack('<Q17sII',17,b'general.alignment',4,4096)
 with open(sys.argv[2],'xb') as g:
  g.write(header);g.write(bytes(-g.tell()%4096))
  for name,t,size,pos,old in rows:
   f.seek(base+old);data=f.read(size);assert len(data)==size
   g.write(data);g.write(bytes(-size%4096))
 with open(sys.argv[2],'rb') as g:
  _,_,rr,b=parse(g)
  for x,y in zip(rows,rr,strict=True):
   f.seek(base+x[4]);g.seek(b+y[4]);assert x[:3]==y[:3] and g.tell()%4096==0 and f.read(x[2])==g.read(x[2])
   print(x[0],x[1],x[2],base+x[4],b+y[4])
