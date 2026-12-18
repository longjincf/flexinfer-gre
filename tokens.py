# Reconstruct source-level calls on the same glibc. No inference hooks.
import ctypes,json
lib=ctypes.CDLL(None)
def seq():
 def draw():return lib.rand()%128256
 pp0=[128000]+[draw() for _ in range(3)]
 pp=[128000]+[draw() for _ in range(3)]
 warm_unused=draw()
 tg=[128000]+[draw() for _ in range(3)]
 return dict(pp_warm=pp0,pp=pp,tg_warm=[128000],tg=tg,unused=[warm_unused,draw()])
a=seq();lib.srand(1);assert seq()==a
print(json.dumps(a,indent=2))
