"""clump.py : objects inside a vehicle file, for both versions: frames, atomics, geometries, materials"""
from surf import *
class Clump:
    def __init__(o,b,plat):
        o.b=b; o.h=struct.unpack_from('<8I',b,0); o.rel=set(struct.unpack_from('<%dI'%o.h[5],b,o.h[4])); w=lambda x:struct.unpack_from('<I',b,x)[0]; o.w=w
        o.geo={k-0x20:(k,g) for k,g in (geoms_psp(b) if plat=='psp' else geoms_ps2(b))}; o.fr={}; o.at=[]
        for r in sorted(o.rel):                                  # pointer to a geometry inside an atomic
            v=w(r)
            if v in o.geo: 
                a=r-0x14
                if w(a)&0xff==1: o.at.append(a)
        for a in o.at:
            f=w(a+4)
            while f and f not in o.fr and w(f)&0xff==0: o.fr[f]=o.name(f); f=w(f+4)
        # all frames by the tree
        root=[f for f in o.fr if not w(f+4)] ; st=root[:]
        while st:
            f=st.pop(); o.fr[f]=o.name(f)
            for p in(w(f+0x90),w(f+0x94)):
                if p and p not in o.fr or p and p in o.fr and p not in o.seen(f): st.append(p)
    _s=None
    def seen(o,f):
        if o._s is None: o._s=set()
        if f in o._s: return set(o.fr)
        o._s.add(f); return set()
    def name(o,f):
        p=o.w(f+0xa8); 
        if f+0xa8 not in o.rel: return ''
        return o.b[p:o.b.index(0,p)].decode('latin1')
    def mats(o,g):
        n=o.w(g+0x10); L=o.w(g+0xc); return [o.w(L+4*i) for i in range(n)]
    def mat(o,m):
        p=o.w(m); nm=o.b[p:o.b.index(0,p)].decode('latin1') if m in o.rel else ''; return (nm,'%08x'%o.w(m+4),[('>' if m+x in o.rel else '')+'%x'%o.w(m+x) for x in(8,12,16,20)])
    def pos(o,f):
        m=np.eye(4)
        while f: t=np.frombuffer(o.b[f+0x10:f+0x50],'<f4').reshape(4,4).copy(); t[:,3]=[0,0,0,1]; m=m@t; f=o.w(f+4)
        return m
    def show(o):
        for a in o.at:
            g=o.w(a+0x14); k,q_=o.geo[g]; print('  atoom',hex(a),'knoop',o.fr.get(o.w(a+4)),'vis %08x'%o.w(a+0x28),'n',o.w(a+0x24),'delen',[(m['mt'],m['nt']) if isinstance(m,dict) else (m[2],m[1]) for m in q_['M']],[o.mat(m)[0]+'/'+o.mat(m)[1] for m in o.mats(g)])
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        for I,e,n in((P,e1,'psp'),(S,e2,'ps2')): x=Clump(ch(I,e(i)),n); print(i,VN[i-1],n,sorted(x.fr.values())); x.show()
