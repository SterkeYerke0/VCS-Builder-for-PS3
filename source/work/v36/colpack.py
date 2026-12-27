"""colpack.py : PS2 collisions into the PSP files.
 - triangles of new objects are added to the collision of the ground piece they stand on (streamed zone block, moved to the end of GTA3PSP.IMG)
 - the wreck at the south point becomes the PS2 rocks: own model info + collision (gen34.h), entity 2788
 - the moved sand heap: matrix of entity 2381"""
import sys,json; sys.path.insert(0,'/home/claude/v33')
import scol
from scol import *
I0=open('/home/claude/v33/GTA3PSP.IMG','rb').read(); A,B=cols(P,z),cols(S,q); hz=lambda D,i:minfo(D,i)['h']
def ps2col(m):
    """(groups [(min,max,first,last)], vertices n3 int/128, triangles [(a,b,c,surface)], counts)"""
    x=B[hz(q,m)]; s=x[6]; c=struct.unpack_from('<4H',S,x[2]+0x30); p=struct.unpack_from('<6I',S,x[2]+0x38); G=[]
    for k in range(c[3]&255):
        b=s+p[3]+0x30*k; f=struct.unpack_from('<8f',S,b); a,e=struct.unpack_from('<2H',S,b+0x20); G.append((f[:3],f[4:7],a,e))
    T=[struct.unpack_from('<3HB',S,s+p[5]+8*k) for k in range(c[1])]; nv=max(max(t[:3]) for t in T)//6+1; V=np.frombuffer(S,'<i2',3*nv,s+p[4]).reshape(-1,3).astype(int); return G,V,T,c,struct.unpack_from('<12f',S,x[2])
def pspcol(I,h,s,D=None):
    c=struct.unpack_from('<4H',I,h+0x30); p=struct.unpack_from('<4I',I,h+0x40); G=[struct.unpack_from('<3hH3hH',I,s+p[1]+16*k) for k in range(c[3]&255)]; T=[struct.unpack_from('<3H2B',I,s+p[3]+8*k) for k in range(c[1])]; nv=max(max(t[:3]) for t in T)//6+1
    return G,np.frombuffer(I,'<i2',3*nv,s+p[2]).reshape(-1,3).astype(int),T,c
import numpy as np
GMAX=197
def merge(base,extra):
    """base (groups,verts,tris) of the PSP; extra [(ps2 model, matrix from object to host)]"""
    G,V,T=[list(g) for g in base[0]],[tuple(v) for v in base[1]],list(base[2]); lit=collections.Counter(t[4] for t in T).most_common(1)[0][0] if T else 0x0a
    for m,M in extra:
        g,v,t,c,f=ps2col(m); w=np.round((v/128.@M[:3]+M[3])*128).astype(int); assert abs(w).max()<32767; b=len(V); f0=len(T); V+=[tuple(x) for x in w]
        T+=[(a+6*b,d+6*b,e+6*b,su,lit) for a,d,e,su in t]
        for lo,hi,x,y in g:
            idx=sorted({i//6 for k in range(x,y+1) for i in t[k][:3]}); q_=w[idx]; G.append([*(q_.min(0)-1),f0+x,*(q_.max(0)+1),f0+y])
    while len(G)>200:                                                     # most groups in the original files: 202
        def cost(a,b):
            if b[7]-a[3]+1>GMAX: return 1e18
            l=[min(a[i],b[i]) for i in(0,1,2)]; h=[max(a[i],b[i]) for i in(4,5,6)]; ar=lambda l,h:(h[0]-l[0])*(h[1]-l[1]); return ar(l,h)-ar(a[:3],a[4:7])-ar(b[:3],b[4:7])
        k=min(range(len(G)-1),key=lambda k:cost(G[k],G[k+1])); a,b=G[k],G[k+1]; assert cost(a,b)<1e18
        G[k:k+2]=[[min(a[0],b[0]),min(a[1],b[1]),min(a[2],b[2]),a[3],max(a[4],b[4]),max(a[5],b[5]),max(a[6],b[6]),b[7]]]
    assert 6*len(V)<65536; return G,V,T
def pack(G,V,T): return b''.join(struct.pack('<3hH3hH',*[int(x) for x in g]) for g in G),b''.join(struct.pack('<3h',*[int(x) for x in v]) for v in V),b''.join(struct.pack('<3H2B',*t) for t in T)
def bounds(V):
    a=np.array(V)/128.; lo,hi=a.min(0),a.max(0); return lo,hi
Mt=lambda e:np.array(e[4]).reshape(4,4)[:,:3]
def rel(eo,eh):
    """object matrix seen from the host (host not turned)"""
    a,h=Mt(eo).copy(),Mt(eh); assert abs(h[:3]-np.eye(3)).max()<1e-3; a[3]-=h[3]; return a
E1={e[1]:e for e in ents(z) if e[0]=='B'}; E2={e[1]:e for e in ents(q) if e[0]=='B'}
HOST={2356:[(4863,1967),(6922,1891)],4368:[(3621,3507)],977:[(3078,981)],4016:[(5851,3916)]}     # PSP building: [(PS2 model, PS2 building)]
if __name__=='__main__':
    import verzet; REPL=verzet.REPL
    C=[c for c in chunks(P) if c[0]==b'2loc']; img=I0+bytes(-len(I0)%2048); W=[]; done=collections.Counter()
    for zone,(_,s,fe,de) in enumerate(C):                                  # a ground piece sits in every zone block it touches
        E={}
        for k in range(3000):
            m,o=struct.unpack_from('<2I',I0,s+0x20+8*k)
            if m==0xffffffff: break
            E[m]=o
        if not any(E1[eh][2] in E for eh in (*HOST,*REPL)): continue
        ch=bytearray(I0[s:s+fe]); h=struct.unpack_from('<6I',ch,0); rel_=ch[h[4]:h[4]+4*h[5]]; body=ch[:h[3]]; rs=struct.unpack('<%dI'%h[5],rel_)
        for eh,L in HOST.items():
            if E1[eh][2] not in E: continue
            o=E[E1[eh][2]]; base=pspcol(ch,o,0); G,V,T=merge(base[:3],[(m,rel(E2[e],E1[eh])) for m,e in L]); assert [minfo(q,m)['h'] for m,e in L]==[minfo(q,E2[e][2])['h'] for m,e in L]
            g,v,t=pack(G,V,T); at=[]
            for y in(g,v,t): body+=bytes(-len(body)%16); at.append(len(body)); body+=y
            f=list(struct.unpack_from('<12f',body,o)); lo,hi=bounds(V); lo=np.minimum(lo,f[4:7]); hi=np.maximum(hi,f[8:11]); c0=np.array(f[:3]); r=max(f[3],float(np.linalg.norm(np.array(V)/128.-c0,axis=1).max()))
            struct.pack_into('<4f',body,o,*f[:3],r); struct.pack_into('<3f',body,o+0x10,*lo); struct.pack_into('<3f',body,o+0x20,*hi)
            cn=base[3]; struct.pack_into('<4H',body,o+0x30,cn[0],len(T),cn[2],len(G)|cn[3]&0xff00); struct.pack_into('<3I',body,o+0x44,*at)
            assert all(o+k in rs for k in(0x44,0x48,0x4c)); done[eh]+=1; print('zone',zone,'gebouw',eh,'model',E1[eh][2],'driehoeken',cn[1],'->',len(T),'groepen',cn[3]&255,'->',len(G))
        for eh,(m,e2) in REPL.items():                                      # whole collision from the PS2, in its own place
            if E1[eh][2] not in E: continue
            assert E2[e2][2]==m; o=E[E1[eh][2]]; base=pspcol(ch,o,0); G,V,T=merge(([],[],[]),[(m,np.vstack([np.eye(3),np.zeros(3)]))]); lit=collections.Counter(t[4] for t in base[2]).most_common(1)[0][0]; T=[(*t[:4],lit) for t in T]; g,v,t=pack(G,V,T)
            x=B[hz(q,m)]; c2=struct.unpack_from('<4H',S,x[2]+0x30); p2=struct.unpack_from('<6I',S,x[2]+0x38); bx=S[x[6]+p2[2]:x[6]+p2[2]+0x30*c2[0]]; at=[]; assert c2[2]==0 and (not c2[0] or o+0x40 in rs)
            for y in(bx,g,v,t): body+=bytes(-len(body)%16); at.append(len(body)); body+=y
            f=struct.unpack_from('<12f',S,x[2]); struct.pack_into('<4f',body,o,*f[:4]); struct.pack_into('<3f',body,o+0x10,*f[4:7]); struct.pack_into('<3f',body,o+0x20,*f[8:11])
            struct.pack_into('<4H',body,o+0x30,c2[0],len(T),0,len(G)|base[3][3]&0xff00); struct.pack_into('<3I',body,o+0x44,*at[1:]); assert all(o+k in rs for k in(0x44,0x48,0x4c))
            if c2[0]: struct.pack_into('<I',body,o+0x40,at[0])
            done[eh]+=1; print('zone',zone,'vervangen gebouw',eh,'dozen',base[3][0],'->',c2[0],'driehoeken',base[3][1],'->',len(T))
        body+=bytes(-len(body)%16); struct.pack_into('<4I',body,8,len(body)+len(rel_),len(body),len(body),h[5]); n=bytes(body)+bytes(rel_); n+=bytes(-len(n)%2048); of=len(img)//2048; img+=n
        at=[x for x in range(0x50b880,0x50b880+20*16,20) if struct.unpack_from('<2I',z,x)==(s//2048,(fe+2047)//2048)]; assert len(at)==1; W+=[(at[0],of),(at[0]+4,len(n)//2048)]; print('  blok',fe>>10,'->',len(n)>>10,'KB')
    assert set(done)==set(HOST)|set(REPL)
    import carpack; img=bytearray(img); carpack.bikes(img); carpack.glans(img); import plaatjes; plaatjes.run(img); import trans; trans.cars(img,W); import lui38; lui38.run(img,W); import krimp; img=krimp.run(img,W); open('/home/claude/v36/GTA3PSP.IMG','wb').write(img)
    # moved heap
    f32=lambda v:struct.unpack('<I',struct.pack('<f',v))[0]; X=0x120740
    for k,v in enumerate(E2[1933][4]):
        if k%4!=3: W.append((X+0x60*2381+4*k,f32(v)))
    # rocks
    ID=1; assert not struct.unpack_from('<I',z,0x310470+4*ID)[0]; er=E2[2611]
    for k,v in enumerate(er[4]):
        if k%4!=3: W.append((X+0x60*2788+4*k,f32(v)))
    o=X+0x60*2788+0x54; w=struct.unpack_from('<I',z,o)[0]; assert w>>16==653; W.append((o,(w&0xffff)|ID<<16))
    G,V,T=merge(([],[],[]),[(4240,np.vstack([np.eye(3),np.zeros(3)]))]); g,v,t=pack(G,V,T); t=t+bytes(-len(t)%4); v+=bytes(-len(v)%4); fs=struct.unpack_from('<12f',S,B[hz(q,4240)][2]); cn=B[hz(q,4240)][4]
    wd=lambda b:','.join('0x%x'%x for x in struct.unpack('<%dI'%(len(b)//4),b))
    mw,nn=verzet.words(0); W+=mw
    # extra cell for the rocks west of x=0: (-1,-22), list of overlapping buildings
    cell=0x2ee190+0x38*((-22+25)*50+(-1+30))+4; N0,NF,node=0xb9e98,0xb0074,34990; assert z[NF+node]&0x80; hd=struct.unpack_from('<I',z,cell)[0]; print('vak',hex(cell),hex(hd))
    PT=[(N0+12*node,X+0x60*2788)]+([(N0+12*node+8,hd),(hd+4,N0+12*node)] if hd else [])+[(cell,N0+12*node)]; fl=NF+node&~3; W.append((fl,struct.unpack_from('<I',z,fl)[0]&~(0x80<<8*((NF+node)&3))))
    W.append((N0+12*node+4,0)); Hd={cell:N0+12*node}; Fl={fl:W[-2][1]}
    for i,((cx,cy),b_) in enumerate(nn):                                   # moved pieces in the list of the map square they now touch
        nd=node-1-i; ce=0x2ee190+0x38*((cy+25)*50+cx+30)+4; assert z[NF+nd]&0x80; na=N0+12*nd; h_=Hd.get(ce,struct.unpack_from('<I',z,ce)[0]); PT+=[(na,X+0x60*b_)]+([(na+8,h_),(h_+4,na)] if h_ else [])+[(ce,na)]; W.append((na+4,0)); Hd[ce]=na
        fl=NF+nd&~3; Fl[fl]=Fl.get(fl,struct.unpack_from('<I',z,fl)[0])&~(0x80<<8*((NF+nd)&3)); W.append((fl,Fl[fl]))
    print('verzet',len(mw),'woorden, vakregels',nn)
    dist=minfo(q,4240)['dist']
    open('/home/claude/v33/gen34.h','w').write('static const u32 y_w34[]={%s,0,0};\nstatic const u32 y_p34[]={%s,0,0};\nstatic const u32 y_rv[]={%s};\nstatic const u32 y_rt[]={%s};\nstatic const u32 y_rg[] __attribute__((aligned(16)))={%s};\nstatic const u32 y_rh[]={%s};\n#define ROCK_ID %d\n#define ROCK_SRC 0x%x\n#define ROCK_TAB 0x%x\n#define ROCK_DIST 0x%x\n'%(','.join('0x%x,0x%x'%w for w in W),','.join('0x%x,0x%x'%w for w in PT),wd(v),wd(t),wd(g),wd(struct.pack('<12f4H',*fs[:7],0,*fs[8:11],0,0,len(T),0,len(G)|cn[3]&0xff00)),ID,minfo(z,653)['p'],0x310470+4*ID,f32(dist)))
    print(len(W),'woorden',PT)
