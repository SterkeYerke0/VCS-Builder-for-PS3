"""vehicle meshes of both versions"""
import sys; sys.path[:0]=['/home/claude/v36','/home/claude/v33']
import numpy as np
from mvgl import *
def geoms_psp(b):
    """[(offset, dict)] : geometry blocks found by their own consistency"""
    o=[];n=len(b)
    for k in range(0x20,n-0x60,4):
        sz,vt,ns=struct.unpack_from('<3I',b,k)
        if not(0x40<sz<n-k and vt in(0x121,0x120,0x1a1,0x122) and 0<ns<40): continue
        f=struct.unpack_from('<4f',b,k+0x10); s=struct.unpack_from('<3f',b,k+0x20); nv=struct.unpack_from('<I',b,k+0x2c)[0]; p=struct.unpack_from('<3f',b,k+0x30); of=struct.unpack_from('<I',b,k+0x40)[0]
        if not(0<nv<5000 and 0<of<sz and all(0<x<100 for x in s)): continue
        M=[struct.unpack_from('<IHH',b,k+0x48+0x30*i) for i in range(ns)] ; o.append((k,dict(sz=sz,vt=vt,ns=ns,sph=f,sc=s,nv=nv,po=p,of=of,M=M)))
    return o
def verts_psp(b,k,g):
    st=12; a=b[k+g['of']:k+g['of']+st*g['nv']]; r=np.frombuffer(a,np.uint8).reshape(-1,st); uv=r[:,:2]; no=r[:,2:5].astype('i1'); po=np.frombuffer(r[:,6:12].tobytes(),'<i2').reshape(-1,3)
    return uv,no,po/32768.*np.array(g['sc'])+np.array(g['po'])
def vif(b,s=0x20,e=None):
    e=e or len(b); k=s;o=[]
    while k<e-4:
        w=struct.unpack_from('<I',b,k)[0]; c=w>>24&0x7f; num=w>>16&255
        if c&0x60==0x60 and num and w&0x3ff<0x100:
            vn=(c>>2&3)+1; vl=c&3; by={0:4,1:2,2:1}.get(vl,0)*vn*num
            if by and vn>=2 and k+4+by<=len(b): o.append((k,c,w&0xffff,num,k+4)); k+=4+(by+3&~3); continue
        k+=4
    return o
if __name__=='__main__':
    b=ch(P,e1(192))
    for k,g in geoms_psp(b): print(hex(k),g['sz'],hex(g['vt']),g['ns'],g['nv'],[round(x,3) for x in g['sph']],[round(x,3) for x in g['sc']],[round(x,3) for x in g['po']],g['M'])
    c=ch(S,e2(192)); V=vif(c); print(len(V),[(hex(a),hex(x),hex(y),n) for a,x,y,n,_ in V[:14]]); print(collections.Counter((hex(x),hex(y>>8)) for a,x,y,n,_ in V).most_common(8))
