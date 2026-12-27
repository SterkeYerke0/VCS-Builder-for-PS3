"""wmesh.py : decode meshes of both platforms to parts [(tex, xyz n3 int, uv n2 float, col n u16, strip starts)]"""
import sys; sys.path.insert(0,'/home/claude/v33')
from wlib import *
import rec
def psp(b,p):
    n,_=struct.unpack_from('<2I',b,p); 
    if not 1<=n<=400: return None
    H=[struct.unpack_from('<2H2e6h',b,p+8+24*k) if False else (struct.unpack_from('<2H',b,p+8+24*k)+struct.unpack_from('<2e',b,p+12+24*k)+(b[p+16+24*k:p+32+24*k],)) for k in range(n)]; q=p+8+24*n; o=[]
    for t,c,us,vs,_ in H:
        m=c&0x7fff
        if q+10*m>len(b): return None
        a=np.frombuffer(b,np.dtype([('uv','u1',2),('c','<u2'),('p','<i2',3)]),m,q); o.append((t,a['p'].astype(int),a['uv']/128.*[us,vs],a['c'].copy(),[0,m],c>>15)); q+=10*m
    return o
def ps2(b,p):
    n,h=struct.unpack_from('<2H',b,p)
    if not 1<=n<=400 or (h+4)%4: return None
    H=[struct.unpack_from('<IH2eH',b,p+4+24*k) for k in range(n)]; q=p+h+4; o=[]
    for sz,t,us,vs,x in H:
        # size in the low bits counts the VIF data of this part
        e=min(q+(sz>>1&~3),len(b)); e0=e; P=[];U=[];C=[];st=[0]; pp=uu=cc=None
        while q<e:
            w=struct.unpack_from('<I',b,q)[0]; c=w>>24&0x7f; num=w>>16&0xff; q+=4
            if c&0x60==0x60:
                vl,vn=c&3,c>>2&3; z_=num*2 if vl==3 else num*(vn+1)*[4,2,1][vl]
                if vn==2 and vl==1: P.append(np.frombuffer(b,'<i2',num*3,q).reshape(-1,3).astype(int)); st.append(st[-1]+num)
                elif vn==1 and vl==2: ur=b[q:q+2*num]; U.append(np.frombuffer(b,'u1',num*2,q).reshape(-1,2)/128.*[us,vs])
                elif vl==3:
                    C.append(np.frombuffer(b,'<u2',num,q))
                    if len(P)==len(U)==len(C): rec.verts('w',P[-1].astype('<i2').tobytes(),ur,C[-1].tobytes())
                q+=(z_+3)&~3
            elif c==0x20: q+=4
            elif c in(0x30,0x31): q+=16
            elif c in(0x50,0x51): q+=(w&0xffff)*16
            elif c<0x18: pass
            else: return None
        q=e0
        if not P: return None
        o.append((t,np.concatenate(P),np.concatenate(U) if U else None,np.concatenate(C) if C else None,st,x))
    return o
def tris(part):
    P=part[1]; o=[]
    for a,b in zip(part[4],part[4][1:]):
        for i in range(a,b-2):
            t=[tuple(P[i+k]) for k in range(3)]
            if len(set(t))==3: o.append((i,i+1,i+2) if (i-a)%2==0 else (i+1,i,i+2))
    return o
