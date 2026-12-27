"""lui38.py : people and loose objects whose PS2 shape is different -> PSP archive (V38)"""
from skin import *
from trans import addtex,T1
from texport import *
def dns(u,us,p,n):
    a=b=0.; U=u.astype(float)/128*np.array(us)
    for t in range(n): d,e=U[t+1]-U[t],U[t+2]-U[t]; a+=abs(d[0]*e[1]-d[1]*e[0]); b+=np.linalg.norm(np.cross(p[t+1]-p[t],p[t+2]-p[t]))
    return float(np.sqrt(a/b)) if b>0 else 0.
def split(m):
    """strip -> strips that use at most 8 bones: [(vertex indices, bones)]"""
    B=[{int(b) for b,w in zip(x,y) if round(float(w)*128)>0} for x,y in zip(m['bi'],m['wf'])]; o=[]; s=0; n=len(B)
    p=m['p']; flat=lambda t:(p[t]==p[t+1]).all() or (p[t+1]==p[t+2]).all() or (p[t]==p[t+2]).all()
    while s<n-2:
        if flat(s): s+=1; continue                               # join of two strips: nothing to draw
        S=set(); e=s
        while e<n and len(S|B[e])<=8: S|=B[e]; e+=1
        if e-s<3:                                                # one triangle with more than 8 bones: the lightest ones go
            T=collections.Counter()
            for t in range(s,s+3):
                for b_,w in zip(m['bi'][t],m['wf'][t]): T[int(b_)]+=float(w)
            S={b_ for b_,_ in T.most_common(8)}; e=s+3; m.setdefault('licht',[]).append(round(sum(T.values())-sum(T[b_] for b_ in S),3))
        while e-s>3 and flat(e-3): e-=1
        o.append(([s]*(s&1)+list(range(s,e)),sorted(S,reverse=True)))
        s=e-2 if e<n else n
    return o
def wq(w):
    """weights of one vertex, in 128ths, sum 128"""
    r=np.rint(w*128).astype(int); r[np.argmax(r)]+=128-r.sum(); return r
class Ding:
    def __init__(o,i,b): o.i=i;o.b=b;o.c=ch(S,e2(i));o.o=Out(b);o.ra=rels(b);o.rb=rels(o.c);o.log=[]
    def matlist(o,ga,gb):
        A=[(gmat(o.b,o.ra,m),m) for m in glist(o.b,ga)]; left=A[:]; L=[]
        for m2 in glist(o.c,gb):
            q_=gmat(o.c,o.rb,m2); r=[x for x in left if x[0]==q_] or [x for x in left if x[0][0]==q_[0] and x[0][0] not in [gmat(o.c,o.rb,m)[0] for m in glist(o.c,gb) if m!=m2]]
            if r: left.remove(r[0]); L.append(('D',r[0][1])); continue
            l=next(x[1] for x in A if x[0][0]); w=list(struct.unpack_from('<6I',o.b,l)); w[1]=int(q_[1],16); pt={4*t:o.o.P['D',l+4*t] for t in range(2,6) if ('D',l+4*t) in o.o.P}; p=o.b.find(b'\0'+q_[0].encode()+b'\0'); pt[0]=o.o.reg(p+1) if p>=0 else o.o.new(q_[0].encode()+b'\0',al=4); L.append(o.o.new(struct.pack('<6I',*w),pt)); o.log.append('nieuw materiaal '+q_[0])
        if left: o.log.append('vervalt '+','.join(x[0][0] for x in left))
        return o.o.new(bytes(4*len(L)),{4*i:m for i,m in enumerate(L)}),len(L)
    def put(o,k,H,v,gb):
        """new geometry object, all pointers to the old one move along"""
        ga=k-0x20; ml,n=o.matlist(ga,gb); g=bytearray(o.b[ga:k]); struct.pack_into('<I',g,0x10,n); pt={c:o.o.P['D',ga+c] for c in range(0,0x20,4) if ('D',ga+c) in o.o.P}; pt[12]=ml; sz=struct.unpack_from('<I',o.b,k)[0]; N=o.o.new(bytes(g)+bytes(H)+v,pt); c=0
        for a,t in list(o.o.P.items()):
            if t==('D',ga): o.o.P[a]=N; c+=1
        assert c>=1; l=(sz+0x20)&~15; assert not any(a[0]=='D' and ga+0x20<=a[1]<ga+l or t[0]=='D' and ga<=t[1]<ga+l for a,t in o.o.P.items() if a[1] not in range(ga,k) or a[0]!='D'),'pointer into the old geometry'; o.o.cut.append((ga,ga+l))
    def header(o,vt,M,nv,st,sc,po,sph):
        ns=len(M); of=0x48+0x30*ns; H=bytearray(of); struct.pack_into('<3I',H,0,of+st*nv,vt,ns); struct.pack_into('<4f',H,0x10,*sph); struct.pack_into('<3fI3fI',H,0x20,*sc,nv,*po,0); struct.pack_into('<I',H,0x40,of); q_=0
        for j,(nt,mt,d,us,sp,pal) in enumerate(M):
            struct.pack_into('<IHH3f4f',H,0x48+0x30*j,q_*st,nt,mt,d,*us,*sp); q_+=nt+2
            if pal is not None: H[0x48+0x30*j+0x28:0x48+0x30*j+0x30]=bytes((pal+[0]*8)[:8])
        return H
    def scale(o,k,Q):
        sc=np.array(struct.unpack_from('<3f',o.b,k+0x20)); po=np.array(struct.unpack_from('<3f',o.b,k+0x30)); return sc,po
    def prop(o):
        k,vt,_,_=vt_scan(o.b)[0]; kb,g=g2(o.c)[0]; assert len(vt_scan(o.b))==1 and len(g2(o.c))==1; X=[raw(o.c,kb,g,j) for j in range(g['ns'])]; f=lambda p:p/32768.*np.array(g['sc'])+np.array(g['po']); sc,po=o.scale(k,None); Q=np.vstack([f(x[0]) for x in X])
        if np.abs((Q-po)/sc).max()>=.9999: sc,po=np.array(g['sc']),np.array(g['po'])
        import rec; rec.scale({0x115:10,0x121:12}[vt],np.vstack([x[0] for x in X]),g['sc'],g['po'],0.,sc,po)
        M=[];V=[]
        for x,m,j in zip(X,g['M'],range(99)):
            p=f(x[0]); us=struct.unpack_from('<2f',o.c,kb+0x40+0x30*j+16); sp=struct.unpack_from('<4f',o.c,kb+0x40+0x30*j); M.append((m['nt'],m['mt'],dns(x[1],us,p,m['nt']),us,sp,None)); i16=np.rint((p-po)/sc*32768).astype('<i2'); st={0x115:10,0x121:12}[vt]; v=np.zeros((len(p),st),np.uint8); v[:,:2]=x[1]; v[:,-6:]=np.frombuffer(i16.tobytes(),np.uint8).reshape(-1,6)
            if vt==0x115: v[:,2:4]=np.frombuffer(x[2].astype('<u2').tobytes(),np.uint8).reshape(-1,2)
            else: v[:,2:5]=x[2].view(np.uint8)
            V.append(v)
        V=np.vstack(V); o.put(k,o.header(vt,M,len(V),st,sc,po,g['sph']),V.tobytes(),kb-0x20)
    def ped(o):
        x,y=psp_skin(o.b),ps2_skin(o.c); k=x['k']; sc,po=x['s'],x['po']; M=[];V=[]
        Q=np.vstack([m['q'] for m in y['M']]); 
        if np.abs((Q-po)/sc).max()>=.9999: sc,po=np.array(y['g']['sc']),np.array(y['g']['po']); o.log.append('eigen schaal')
        ma=[gmat(o.b,o.ra,t)[0] for t in glist(o.b,k-0x20)]; mb=[gmat(o.c,o.rb,t)[0] for t in glist(o.c,y['k']-0x20)]; from scipy.spatial import cKDTree
        AP=np.vstack([m['p'] for m in x['M']]); AW=[{int(b_):int(w) for b_,w in zip(m['pal'],r) if w} for m in x['M'] for r in m['w']]; AT=cKDTree(AP); used=set(); eq=uvn=conv=0
        def add(p,u,n8,W,pal,mt,us,dn=None):
            v=np.zeros((len(p),20),np.uint8); v[:,8:10]=u; v[:,10:13]=n8.astype('i1').view(np.uint8); v[:,14:]=np.frombuffer(np.rint((p-po)/sc*32768).clip(-32768,32767).astype('<i2').tobytes(),np.uint8).reshape(-1,6); v[:,:8]=W; assert (v[:,:8].astype(int).sum(1)==128).all()
            lo,hi=p.min(0),p.max(0); c=(lo+hi)/2; M.append((len(p)-2,mt,dn if dn else dns(u,us,p,len(p)-2),us,(*c,float(np.linalg.norm(p-c,axis=1).max())),pal)); V.append(v)
        for m in y['M']:
            c=[j for j,t in enumerate(x['M']) if j not in used and t['nt']==m['nt'] and ma[t['mt']]==mb[m['mt']] and np.abs(t['p']-m['q']).max()<.003]
            if c:                                                                     # same strip: weights of the PSP, picture coordinates of the PS2
                j=c[0]; used.add(j); t=x['M'][j]; same=np.array_equal(t['u'],m['u']) and np.allclose(t['us'],m['us'],atol=1e-3); eq+=same; uvn+=not same; add(t['p'],m['u'],t['n'],t['w'],t['pal'],m['mt'],m['us'],t['dens'] if same else None); continue
            conv+=1; d,q_=AT.query(m['q']); m['bi']=m['bi'].astype(int); m['wf']=m['wf'].astype(float).copy(); m['bi']=m['bi'].copy()
            for t in range(len(d)):                                                    # vertex that the PSP has too: its weights
                if d[t]<.003:
                    w=sorted(AW[q_[t]].items(),key=lambda e:-e[1])
                    if len(w)<=4: m['bi'][t]=[e[0] for e in w]+[0]*(4-len(w)); m['wf'][t]=[e[1]/128. for e in w]+[0.]*(4-len(w))
                else: m['nieuw']=m.get('nieuw',0)+1; m['wf'][t][m['wf'][t]<.06]=0; m['wf'][t]/=m['wf'][t].sum()
            for ix,pal in split(m):
                W=np.zeros((len(ix),8),int)
                for r,t in enumerate(ix):
                    wf=np.array([w if int(b_) in pal else 0. for b_,w in zip(m['bi'][t],m['wf'][t])]); wf/=wf.sum()
                    for b_,w in zip(m['bi'][t],wq(wf)):
                        if w>0: W[r,pal.index(int(b_))]+=w
                add(m['q'][ix],m['u'][ix],m['n'][ix],W,pal,m['mt'],m['us'])
        o.log.append('gelijk %d, andere uv %d, omgezet %d (nieuwe punten %s)'%(eq,uvn,conv,[m['nieuw'] for m in y['M'] if 'nieuw' in m]))
        if any('licht' in m for m in y['M']): o.log.append('gewicht weg per driehoek %s'%[m['licht'] for m in y['M'] if 'licht' in m])
        V=np.vstack(V); sph=struct.unpack_from('<4f',o.b,k+0x10); o.log.append('stroken %d->%d punten %d->%d'%(len(x['M']),len(M),x['nv'],len(V))); o.put(k,o.header(0x1c321,M,len(V),20,sc,po,sph),V.tobytes(),y['k']-0x20)
PROP=(357,7390,7391,7392); PED=(10,11,14,28,80,130,142,147)             # 83 and 90 stand in another pose in the PS2 file, no visible difference
TADD={8042:('whitewall128',8051),7679:('cs_phcollins_mic',7679),7674:('ig_louise_head',7674)}
TSAME={7560:'hmobe_torso',7612:'wmypi_torso'}
def run(img,W):
    import re
    y=[int(v,0) for v in re.search(r'y_words\[\][^=]*=\{([^}]*)\}',open('/home/claude/v33/gen.h').read()).group(1).split(',') if v.strip()]; Z=bytearray(z)
    for a,v in list(zip(y[::2],y[1::2]))+W:
        if a: struct.pack_into('<I',Z,a,v)
    cur=lambda i:(lambda s:bytes(img[s*2048:s*2048+struct.unpack_from('<I',img,s*2048+8)[0]]))(struct.unpack_from('<I',Z,T1+20*i)[0])
    def put(i,n): img.extend(bytes(-len(img)%2048)); of=len(img)//2048; img.extend(n+bytes(-len(n)%2048)); W.extend([(T1+20*i,of),(T1+20*i+4,(len(n)+2047)//2048)])
    for i in PROP+PED:
        b=cur(i); assert b==ch(P,e1(i)),i; d=Ding(i,b); d.prop() if i in PROP else d.ped(); n=d.o.done(); put(i,n)
        # read back: same triangles as the PS2
        print(i,d.log)
        t1=tri([m for x in psp_parts(n) for m in x[2]]); t2=tri([m for x in ps2parts(d.c) for m in x[2]]) if i in PROP else tri([(0,m['q'],0) for m in ps2_skin(d.c)['M']]); assert abs(area(t1).sum()/area(t2).sum()-1)<.002 and len(vt_scan(n))==1,(i,area(t1).sum(),area(t2).sum()); print(i,len(b),'->',len(n),'driehoeken',len(t1),d.log)
    for i,(nm,s) in TADD.items(): b=cur(i); n=addtex(b,(nm,),ch(S,e2(s)),0); put(i,n); print(' ',i,len(b),'->',len(n))
    for i,nm in TSAME.items():
        s=struct.unpack_from('<I',Z,T1+20*i)[0]*2048; l=struct.unpack_from('<I',img,s+8)[0]; r1={n:r for n,t,r in texs(img,s,l,'psp')}[nm]; I=pspinfo(img,s,r1); s2=e2(i)[0]*2048; r2={n:r for n,t,r in texs(S,s2,struct.unpack_from('<I',S,s2+8)[0],'ps2')}[nm]; q_=ps2raster(S,s2,r2); ix,p=ps2pix(S,q_); x,m=encode(ix,p,I['dep']); old=pspsize(I['w'],I['h'],I['dep'],I['mips'])+(4<<I['dep']); assert (ix.shape[1],ix.shape[0])==(I['w'],I['h']) and m==I['mips'] and len(x)==old,(nm,m,I); img[s+I['p']:s+I['p']+old]=x; print('  zelfde maat',nm)
if __name__=='__main__': I=bytearray(open('/home/claude/v33/GTA3PSP.IMG','rb').read()); W=[]; run(I,W); print(len(W))
