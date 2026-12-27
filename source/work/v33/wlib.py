"""wlib.py : world of one area with everything linked: global resources (also those that live in sectors), real instances, building index"""
import sys,struct,collections,bisect; sys.path.insert(0,'/home/claude/v33')
import numpy as np
from world import *
from inst import sectors
from bld import ents,minfo,z,q
def sph(a,b): return tuple(float(x) for x in np.frombuffer(struct.pack('<2I',a,b),'<f2'))
class Area(World):
    def __init__(o,n,pl):
        super().__init__(n,pl); o.st=0x44 if pl=='psp' else 0x50; o.iw=0; o.bad=[]
        o.R,o.S=sectors(o); o.where={i:('L',p) for i,p in o.res.items()}; o.sec={}; seen={}
        for r,j,p,t in o.S:                                   # pointers count from 0x20 before the data (the header)
            if t[2]<0x20 or t[6]+t[3]-0x20>len(o.img): continue
            b=bytes(0x20)+o.img[t[6]:t[6]+t[3]-0x20]; v=struct.unpack_from('<11I',b.ljust(0x60,b'\0'),0x20); n=v[1]&0xffff
            if (v[0] or n) and (not 0x20<=v[0]<=len(b) or v[0]+8*n>len(b)): o.bad.append((r,j)); continue
            e=[struct.unpack_from('<2I',b,v[0]+8*k) for k in range(n)]
            if not all(0x20<=x[1]<len(b) and x[0]<0x8000 for x in e): o.bad.append((r,j)); continue
            for a,c in e: o.where.setdefault(a,('S',t[6],c,t[3]))
            L=[]; big=(v[0]>=0x4c or v[0]==0) and not v[2]&3 and all(0x4c<=v[2+i]<=v[3+i]<=len(b) and (v[3+i]-v[2+i])%o.st==0 for i in range(8))
            if big:
                for ps in range(8):
                    for q_ in range(v[2+ps],v[3+ps],o.st): L.append((ps,struct.unpack_from('<%dI'%(o.st//4),b,q_),q_))
            o.sec[r,j]=dict(p=p,t=t,v=v,res=e,L=L,big=big)
        o.areas={}; cn,cp=struct.unpack_from('<2I',o.d,0x2f0)              # resources loaded per zone (table key,offset,size,count): same layout, header in the file
        for i in range(cn):
            ky,x,sz,nn=struct.unpack_from('<4I',o.d,cp+16*i)
            if not nn: continue
            h=struct.unpack_from('<6I',o.img,x); assert h[0]==0x41524541 and h[2]==sz,(o.n,pl,i,hex(x)); n,p=struct.unpack_from('<2I',o.img,x+0x20); e=[struct.unpack_from('<2I',o.img,x+p+8*k) for k in range(n)]; o.areas[x]=(h,e)
            for a,c in e: o.where.setdefault(a&0xffff,('S',x+0x20,c,h[3]))
    def key(o,w): return w[o.iw]&0xffff,w[o.iw+1],w[o.iw+2]
