import sys; sys.path.insert(0,'/home/claude/v33')
from world import *
import numpy as np, pickle
def f24(w): return struct.unpack('<f',struct.pack('<I',(w<<8)&0xffffffff))[0]
def sectors(W):
    u=lambda a,k=1:struct.unpack_from('<%dI'%k,W.d,a); a=0x24; R=[]
    while u(a)[0]>0x50000: R.append(u(a,2)+(a,)); a+=8
    o=[]; 
    for r,(p,k,_) in enumerate(R):
        nx=R[r+1][0] if r+1<len(R) else None; j=0
        while u(p+32*j)[0]==0x57524c44 and (nx is None or p+32*j<nx): o.append((r,j,p+32*j,u(p+32*j,8))); j+=1
    return R,o
def insts(W,b):
    """instances of a sector: (pass, id, res, sphere bytes, matrix 12 floats)"""
    v=struct.unpack_from('<11I',b,0); o=[]
    if len(b)<0x40: return o
    for ps in range(2,10):
        a,e=v[ps],v[ps+1]
        if not(0x20<=a<=e<=len(b)): continue
        st=0x44 if W.pl=='psp' else 0x50
        n=(e-a)//st
        for i in range(n):
            q=a+i*st
            if W.pl=='psp':
                w=struct.unpack_from('<17I',b,q); m=[x for x in w if x>>24==0x3b]
                o.append((ps-2,w,q))
            else:
                w=struct.unpack_from('<20I',b,q); o.append((ps-2,w,q))
    return o
if __name__=='__main__':
    for pl in('psp','ps2'):
        W=World('MAINLA',pl); R,S=sectors(W); print(pl,len(R),len(S)); t=[s for s in S if s[3][6]==(0x6843800 if pl=='psp' else 0x7c68800)][0][3]; b=W.img[t[6]:t[6]+t[2]]
        v=struct.unpack_from('<11I',b,0); print([hex(x) for x in v]); print([(v[i+1]-v[i]) for i in range(2,10)], [(v[i+1]-v[i])%0x44 for i in range(2,10)],[(v[i+1]-v[i])%0x50 for i in range(2,10)])
        q=v[2]; 
        for k in range(3): print([hex(x) for x in struct.unpack_from('<20I',b,q+k*(0x44 if pl=='psp' else 0x50))])
