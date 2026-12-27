"""lijst38.py : every model in GTA3 other than vehicles: what both files hold"""
from car3 import *
import collections
def vt_scan(b):
    """geometry headers with any vertex format"""
    o=[];n=len(b)
    for k in range(0x20,n-0x60,4):
        sz,vt,ns=struct.unpack_from('<3I',b,k)
        if not(0x40<sz<=n-k and 0x100<=vt<0x20000 and 0<ns<60): continue
        s=struct.unpack_from('<3f',b,k+0x20); nv=struct.unpack_from('<I',b,k+0x2c)[0]; of=struct.unpack_from('<I',b,k+0x40)[0]
        if 0<nv<20000 and 0x48<=of<sz and all(1e-4<x<300 for x in s): o.append((k,vt,ns,nv))
    return o
if __name__=='__main__':
    C=collections.Counter(); F=collections.Counter(); ex={}
    for i in range(1,7400):
        try: a,b=ch(P,e1(i)),ch(S,e2(i))
        except Exception: continue
        if not a and not b: continue
        ta=a[:4] if a else None; tb=b[:4] if b else None; C[ta,tb]+=1; ex.setdefault((ta,tb),[]).append(i)
        if a and a[:4]==b'ldm\0':
            v=vt_scan(a); f=tuple(sorted({hex(x[1]) for x in v})); F[f]+=1; ex.setdefault(f,[]).append(i)
    for k,n in C.items(): print(k,n,ex[k][:4],ex[k][-3:])
    for k,n in F.most_common(20): print(k,n,ex[k][:12],ex[k][-4:])
