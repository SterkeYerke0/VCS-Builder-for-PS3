"""wdiff.py AREA : visible objects of both platforms, matched by place; pickles {'pair':[(a,b)],'ps2':[..],'psp':[..]}"""
import sys,pickle; sys.path.insert(0,'/home/claude/v33')
from wmesh import *
f24=lambda w:struct.unpack('<f',struct.pack('<I',(w<<8)&0xffffffff))[0]
def blob(A,i):
    w=A.where[i]; return (A.d,w[1]) if w[0]=='L' else (bytes(0x20)+A.img[w[1]:w[1]+w[3]-0x20],w[2])
def istex(A,i):
    b,p=blob(A,i); a=struct.unpack_from('<2I',b,p); return a[0]==0xcccccccc if A.pl=='ps2' else a[0]>>16==0x12
def mat(A,w):
    if A.pl=='ps2': m=np.array(struct.unpack('<16f',struct.pack('<16I',*w[4:20]))).reshape(4,4)[:,:3]
    else:
        v=[f24(x) for x in w[4:17]]; m=np.array(v[:12]).reshape(4,3)
    return m
class Obj: pass
def objects(A):
    O={}; mc={}
    dec=psp if A.pl=='psp' else ps2
    for k,s in A.sec.items():
        for ps,w,o in s['L']:
            r=w[0]>>16; i=w[0]&0xffff
            if r not in A.where or istex_c(A,r): continue
            e=O.setdefault((i,w[1],w[2],r),[w,set(),set()]); e[1].add(k); e[2].add(ps)
    return O
def istex_c(A,r):
    t=A.__dict__.setdefault('_tex',{})                # kept with the area: a table by id() mixed up areas when an address was used again
    if r not in t: t[r]=istex(A,r)
    return t[r]
def geo(A,r):
    """triangles xyz (n,3,3) int, tri->part, parts"""
    _g=A.__dict__.setdefault('_geo',{}); k=r
    if k not in _g:
        p=(psp if A.pl=='psp' else ps2)(*blob(A,r)); T=[];I=[]
        for j,x in enumerate(p):
            for t in tris(x): T.append(x[1][list(t)]); I.append(j)
        _g[k]=(np.array(T).reshape(-1,3,3),I,p)
    return _g[k]
def world(A,w):
    T,I,p=geo(A,w[0]>>16); m=mat(A,w); return (T/32768.)@m[:3]+m[3],I,p
def area(T): return 0.5*np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1).sum() if len(T) else 0
if __name__=='__main__':
    n=sys.argv[1]; R={}
    for pl in('psp','ps2'):
        A=Area(n,pl); O=objects(A); L=[]
        for (i,a,b,r),(w,ks,ps) in O.items():
            T,I,p=world(A,w); o=Obj(); s=sph(a,b); L.append(dict(id=i,r=r,s=s,w=w,sec=ks,ps=ps,nt=len(T),ar=area(T),lo=T.min((0,1)) if len(T) else np.zeros(3),hi=T.max((0,1)) if len(T) else np.zeros(3),tex=[x[0] for x in p]))
        R[pl]=L; print(n,pl,len(L),'driehoeken',sum(x['nt'] for x in L),flush=True)
    pickle.dump(R,open('/tmp/w_%s.pkl'%n,'wb'))
    print(L[0]['s'],L[0]['lo'],L[0]['hi'])
