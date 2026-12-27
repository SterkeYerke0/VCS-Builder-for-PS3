"""trans.py : PS2 parts, materials, extra parts and textures into the PSP vehicle files"""
from clump import *
from wpack import splice
from texport import *
from ps2tex import *
import car3
T1=0x4e29bc
class Out:
    """a relocatable file taken apart: data D, class table G, names T behind the pointer list, new data N. Pointers are (region, offset)."""
    def __init__(o,b):
        h=struct.unpack_from('<8I',b,0); o.h=h; o.b=b; n=(h[7]&0xffff)+(h[7]>>16); o.gin=h[6] and h[6]<h[4]; de=h[3]; o.G0=h[6]; o.G1=h[6]+4*n if h[6] else 0; o.T0=h[4]+4*h[5]
        rel=struct.unpack_from('<%dI'%h[5],b,h[4]); o.D=bytearray(b[:de]); o.G=bytearray(b[o.G0:o.G1]); t0=max(o.T0,o.G1) if not o.gin else o.T0; o.T=bytes(b[t0:h[2]]); o.t0=t0; o.N=bytearray(); o.cut=[]; o.P={}; o.gr=False
        assert o.gin or not o.G1 or o.G0==o.T0,(h,hex(o.G1),hex(o.T0)); assert not o.gin or (o.G0>=de and h[4]>=o.G1),h
        for r in rel:
            v=struct.unpack_from('<I',b,r)[0]; o.P[o.reg(r)]=o.reg(v)
        o.gr=any(k[0]=='G' for k in o.P)
        for k in range(0,len(o.G),4): o.P.setdefault(('G',k),o.reg(struct.unpack_from('<I',o.G,k)[0]))
    def reg(o,v):
        if v<o.h[3]: return ('D',v)
        if o.G0<=v<o.G1: return ('G',v-o.G0)
        if v>=o.t0: return ('T',v-o.t0)
        return ('D',v) if v==o.h[3] else 1/0
    def new(o,x,ptr={},al=16):
        """ptr {offset in x: (region,offset)}"""
        o.N+=bytes(-len(o.N)%al); p=len(o.N); o.N+=x
        for k,v in ptr.items(): o.P['N',p+k]=v
        return ('N',p)
    def done(o):
        C=sorted(o.cut); 
        for (a,b_),(c,d) in zip(C,C[1:]): assert b_<=c
        inside=lambda x:any(a<=x<e for a,e in C); f=lambda x:x-sum(e-a for a,e in C if e<=x)
        D=bytearray(); q=0
        for a,e in C: D+=o.D[q:a]; q=e
        D+=o.D[q:]; assert all((e-a)%16==0 for a,e in C); D+=bytes(-len(D)%16) if o.N else b''; n0=len(D); D+=o.N; D+=bytes(-len(D)%16) if o.N else b''; de=len(D)
        P={k:v for k,v in o.P.items() if not(k[0]=='D' and inside(k[1]))}; nr=sum(k[0]!='G' or o.gr for k in P)
        if o.gin: g0=de; rt=de+len(o.G); t0=rt+4*nr
        else: rt=de; g0=rt+4*nr; t0=g0+len(o.G)
        def ad(k):
            r,x=k
            if r=='D':
                if inside(x): raise ValueError('pointer to removed data %x'%x)
                return f(x)
            return x+{'N':n0,'G':g0,'T':t0}[r]
        F=D+bytes(t0-de)+o.T
        if o.G: F[g0:g0+len(o.G)]=o.G
        L=[]
        for k,v in P.items():
            a=ad(k); struct.pack_into('<I',F,a,ad(v))
            if k[0]!='G' or o.gr: L.append(a)
        L.sort(); struct.pack_into('<%dI'%len(L),F,rt,*L); struct.pack_into('<5I',F,8,len(F),de,rt,len(L),g0 if o.G0 else 0); return bytes(F)
class Car:
    def __init__(o,i,b): o.i=i; o.b=b; o.A=Clump(b,'psp'); o.c=ch(S,e2(i)); o.B=Clump(o.c,'ps2'); o.o=Out(b); o.nm={}; o.mt=None; o.log=[]; o.new=0
    def keyed(o,C):
        k={}
        for a in C.at: k.setdefault((C.fr.get(C.w(a+4)),C.w(a+0x28)),[]).append(a)
        return k
    def string(o,s):
        if s not in o.nm:
            p=o.b.find(b'\0'+s.encode()+b'\0'); o.nm[s]=o.o.reg(p+1) if p>=0 else o.o.new(s.encode()+b'\0',al=4)
        return o.nm[s]
    loc={}; need=set()
    def material(o,m2):
        """PS2 material -> an equal one here, or a new one"""
        n,c,x=o.B.mat(m2)
        if o.mt is None:
            o.mt={}
            for a in o.A.at:
                for m in o.A.mats(o.A.w(a+0x14)): o.mt.setdefault(o.A.mat(m)[:2],('D',m))
        if o.loc.get((n,c)): return o.loc[n,c].pop(0)             # every material belongs to one part only: the loader looks up its texture once
        if o.mt is None:
            o.mt={}
            for a in o.A.at:
                for m in o.A.mats(o.A.w(a+0x14)): o.mt.setdefault(o.A.mat(m)[:2],('D',m))
        old=[(k,m[1]) for k,m in o.mt.items() if m[0]=='D']; like=[m for k,m in old if k[0]==n] or [m for k,m in old if k[0] and k[0][:3]!='xv_'] ; l=like[0]
        w=list(struct.unpack_from('<6I',o.b,l)); w[1]=int(c,16); pt={4*t:o.o.P['D',l+4*t] for t in range(2,6) if ('D',l+4*t) in o.o.P}
        if n: pt[0]=o.string(n)
        else: w[0]=0
        p=o.o.new(struct.pack('<6I',*w),pt)
        for l0 in(0x2c,0xa4):                                    # painted in the first / second colour of the vehicle, as on PS2
            r=[h for h in range(l0,l0+0x64 if l0>0x2c else 0xa4,4) if h in o.B.rel and o.B.w(h)==m2]
            if r:
                gone=[m[1] for v in o.loc.values() for m in v if o.A.mat(m[1])[:2] not in o.need]; h=l0
                while ('D',h) in o.o.P and o.o.P['D',h] not in [('D',m) for m in gone]: h+=4     # an entry of a material that disappears, or the end
                assert h<l0+0x74; o.o.P['D',h]=p; o.log.append('kleurlijst %x'%l0)
        o.log.append('materiaal %s/%s naar %s'%(n,c,o.A.mat(l)[0])); return p
    def geometry(o,at2,move=0.):
        """PS2 geometry -> new geometry object here"""
        B=o.B; g2=B.w(at2+0x14); k,h=B.geo[g2]; X=[strip_ps2(o.c,k,h,j) for j in range(h['ns'])]
        for x,m in zip(X,h['M']): assert x and len(x[0][2])==m['nt']+2
        U,N_,Q=[np.vstack([x[0][t] for x in X]) for t in range(3)]
        P0=Q/32768.*np.array(h['sc'])+np.array(h['po'])+move; g=next(iter(o.A.geo.values()))[1]; sc,po=np.array(g['sc']),np.array(g['po'])
        if np.abs((P0-po)/sc).max()>=.9999: sc,po=np.array(h['sc']),np.array(h['po']); o.log.append('eigen schaal')
        import rec; rec.scale(12,Q,h['sc'],h['po'],move,sc,po); V=np.rint((P0-po)/sc*32768); assert abs(V).max()<32768; ns=h['ns']; of=0x48+0x30*ns
        H=bytearray(of); struct.pack_into('<3I',H,0,of+12*len(Q),0x121,ns); struct.pack_into('<4f',H,0x10,*(np.array(h['sph'][:3])+move),h['sph'][3]); struct.pack_into('<3fI3fI',H,0x20,*sc,len(Q),*po,0); struct.pack_into('<I',H,0x40,of); q_=0
        for j,m in enumerate(h['M']): struct.pack_into('<IHHfffffff',H,0x48+0x30*j,q_*12,m['nt'],m['mt'],dens(h['M'],j,U,P0,q_),1.,1.,*(np.array(m['sph'][:3])+move),m['sph'][3]); q_+=m['nt']+2
        v=np.zeros((len(Q),12),np.uint8); v[:,:2]=U; v[:,2:5]=N_.astype('i1').view(np.uint8); v[:,6:]=np.frombuffer(V.astype('<i2').tobytes(),np.uint8).reshape(-1,6)
        o.need={B.mat(m)[:2] for m in B.mats(g2)}; M=[o.material(m) for m in B.mats(g2)]; ml=o.o.new(bytes(4*len(M)),{4*i:m for i,m in enumerate(M)})
        return o.o.new(struct.pack('<8I',8,0,1,0,len(M),16,0,0)+bytes(H)+v.tobytes(),{12:ml})
    def own(o,g):
        o.loc={}
        for m in o.A.mats(g): o.loc.setdefault(o.A.mat(m)[:2],[]).append(('D',m))
    def swap(o,a1,a2):
        """atomic a1 gets geometry and materials of PS2 atomic a2; the old geometry goes"""
        g=o.A.w(a1+0x14); k,h=o.A.geo[g]; o.own(g); f1,f2=o.A.w(a1+4),o.B.w(a2+4); mv=o.B.pos(f2)[3,:3]-o.A.pos(f1)[3,:3] if o.A.fr[f1][:5]=='extra' else 0.; o.o.P['D',a1+0x14]=o.geometry(a2,mv); l=h['sz']+0x20; o.o.cut.append((g,g+(l&~15))); o.new+=1
    def remat(o,a1,a2):
        """only other materials"""
        g=o.A.w(a1+0x14); o.own(g); o.need={o.B.mat(m)[:2] for m in o.B.mats(o.B.w(a2+0x14))}; M=[o.material(m) for m in o.B.mats(o.B.w(a2+0x14))]; assert len(M)==o.A.w(g+0x10); o.o.P['D',g+0xc]=o.o.new(bytes(4*len(M)),{4*i:m for i,m in enumerate(M)}); o.new+=1
    def extra(o,a2):
        """a part the PSP model does not have: node 'extra1' + atomic + geometry, listed as the vehicle's only optional part"""
        assert struct.unpack_from('<2I',o.b,0x24)==(0,0); I4=struct.pack('<16f',1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1); o.loc={}; g=o.geometry(a2); w=o.B.w
        f2=w(a2+4); m=np.frombuffer(o.c[f2+0x10:f2+0x50],'<f4'); assert np.allclose(m[[0,5,10]],1) and np.abs(m[12:15]).max()<.01,m
        fr=o.o.new(struct.pack('<4I',0x0380ca00,0,0,0)+I4+I4+struct.pack('<8I',0,0,0,0xaaaaaaaa,0,0,0,0)); at=o.o.new(struct.pack('<13I',0x00041501,0,0,0,0xaaaaaaaa,0,0,0,0,w(a2+0x24),w(a2+0x28),0,0)); P_=o.o.P
        for x in(8,12): P_['N',fr[1]+x]=('N',at[1]+8); P_['N',at[1]+x]=('N',fr[1]+8)
        P_['N',fr[1]+0x98]=fr; P_['N',fr[1]+0xa8]=o.string('extra1'); P_['N',at[1]+4]=fr; P_['N',at[1]+0x14]=g; cl=o.o.new(bytes(16),{0:at}); o.o.G+=bytes(4); P_['G',len(o.o.G)-4]=('N',at[1]+0x24); o.o.h=(*o.o.h[:7],o.o.h[7]+0x10000); struct.pack_into('<I',o.o.D,0x1c,o.o.h[7]); struct.pack_into('<I',o.o.D,0x24,1); P_['D',0x28]=cl; o.new+=1; return at
def dens(M,j,U,P0,q_):
    n=M[j]['nt']+2; u=U[q_:q_+n].astype(float)/128; p=P0[q_:q_+n]; a=b=0.
    for t in range(n-2): d,e=u[t+1]-u[t],u[t+2]-u[t]; a+=abs(d[0]*e[1]-d[1]*e[0]); b+=np.linalg.norm(np.cross(p[t+1]-p[t],p[t+2]-p[t]))
    return float(np.sqrt(a/b)) if b>0 else 0.
def addtex(b,names,src,raster):
    """textures with these names from a PS2 texture file into a PSP one"""
    o=Out(b); T=[(n,t,r) for n,t,r in texs(src,0,len(src),'ps2') if n in names]; assert len(T)==len(names),(T,names)
    for n,t,r in T:
        q_=ps2raster(src,0,r); j,p=ps2pix(src,q_); w,h=q_['w'],q_['h']; p,d=four(j,p,q_['dep']); x,m=encode(j,p,d); da=o.new(x); ra=o.new(struct.pack('<IIHBBBBBB',0,0,max(w*d//8,16),w.bit_length()-1,h.bit_length()-1,d,m,0,FLAG[d]),{4:da})
        last=o.P['D',0x2c]; tx=o.new(struct.pack('<4I',0,0,0,0)+n.encode()+bytes(64-len(n))+struct.pack('<I',1),{0:ra,4:('D',0x20),8:('D',0x28),12:last}); o.P[last]=(tx[0],tx[1]+8); o.P['D',0x2c]=(tx[0],tx[1]+8); print('  textuur',n,w,h,d,'bit')
    return o.done()
SWAP={172:None,193:None,218:None,210:('bonnet_dummy',),182:('chassis_hi',),178:('boot_dummy',),227:('extra1','extra2'),184:('chassis_hi',)}     # None: every part with another number of materials
REMAT=(184,219,265)
TEX={7751:('flatbed868bit128extra',),7757:('taxisign',),7714:('taxisign',)}
def cars(img,W):
    """img: archive (bytearray), W: words for GAME.DTZ"""
    def put(i,n):
        img.extend(bytes(-len(img)%2048)); of=len(img)//2048; img.extend(n+bytes(-len(n)%2048)); W.extend([(T1+20*i,of),(T1+20*i+4,(len(n)+2047)//2048)])
    import re as re_; y=[int(x,0) for x in re_.search(r'y_words\[\][^=]*=\{([^}]*)\}',open('/home/claude/v33/gen.h').read()).group(1).split(',') if x.strip()]; Z=bytearray(z)
    for a,v in zip(y[::2],y[1::2]):
        if a: struct.pack_into('<I',Z,a,v)                    # the textures that V33 already moved
    cur=lambda i:(lambda s,n:bytes(img[s*2048:s*2048+struct.unpack_from('<I',img,s*2048+8)[0]]))(*struct.unpack_from('<2I',Z,T1+20*i))
    for i in sorted(set(SWAP)|set(REMAT)|{221}):
        b=cur(i); assert b==ch(P,e1(i)); c=Car(i,b); ka,kb=c.keyed(c.A),c.keyed(c.B); sw=rm=0
        for k in ka:
            if k not in kb or len(ka[k])!=1 or len(kb[k])!=1: continue
            x,y=ka[k][0],kb[k][0]; f=lambda C,a:[C.mat(m)[:2] for m in C.mats(C.w(a+0x14))]; p,q_=f(c.A,x),f(c.B,y); want=SWAP.get(i,())
            if (want is None and len(p)!=len(q_)) or (want and k[0] in want): c.swap(x,y); sw+=1
            elif i in REMAT and p!=q_: c.remat(x,y); rm+=1
        if i==221: c.extra([a for a in c.B.at if c.B.fr[c.B.w(a+4)]=='extra1'][0])
        n=c.o.done(); D_=Clump(n,'psp'); assert len(D_.at)==len(c.A.at)+(i==221),(len(D_.at),len(c.A.at)); print(i,VN[i-1],'delen',sw,'alleen materiaal',rm,len(b),'->',len(n),c.log); put(i,n)
    for i,nm in TEX.items(): b=cur(i); n=addtex(b,nm,ch(S,e2(i)),0); print(' ',i,len(b),'->',len(n)); put(i,n)
if __name__=='__main__':
    I=bytearray(open('/home/claude/v33/GTA3PSP.IMG','rb').read()); W=[]; cars(I,W); print(len(W))
