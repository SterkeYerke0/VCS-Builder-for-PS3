"""carpack.py : PS2 shapes for vehicles. Wintergreen and police bike: higher windscreen (same strips, vertices moved in place). Blista: two rear parts with the stripes (rebuilt)."""
from car3 import *
from wpack import splice
def newblock(a,p,q_):
    k,g=p[:2]; h=q_[1]; U,N_,Q=q_[3:6]; ns=h['ns']; assert ns==g['ns']; H=bytearray(a[k:k+g['of']]); o=0
    for j in range(ns): struct.pack_into('<IHH',H,0x48+0x30*j,o*12,h['M'][j]['nt'],h['M'][j]['mt']); struct.pack_into('<4f',H,0x48+0x30*j+0x14,*h['M'][j]['sph']); o+=h['M'][j]['nt']+2
    assert o==len(Q)
    S=np.rint((Q-np.array(g['po']))/np.array(g['sc'])*32768); assert abs(S).max()<32768
    import rec; rec.scale(12,np.rint((Q-np.array(h['po']))/np.array(h['sc'])*32768),h['sc'],h['po'],0.,g['sc'],g['po'])
    v=np.zeros((len(Q),12),np.uint8); v[:,:2]=U; v[:,2:5]=N_.astype('i1').view(np.uint8); v[:,6:12]=np.frombuffer(S.astype('<i2').tobytes(),np.uint8).reshape(-1,6)
    r=bytes(H)+v.tobytes(); r=bytearray(r); struct.pack_into('<I',r,0,g['of']+len(v)*12); struct.pack_into('<4f',r,0x10,*h['sph']); struct.pack_into('<I',r,0x2c,len(Q)); return bytes(r)
def bikes(img):
    for i,want in((191,(0xcb20,0x1d80)),(192,(0x270,0xeb0))):
        a,c,A,B=parts(i); s=e1(i)[0]*2048; assert img[s:s+len(a)]==a; n=0
        for x,y,sc_,d in pair(A,B):
            p,q_=A[x],B[y]
            if p[0] not in want: continue
            assert sc_==0; e=np.linalg.norm(p[5]-q_[5],axis=1); k,g=p[:2]
            for t in np.where(e>.002)[0]:
                S=np.rint((q_[5][t]-np.array(g['po']))/np.array(g['sc'])*32768); assert abs(S).max()<32768,S; at=s+k+g['of']+12*int(t); struct.pack_into('<3h',img,at+6,*S.astype(int).tolist()); img[at+2:at+5]=q_[4][t].astype('i1').tobytes(); n+=1
            struct.pack_into('<4f',img,s+k+0x10,*q_[1]['sph'])
            for j,m in enumerate(q_[1]['M']): struct.pack_into('<4f',img,s+k+0x48+0x30*j+0x14,*m['sph'])
        print(VN[i-1],'punten verplaatst',n)
def glans(img):
    """strength of the reflection where the PS2 has another value: hovercraft and seaplane"""
    from clump import Clump
    for nm,old,new in(('HOVER',.15,.3),('SKIMMER',.8,.2)):
        i=[k for k,v in VN.items() if v==nm][0]+1; b=bytes(ch(P,e1(i))); s=e1(i)[0]*2048; x=Clump(b,'psp'); D=set()
        assert bytes(img[s:s+len(b)])==b
        for a in x.at:
            for m in x.mats(x.w(a+0x14)):
                if m+0xc in x.rel and abs(struct.unpack_from('<f',b,x.w(m+0xc)+8)[0]-old)<1e-4: D.add(x.w(m+0xc)+8)
        assert D
        for p in D: struct.pack_into('<f',img,s+p,new)
        print(nm,'glans',old,'->',new,len(D),'materialen')
def blista(img):
    i=178; a,c,A,B=parts(i); s=e1(i)[0]*2048; assert img[s:s+len(a)]==a; h=struct.unpack_from('<6I',a,0); rel=list(struct.unpack_from('<%dI'%h[5],a,h[4])); E=[]
    for x,y,sc_,d in pair(A,B):
        if sc_: p,q_=A[x],B[y]; E.append((p[0],p[1]['sz'],newblock(a,p,q_)))
    assert len(E)==2; E=[(k,l,x+bytes((l-len(x))%16)) for k,l,x in E]     # everything behind a block keeps its alignment
    n,R,f=splice(a,E,rel); sh=len(n)-len(a); assert sh%16==0 and min(e[0] for e in E)>0x100
    struct.pack_into('<4I',n,8,h[2]+sh,h[3]+sh,h[4]+sh,h[5]); struct.pack_into('<I',n,24,struct.unpack_from('<I',a,24)[0]+sh); struct.pack_into('<%dI'%len(R),n,h[4]+sh,*R); n=bytes(n)
    img+=bytes(-len(img)%2048); of=len(img)//2048; img+=n+bytes(-len(n)%2048); at=B1+20*i; print('BLISTA',len(a),'->',len(n)); return [(at,of),(at+4,(len(n)+2047)//2048)]
B1=0x4e29bc
