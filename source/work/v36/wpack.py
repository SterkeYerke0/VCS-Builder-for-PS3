"""wpack.py AREA... : V34 world files. PSP world + all larger PS2 textures (resident, sectors, zones) + chosen PS2 objects"""
import sys,os,zlib,pickle; sys.path[:0]=['/home/claude/v36','/home/claude/v33','/home/claude/hd']
from wadd import *
from texport import pspsize
from add import *
OUT='/home/claude/v36/'
KEEP=None if os.environ.get('ALLES') else (lambda k: {n:k.get(n,set()) for n in('BEACH','MAINLA','MALL')})({k:set(v) for k,v in __import__('json').load(open(OUT+'keep.json')).items()})
def dyn(W):
    """loose objects that the game takes from the world file, never from GTA3PSP.IMG: 48-byte records scale xyz, resource<<16|model, offset xyz, 0x400, sphere"""
    d=bytes(W.d); n=len(d)//4; w=np.frombuffer(d[:4*n],'<u4'); f=np.frombuffer(d[:4*n],'<f4'); R={}
    for j in np.nonzero((w[7:]&0xffff)==0x400)[0]:
        s=f[j:j+3]; r,m=int(w[j+3])>>16,int(w[j+3])&0xffff
        if (s>0).all() and (s<2000).all() and r in W.res and 0<m<7941: R[m]=(r,np.array(s,float),int(4*j))
    return R
def hart():
    """the PS2 world file has only the disc behind the heart; the full PS2 model is in its archive. -> parts [(material, count, density, us, vs, vertices)], scale, offset, sphere, texture"""
    import lui38 as L
    d=L.Ding(467,L.ch(L.P,L.e1(467))); d.prop(); n=d.o.done(); k,vt,ns,nv=L.vt_scan(n)[0]; assert vt==0x115 and ns==2; of,=struct.unpack_from('<I',n,k+0x40); o=[]
    for j in range(ns):
        q_,nt,mt,de,us,vs=struct.unpack_from('<IHH3f',n,k+0x48+0x30*j); o.append((mt,nt+2,de,us,vs,n[k+of+q_:k+of+q_+10*(nt+2)]))
    src=L.ch(L.S,L.e2(7879)); r={a:r for a,t,r in L.texs(src,0,len(src),'ps2')}['dr_newheart']; R=ps2raster(src,0,r); i,c=ps2pix(src,R); x,m=encode(i,c,R['dep']); x+=bytes(-len(x)%16)
    hd=0x120000|{4:4,8:5}[R['dep']]|(min(m,8)-1)<<4|(R['w'].bit_length()-1)<<8|(R['h'].bit_length()-1)<<12
    return o,n[k+0x20:k+0x2c],n[k+0x30:k+0x3c],n[k+0x10:k+0x20],hd,x
VORM=(7389,7390,7391)                                           # V38: road blocks, other shape on PS2. Not 466: the PSP heart is the nicer one (glints), the PS2 one is flat red
def splice(b,edits,relo,vptr={}):
    """b: chunk with pointers from its start; edits [(pos,oldlen,new)]; relo: pointer positions. vptr {position: insertion shift} for pointers that sit on an insertion point"""
    edits=sorted(edits,key=lambda e:(e[0],e[1])); P=[e[0] for e in edits]; cum=[0]
    for i,e in enumerate(edits):
        cum.append(cum[-1]+len(e[2])-e[1])
        if i and e[0]<edits[i-1][0]+edits[i-1][1]: raise ValueError('overlap')
    f=lambda x: x+cum[bisect.bisect_left(P,x)]                                     # an edit at x itself does not move x
    o=[];q_=0
    for p,l,n in edits: o.append(b[q_:p]); o.append(n); q_=p+l
    o.append(b[q_:]); n=bytearray(b''.join(o)); R=[]
    for r in relo:
        v=struct.unpack_from('<I',b,r)[0]; nr=f(r); w=f(v)+vptr.get(r,0); struct.pack_into('<I',n,nr,w); R.append(nr)
    return n,R,f
def pinst(w,id_,r):
    """PS2 instance -> PSP instance"""
    m=struct.unpack('<16f',struct.pack('<16I',*w[4:20])); o=[r<<16|id_,w[1],w[2],0x3a000000]
    for a in range(4):
        for c in range(3): o.append(0x3b000000|struct.unpack('<I',struct.pack('<f',m[4*a+c]))[0]>>8)
    return struct.pack('<17I',*(o+[0x0b000000]))
ptr3=lambda w:np.array([struct.unpack('<f',struct.pack('<I',(x&0xffffff)<<8))[0] for x in w[13:16]])
def half(x): return struct.pack('<e',min(float(x),60000.))
def dens(A,B,r,w):
    """texel density per part of a PS2 mesh in its place"""
    o=[]; m=mat(B,w)[:3]
    for x in ps2(*blob(B,r)):
        t=np.array(tris(x)); 
        if not len(t) or x[2] is None: o.append(1.); continue
        bb,p=blob(B,x[0]); T=ps2raster(bb,0,p); V=(x[1][t]/32768.)@m; U=x[2][t]*[T['w'],T['h']]; aw=np.linalg.norm(np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]),axis=1).sum(); e=U[:,1]-U[:,0]; h=U[:,2]-U[:,0]; au=abs(e[:,0]*h[:,1]-e[:,1]*h[:,0]).sum(); o.append(np.sqrt(au/aw) if aw>0 and au>0 else 1.)
    return o
class Tex:
    def __init__(o,A,B):
        o.A,o.B=A,B; o.tm=texmap(A.n,A,B); o.new={}; o.c={}; inv={}; keep=KEEP.get(A.n) if KEEP else None
        for v,u in sorted(o.tm.items()):
            if u in A.where and v in B.where and istex_c(A,u) and istex_c(B,v) and u not in inv: inv[u]=v
        for u,v in inv.items():
            if keep is not None and u not in keep: continue
            I=pinfo(*blob(A,u)); b,p=blob(B,v); R=ps2raster(b,0,p)
            if I['dep'] is None or R['dep'] not in(4,8) or R['w']*R['h']<=I['w']*I['h'] or max(R['w'],R['h'])>512: continue
            o.new[u]=(v,np.sqrt(R['w']*R['h']/(I['w']*I['h'])),pspsize(I['w'],I['h'],I['dep'],I['mips'])+(4<<I['dep']),True)
        o.da,o.db=dyn(A),dyn(B); o.los=0; S0=sorted(A.res.values())
        def room(u):                                                # 4072 (metal door) has less data than its header says
            if A.where[u][0]!='L': return 1<<30
            p=A.res[u]; return S0[bisect.bisect_right(S0,p)]-struct.unpack_from('<I',A.d,p+4)[0]-16
        hb={minfo(q,m)['h']:m for m in o.db if minfo(q,m)}; o.pr={m:hb[minfo(z,m)['h']] for m in o.da if minfo(z,m) and minfo(z,m)['h'] in hb}   # numbers differ by a few, names do not
        for m in sorted(o.pr):                                      # V38: textures of the loose objects
            x,y=psp(*blob(A,o.da[m][0])),ps2(*blob(B,o.db[o.pr[m]][0]))
            if len(x)!=len(y) or m in VORM and m!=7390: continue
            for i,j in zip(x,y):
                u,v=i[0],j[0]
                if u not in A.where or v not in B.where: continue
                o.tm.setdefault(v,u)
                if m==524 or u in o.new: continue
                I=pinfo(*blob(A,u)); b,p=blob(B,v); R=ps2raster(b,0,p)
                if R['w']*R['h']>I['w']*I['h']: o.new[u]=(v,np.sqrt(R['w']*R['h']/(I['w']*I['h'])),min(pspsize(I['w'],I['h'],I['dep'],I['mips'])+(4<<I['dep']),room(u)),True); o.los+=1
        for u,v in ALTIJD.get(A.n,{}).items():
            I=pinfo(*blob(A,u)); b,p=blob(B,v); R=ps2raster(b,0,p); assert I['dep'] is not None and R['dep'] in(4,8) and max(R['w'],R['h'])<=512,(u,v,I['dep'],R['dep'],R['w'],R['h']); g=R['w']*R['h']/(I['w']*I['h'])
            o.new[u]=(v,np.sqrt(g),pspsize(I['w'],I['h'],I['dep'],I['mips'])+(4<<I['dep']),g>1)
        o.done=set(); o.uvs=UVS.get(A.n,{}); o.mt=MODELTEX.get(A.n,{})
    def enc(o,v,mark=False):
        if (v,mark) not in o.c:
            b,p=blob(o.B,v); R=ps2raster(b,0,p); i,c=ps2pix(b,R); c=c.copy(); mk=mark and c[:1<<R['dep'],3].min()>=250
            if mk: c[0,3],c[1,3]=253,251                               # recognised by tex_tail
            x,m=encode(i,c,R['dep']); x+=bytes(-len(x)%16)
            o.c[v,mark]=(0x120000|{4:4,8:5}[R['dep']]|(min(m,8)-1)<<4|(R['w'].bit_length()-1)<<8|(R['h'].bit_length()-1)<<12,x)
        return o.c[v,mark]
def texedits(T,b,items):
    """edits + header patches for the resources (id,offset) of a chunk"""
    E={}; H=[]; F=[]; b=bytearray(b)
    for a,p in items:
        if a not in T.A.where: continue
        if istex_c(T.A,a):
            if a in T.new:
                v,_,ol,mk=T.new[a]; hd,x=T.enc(v,mk); at=struct.unpack_from('<I',b,p+4)[0]; E[at]=(at,ol,x); H.append((p,hd))
        else:
            n=struct.unpack_from('<I',b,p)[0]
            for k in range(n):
                t=struct.unpack_from('<H',b,p+8+24*k)[0]
                if a in T.mt and t in T.mt[a]:
                    I,J=(pinfo(*blob(T.A,x)) for x in(t,T.mt[a][t])); t=T.mt[a][t]; struct.pack_into('<H',b,p+8+24*k,t); F.append((p+16+24*k,np.sqrt(J['w']*J['h']/(I['w']*I['h'])))); T.done.add(a)
                if t in T.uvs: F+=[(p+12+24*k,T.uvs[t][0]),(p+14+24*k,T.uvs[t][1])]
                if t in T.new: F.append((p+16+24*k,T.new[t][1]))
    for p,hd in H: struct.pack_into('<I',b,p,hd)
    for p,s in F: b[p:p+2]=half(np.frombuffer(bytes(b[p:p+2]),'<f2')[0]*s)
    return bytes(b),list(E.values())
def pack(n):
    A,B=Area(n,'psp'),Area(n,'ps2'); assert not A.bad and len(A.sec)==len(A.S),(n,len(A.bad)); T=Tex(A,B); tf=lambda v:T.tm.get(v)
    d=bytes(A.d); h=struct.unpack_from('<6I',d,0); rel=list(struct.unpack_from('<%dI'%h[5],d,h[4])); body=d[:h[3]]
    # ---- new resources: meshes of the added objects and textures the PSP does not have
    free=[i for i in range(1,A.nres) if i not in A.where]; add=ADD.get(n,{}); drop=DROP.get(n,set()); NM={}; NT={}; app=[]; ins=collections.defaultdict(list); used={w[0]&0x7fff for s in A.sec.values() for p_,w,o in s['L']}; idf=[i for i in range(0x7fff,0x20,-1) if i not in used]; NI={}
    def tex(v):
        u=tf(v)
        if u is not None and u in A.res: return u             # an added model stays in memory, so its textures must too
        if v not in NT: NT[v]=free.pop(0); hd,x=T.enc(v); app.append((NT[v],'t',hd,x))
        return NT[v]
    for k,s in sorted(B.sec.items()):
        if k not in A.sec or not A.sec[k]['big']: continue
        for ps,w,o in s['L']:
            i,r=w[0]&0xffff,w[0]>>16
            if i not in add: continue
            if isinstance(add[i],tuple) and not any(x[0] in add[i][1] for x in ps2(*blob(B,r))): continue
            if r not in NM:
                only=add[i][1] if isinstance(add[i],tuple) else None; m=bytearray(tomesh(B,r,tex,only)); D_=[q_ for q_,x in zip(dens(A,B,r,w),ps2(*blob(B,r))) if only is None or x[0] in only]; assert len(D_)==struct.unpack_from("<I",m,0)[0]>0,(i,add[i],r,len(D_),m[:8])
                for j,q_ in enumerate(D_): m[16+24*j:18+24*j]=half(q_)
                NM[r]=free.pop(0); app.append((NM[r],'m',0,bytes(m)))
            if i not in NI: NI[i]=idf.pop(0)
            if isinstance(add[i],tuple) and len(add[i])>2:
                w=list(w)
                for c_ in range(3): w[16+c_]=struct.unpack('<I',struct.pack('<f',struct.unpack('<f',struct.pack('<I',w[16+c_]))[0]+add[i][2][c_]))[0]
            ins[k].append((ps,NI[i],pinst(w,NI[i]|(w[0]&0x8000 if False else i&0x8000),NM[r])))
    mvs=MOVE.get(n,{}); wb={}; mk_=collections.Counter()
    for k,s in B.sec.items():
        for ps,w,o in s['L']: wb.setdefault(w[0]&0x7fff,{}).setdefault(k,w)
    DL={}
    for i,j in mvs.items():
        for k,s in A.sec.items():
            for ps,w,o in s['L']:
                if w[0]&0x7fff==i and k in wb[j]: m2=np.array(struct.unpack('<16f',struct.pack('<16I',*wb[j][k][4:20]))).reshape(4,4)[:,:3]; DL[i]=(m2,m2[3]-ptr3(w),wb[j][k]); break
            if i in DL: break
        assert i in DL
    def inst(w,raw):
        i=w[0]&0x7fff
        if i not in DL: return raw
        m,dl,u=DL[i]; m=m.copy(); m[3]=ptr3(w)+dl; mk_[i]+=1; raw=bytearray(raw); struct.pack_into('<2I',raw,4,u[1],u[2])
        for a in range(4):
            for c in range(3): struct.pack_into('<I',raw,16+4*(3*a+c),0x3b000000|struct.unpack('<I',struct.pack('<f',m[a,c]))[0]>>8)
        return bytes(raw)
    # ---- resident file
    items=[(i,p) for i,p in A.res.items()]; body,E=texedits(T,body,items); REC=[]
    for m in VORM:
        if m not in T.pr: continue
        r,sc,j=T.da[m]; r2,s2,j2=T.db[T.pr[m]]; assert sum(x[0]==r for x in T.da.values())==1
        p=A.res[r]; n_=struct.unpack_from('<I',body,p)[0]; l=8+24*n_+10*sum(struct.unpack_from('<H',body,p+10+24*k)[0]&0x7fff for k in range(n_)); E.append((p+16,(l-16)&~15,b''))
        if m==466:
            H_,sc_,po_,sp_,hd_,x_=hart(); tn=free.pop(0); app.append((tn,'t',hd_,x_)); q_=struct.pack('<2I',len(H_),0); ds=psp(d,p)[2][0]
            for mt,cn_,de,us,vs,v in H_:
                a_=np.frombuffer(v,np.dtype([('u','V4'),('p','<i2',3)]))['p']; q_+=struct.pack('<2H',(tn,ds)[mt],cn_)+half(us)+half(vs)+half(de)+bytes(2)+a_.min(0).tobytes()+a_.max(0).tobytes()
            print('   hart',[(h_[0],h_[1]) for h_ in H_],'nieuw plaatje',tn,'schijf',ds); app.append((r,'m',0,q_+b''.join(h_[5] for h_ in H_))); REC.append((j,sc_+struct.pack('<I',r<<16|m)+po_+bytes(body[j+28:j+32])+sp_)); continue
        q_=bytearray(tomesh(B,r2,tex)); P2=ps2(*blob(B,r2))
        for k,x in enumerate(P2):
            t=np.array(tris(x)); v=x[1][t]/32768.*s2; b_,p_=blob(B,x[0]); R=ps2raster(b_,0,p_); u_=x[2][t]*[R['w'],R['h']]; aw=np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1).sum(); e,h_=u_[:,1]-u_[:,0],u_[:,2]-u_[:,0]; au=abs(e[:,0]*h_[:,1]-e[:,1]*h_[:,0]).sum(); q_[16+24*k:18+24*k]=half(np.sqrt(au/aw) if aw>0 and au>0 else 1.)
        app.append((r,'m',0,bytes(q_))); REC.append((j,bytes(B.d[j2:j2+12])+struct.pack('<I',r<<16|m)+bytes(B.d[j2+16:j2+28])+bytes(body[j+28:j+32])+bytes(B.d[j2+32:j2+48])))
    print('  losse objecten: texturen',T.los,'vormen',len(REC))
    for j,x in REC:
        a_=np.frombuffer(bytes(body[j:j+48]),'<f4'); b_=np.frombuffer(x,'<f4'); print('   ',j,'straal',a_[11],'->',b_[11],'schaal',a_[:3],b_[:3]); body=body[:j]+x+body[j+48:]
    body,rel,f=splice(body,E,rel); body=bytearray(body)
    for i,kd,hd,x in app:
        body+=bytes(-len(body)%16); p=len(body)
        if kd=='t': body+=struct.pack('<4I',hd,p+16,0,0)+x; rel.append(p+4)
        else: body+=x
        struct.pack_into('<2I',body,f(A.tab+12*i),p,0) if A.res.get(i) else struct.pack_into('<3I',body,f(A.tab+12*i),p,0,i); a_=f(A.tab+12*i); a_ in rel or rel.append(a_)
    cn,cp=struct.unpack_from('<2I',B.d,0x2d8); bt={x[2]:x for x in (struct.unpack_from('<2BH',B.d,cp+4*k) for k in range(cn))}
    ex=[struct.pack('<2BH',*bt[i&0x7fff][:2],j) for i,j in NI.items() if i&0x7fff in bt]
    if ex:
        cn,cp=struct.unpack_from('<2I',body,0x2d8); assert 0x2dc in rel and 0<cn<500; body+=bytes(-len(body)%16); p=len(body); body+=bytes(body[cp:cp+4*cn])+b''.join(ex); struct.pack_into('<2I',body,0x2d8,cn+len(ex),p); print('  tijdtabel',cn,'+',len(ex))
    body+=bytes(-len(body)%16)
    # ---- streamed file, chunks in the old order
    it=[(s['t'][6],'S',k) for k,s in A.sec.items()]+[(x,'A',x) for x in A.areas]; img=bytearray(); amap={}; mx=0
    for off,kd,k in sorted(it):
        img+=bytes(-len(img)%2048); at=len(img)
        if kd=='S':
            s=A.sec[k]; t=s['t']; b=bytes(0x20)+A.img[off:off+t[2]-0x20]; de,rt,nr=t[3],t[4],t[5]; res=s['res']
        else:
            hh,e=A.areas[k]; t=struct.unpack_from('<8I',A.img,off); b=A.img[off:off+t[2]]; de,rt,nr=t[3],t[4],t[5]; res=[(a&0xffff,p) for a,p in e]
        rl=list(struct.unpack_from('<%dI'%nr,b,rt)); c,E=texedits(T,b[:de],res); vp={}
        if kd=='S' and s['big'] and (k in ins or any(w[0]&0x7fff in drop or w[0]&0x7fff in DL for p_,w,o in s['L'])):
            v=s['v']
            old=c[v[2]:v[10]]; E=[e for e in E if not(v[2]<=e[0]<v[10] or (e[0]==v[10] and e[1]==0))]
            Ls=[]
            for ps in range(8):
                nl=[(w[0]&0x7fff,inst(w,c[o:o+0x44])) for p_,w,o in s['L'] if p_==ps and w[0]&0x7fff not in drop]+[(i,x) for p_,i,x in ins.get(k,[]) if p_==ps]; Ls.append(b''.join(x for i,x in sorted(nl,key=lambda q_:q_[0])))
            y=b''.join(Ls); y+=bytes((len(old)-len(y))%16); E.append((v[2],v[10]-v[2],y)); c2,rl2,g=splice(c,E,rl); q_=g(v[2])
            hp=g(0x28)
            for ps in range(9): struct.pack_into('<I',c2,0x28+4*ps,q_); q_+=len(Ls[ps]) if ps<8 else 0
            c,rl=c2,rl2
        else: c,rl,g=splice(c,E,rl)
        c=bytearray(c); c+=bytes(-len(c)%4); de=len(c); c+=struct.pack('<%dI'%len(rl),*rl); fe=len(c); mx=max(mx,fe); assert fe<=0xcf800
        nt=(t[0],t[1],fe,de,de,len(rl),at,t[7])
        if kd=='S': struct.pack_into('<8I',body,f(s['p']),*nt); img+=c[0x20:]
        else: struct.pack_into('<6I',c,0,t[0],t[1],fe,de,de,len(rl)); img+=c; amap[off,t[2]]=(at,fe)
    lo=sum(t[2]-0x20 for t in [s['t'] for s in A.sec.values()])+sum(h_[2] for h_,e in A.areas.values()); print('  oude IMG gedekt %.2f%%'%(100*lo/len(A.img)))
    img+=bytes(-len(img)%2048); cnt=0; assert set(mk_)==set(mvs) and T.done==set(T.mt),(set(mvs)-set(mk_),T.mt,T.done); print('  verplaatst',len(mk_),'in',sum(mk_.values()),'vakken')
    for q_ in range(0x24,len(body)-8,4):
        y=struct.unpack_from('<2I',body,q_)
        if y in amap: amap_=amap[y]; struct.pack_into('<2I',body,q_,*amap_); cnt+=1
    assert cnt==len(A.areas),(cnt,len(A.areas))
    assert len(set(rel))==len(rel); rel=struct.pack('<%dI'%len(rel),*rel); de=len(body); struct.pack_into('<6I',body,0,h[0],h[1],de+len(rel),de,de,len(rel)//4); full=bytes(body)+rel
    open(OUT+n+'.lvu','wb').write(full); open(OUT+n+'.LVZ','wb').write(zlib.compress(full,9)); open(OUT+n+'.IMG','wb').write(img)
    print(n,'texturen',len(T.new),'toegevoegd: objecten',len(NI),'modellen',len(NM),'texturen',len(NT),'sectoren',len(ins),'zones',cnt,'van',len(A.areas),'vast',len(d)>>10,'->',len(full)>>10,'KB, stream',len(A.img)>>20,'->',len(img)>>20,'MB, grootste blok',mx>>10,'KB',flush=True); return NI
if __name__=='__main__':
    R={n:pack(n) for n in(sys.argv[1:] or('BEACH','MAINLA','MALL'))}; pickle.dump(R,open(OUT+'ids_%s.pkl'%'_'.join(R),'wb'))
