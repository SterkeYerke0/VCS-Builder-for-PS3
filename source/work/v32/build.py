"""Place translated functions and write a new EBOOT."""
from link import *
NEWCAVE=0x68b000
USECLIP=True; SPLIT=True
def seg(va): return (1,va-SEG1) if va>=SEG1 else (0,va)
HAND={0x5e5e8:'run_ops',0x6189c:'get_params',0xb026c:'e_vert_line',0xafcec:'e_proc_line',0xaf800:'test_line',0xac8ac:'e_near_tris',0x2e9ec8:'scale_uv',0x232418:'clr_list',0x2b5a5c:'fix_text',0x204f00:'clip_one',0x2a5b20:'e_sprite',0x15c2c8:'find_veh',0x184080:'get_key'}
WRAP={0x238c80:'fx_pre'}      # called instead of the translated routine, which they may still call
class Out:
    def __init__(o,c,ems,test=False,extra=None):
        import cc; cc.seen.clear()
        ems={e:m for e,m in ems.items() if e not in HAND}; o.obj=cc.comp()
        """ems: {e: Emit}. test=True keeps the originals (only the cave gets the new code)."""
        o.c=c; im=c.im; o.img={}; o.newrel=[]; o.drop=set(); o.at={}; o.stub=[]
        o.used=NEWCAVE+0x800
        im2=bytearray(im.d); o.words={}      # va->word
        free=[]
        if not test:
            covered=collections.defaultdict(set)
            for e in list(ems)+list(HAND):
                f=c.P.F[e]
                for a in f.ins:
                    if a>=TEXT_END: continue
                    covered[a].add(e)
            # words used by functions that are not translated stay
            keep=set()
            for e,f in c.P.F.items():
                if e not in ems and e not in HAND: keep|=f.ins
            ok=sorted(a for a in covered if a not in keep)
            for a in ok:
                if a in ems or a in HAND: continue
                if free and free[-1][1]==a: free[-1][1]=a+4
                else: free.append([a,a+4])
            # first two words of each entry are the stub
            F2=[]
            for lo,hi in free:
                if lo-4 in ems or lo-4 in HAND: lo+=4
                if hi-lo>=64: F2.append([lo,hi])
            o.free=F2
        else: o.free=[]
        # compiled routines: each function into the smallest hole that takes it
        o.hand={}
        for n,a in sorted(o.obj[2].items(),key=lambda x:-o.obj[3][x[0]]):
            sz=(o.obj[3][n]+3)&~3; best_=None
            for h in o.free:
                if h[1]-h[0]>=sz and (best_ is None or h[1]-h[0]<best_[1]-best_[0]): best_=h
            if best_: o.hand[n]=best_[0]; best_[0]+=sz
            else: o.hand[n]=o.used; o.used+=sz
        for e,n in HAND.items():
            if n: o.at[e]=o.hand[n]
        # placement: biggest first into the smallest hole that fits, else in pieces over nearby holes, else the extension
        o.pos={}
        def cuts(m):
            """indices where a routine may be cut for free (after an unconditional jump and its delay slot) / at all"""
            free=set(); ok=set()
            for i in range(1,len(m.L)):
                p=cinfo(0,m.L[i-1].w)
                if p: continue                       # never between a jump and its delay slot
                ok.add(i)
                if i>=2:
                    w=m.L[i-2].w; q=cinfo(0,w)
                    if q and (q[0]in('jr','j') or q[0]=='b'): free.add(i)
            return free,ok
        def pieces(m,H):
            """H: holes in address order of use; returns [(hole,i0,i1,jump?)] or None"""
            free,ok=cuts(m); n=len(m.L); i=0; R=[]
            for h in H:
                room=(h[1]-h[0])//4
                if n-i<=room: R.append((h,i,n,False)); return R
                if room<16: continue
                j=max((k for k in free if i<k<=i+room),default=0)
                if j and j-i>=room*0.6: R.append((h,i,j,False)); i=j; continue
                k=i+room-2
                while k>i and k not in ok: k-=1
                if k-i<12: continue
                R.append((h,i,k,True)); i=k
            return None
        for e,m in sorted(ems.items(),key=lambda x:-x[1].size()):
            sz=m.size(); best=None; n=len(m.L)
            for h in o.free:
                if h[1]-h[0]>=sz and (best is None or h[1]-h[0]<best[1]-best[0]): best=h
            if best: o.at[e]=best[0]; o.pos[e]=[(best[0],0,n)]; best[0]+=sz; continue
            sel=None
            if SPLIT and o.free:
                O=sorted(o.free,key=lambda h:h[0])
                for a in range(len(O)):
                    W=[h for h in O[a:] if h[1]<=O[a][0]+120000 and h[1]-h[0]>=64]
                    if sum(h[1]-h[0] for h in W)<sz: continue
                    W.sort(key=lambda h:h[0]-h[1])
                    R=pieces(m,W)
                    if R:
                        waste=sum((h[1]-h[0])-4*(j-i+(2 if jp else 0)) for h,i,j,jp in R)
                        c_=(len(R)*200+waste)
                        if sel is None or c_<sel[0]: sel=(c_,R)
            if sel:
                R=sel[1]; o.at[e]=R[0][0][0]; o.pos[e]=[]
                st=[h[0] for h,_,_,_ in R]
                for q,(h,i,j,jp) in enumerate(R):
                    o.pos[e].append((st[q],i,j)); h[0]+=4*(j-i)
                    if jp:
                        a=st[q]+4*(j-i); off=(st[q+1]-(a+4))>>2; assert -0x8000<=off<0x8000
                        o.words[a]=0x10000000|(off&0xffff); o.words[a+4]=0; h[0]+=8
                continue
            o.at[e]=o.used; o.pos[e]=[(o.used,0,n)]; o.used+=sz
        o.free=[h for h in o.free if h[1]>h[0]]
        o.used=(o.used+15)&~15
        o.real=dict(o.at)
        if not test:
            for e,n in WRAP.items(): o.at[e]=o.hand[n]
        import coef
        for i,x in enumerate(coef.CS+coef.CA): o.words[CTAB+4*i]=struct.unpack('<I',struct.pack('<f',x))[0]
        # the clip routine takes its planes in VFPU registers / on the stack
        o.clip=o.used
        L=[]; h=NEWCAVE; hi=(h+0x8000)>>16; lo=h&0xffff
        def I(op,rs,rt,imm): return (op<<26)|(rs<<21)|(rt<<16)|(imm&0xffff)
        L.append((I(0xf,0,24,hi),(5,0))); L.append((I(9,24,24,lo),(6,0)))
        if test:
            for r in range(4): L.append((0xd8000000|(24<<21)|(((4<<2)|0x20|r)&31)<<16|(4*(16+32*r))|1,None))   # lv.q R40r
            for r in range(4): L.append((0xd8000000|(24<<21)|((6<<2)|r)<<16|(4*(24+32*r))|1,None))   # lv.q R60r (for 204f00)
            for r in range(4): 
                v=(7<<2)|3|(r<<5); L.append(((0x32<<26)|(24<<21)|((v&31)<<16)|(4*(31+32*r))|(v>>5),None))        # lv.s S73r
            L.append(((2<<26)|(0x689530>>2),(4,0))); L.append((0,None))
        else:
            for q,b in enumerate((31,16,17,18,19)):
                for r in range(4): L.append((I(0x31,24,0,4*(b+32*r)),None)); L.append((I(0x39,29,0,0x60+16*q+4*r),None))
            L.append(((2<<26)|(0x6895cc>>2),(4,0))); L.append((0,None))
            o.words[0x6895b8]=(2<<26)|(o.clip>>2); o.newrel.append((None,0x6895b8,4,0))
            for a in range(0x6895bc,0x6895cc,4): o.words[a]=0
        for w,r in L:
            o.words[o.used]=w
            if r: o.newrel.append((None,o.used,r[0],r[1]))
            o.used+=4
        o.used=(o.used+15)&~15
        if USECLIP:
            import clip
            o.cdata=o.used; o.words[o.cdata+clip.DATA-4]=0; o.used+=clip.DATA
            w,rl=clip.make(o.used,o.cdata,o.hand['clip_tri'],legacy=o.clip if test else 0x689530,flush=o.hand['strip_out'],end=o.hand['clip_end'])
            o.newclip=o.used
            for i,x in enumerate(w):
                o.words[o.used+4*i]=x
                if i in rl: o.newrel.append((None,o.used+4*i,rl[i],0))
            o.used+=(4*len(w)+15)&~15; o.at[0x689530]=o.newclip
        else: o.at[0x689530]=o.clip if test else 0x689530
        own=[]
        if not test:
            for a in list(covered):
                if a in keep: continue
                for k in im.relat.get(a,()): o.drop.add(k)
        # jump tables get their own copies in the extension
        for e,m in ems.items():
            lab={}; ad=[0]*len(m.L)
            for b0,i,j in o.pos[e]:
                for k in range(i,j): ad[k]=b0+4*(k-i)
            for i,it in enumerate(m.L):
                for l in it.lab: lab[l]=ad[i]
            assert not m.end,(hex(e),m.end)
            tbl={}
            for jr in m.tabs:
                ws,tg=c.P.tab[jr]; h,l=c.thilo[jr]; T0=o.used; o.used+=4*len(tg)
                for i,x in enumerate(tg): o.words[T0+4*i]=lab[x]; o.newrel.append((None,T0+4*i,2,0))
                tbl[h]=(T0+0x8000)>>16; tbl[l]=T0&0xffff
            for i,it in enumerate(m.L):
                va=ad[i]; w=it.w
                if it.src in tbl: w=(w&0xffff0000)|tbl[it.src]
                if it.bt is not None:
                    off=(lab[it.bt]-(va+4))>>2; assert -0x8000<=off<0x8000; w=(w&0xffff0000)|(off&0xffff)
                if it.call is not None: w=(w&0xfc000000)|(o.at.get(it.call,it.call)>>2)
                o.words[va]=w
                for r in it.rel or (): o.newrel.append((r[2],va,r[0],r[1]))
        o.used=(o.used+15)&~15
        W_,rl_=cc.linkf(o.obj,o.hand,o.at,o.real)
        for a,w in W_.items(): o.words[a]=w
        o.newrel+=[(None,a,t_,0) for a,t_ in rl_]
        if not test:
            for a in range(0,TEXT_END,4):
                w=c.P.W[a>>2]
                if w>>26==3 and ((w&0x3ffffff)<<2) in o.at and a not in o.words and not(a in covered and a not in keep): o.words[a]=(3<<26)|(o.at[(w&0x3ffffff)<<2]>>2)
            for a,w in c.P.cave.items():
                if w>>26==3 and ((w&0x3ffffff)<<2) in o.at and a not in o.words: o.words[a]=(3<<26)|(o.at[(w&0x3ffffff)<<2]>>2)
            for e in list(ems)+[e for e in HAND if HAND[e]]:
                o.words[e]=(2<<26)|(o.at[e]>>2); o.words[e+4]=0; o.newrel.append((None,e,4,0))
            for lo,hi in o.free:
                for a in range(lo,hi,4): o.words.setdefault(a,0)
        # two helpers derived addresses from their caller's return address; callers may have moved
        def FX(a,w,old,r=None):
            assert o.c.im.w(a)==old,(hex(a),hex(o.c.im.w(a))); o.words[a]=w
            if r: o.newrel.append((None,a,r,0))
        FX(0x688e24,0,0x3c19fffd); FX(0x688e28,0,0x37391bfc); FX(0x688e2c,0,0x033fc821); FX(0x688e30,(3<<26)|(0x15c2c8>>2),0x0320f809,4)
        FX(0x688e98,0x3c0e0069,0x3c0e0053,5); FX(0x688e9c,0x25cea000,0x35ce5d4c,6); FX(0x688ea0,0,0x01df7021)
        if extra: extra(o)
    def write(o,fn):
        im=o.c.im; d=bytearray(im.d)
        for a,w in o.c.patch.items(): struct.pack_into('<I',d,OFF+a,w)
        X=((o.used+0xf)&~0xf)-CAVE_END; assert X>=0
        for va,w in o.words.items():
            if va<CAVE_END: struct.pack_into('<I',d,OFF+va,w)
        ext=bytearray(X)
        for va,w in o.words.items():
            if va>=CAVE_END: struct.pack_into('<I',ext,va-CAVE_END,w)
        cut=OFF+CAVE_END
        # relocation table (.rel.text) rebuilt
        sh=[list(struct.unpack_from('<10I',d,im.shoff+40*i)) for i in range(im.shnum)]
        rt=[i for i in range(im.shnum) if sh[i][1]==0x700000a0 and sh[i][4]==cut]; rt=rt[0]; assert sh[rt][4]==cut
        n0=sh[rt][5]//8
        idx=[k for k,r in enumerate(im.rel) if cut<=r[0]<cut+sh[rt][5]]; assert len(idx)==n0
        assert all(k in set(idx) for k in o.drop)
        out=bytearray()
        for k in idx:
            if k in o.drop: continue
            out+=d[im.rel[k][0]:im.rel[k][0]+8]
        nr=sorted([r for r in o.newrel if r[0] is not None],key=lambda r:r[0])+[r for r in o.newrel if r[0] is None]
        for k,va,ty,as_ in nr:
            s,of=seg(va); out+=struct.pack('<II',of,ty|(s<<8)|(as_<<16))
        oldn=sh[rt][5]; dl=X+len(out)-oldn
        rest=d[cut+sh[rt][5]:]; nd=d[:cut]+ext+out+rest
        shoff2=im.shoff+(dl if im.shoff>=cut else 0)
        struct.pack_into('<I',nd,0x20,shoff2)
        for i in range(im.shnum):
            if i==rt: sh[i][4]+=X; sh[i][5]=len(out)
            elif sh[i][4]>=cut+oldn and sh[i][1]!=8: sh[i][4]+=dl
            struct.pack_into('<10I',nd,shoff2+40*i,*sh[i])
        ph=struct.unpack_from('<I',nd,0x1c)[0]+32
        fs,ms=struct.unpack_from('<II',nd,ph+16); assert fs==ms
        struct.pack_into('<II',nd,ph+16,fs+X,ms+X)
        open(fn,'wb').write(nd); o.ext=X; o.nrel=len(out)//8; return X
def abfile(c,ems,o,fn):
    with open(fn,'w') as f:
        if USECLIP: f.write('689530 %x 70ff0000 fff00000 0 0 0 0 0 0 0 0 68b000\n'%o.newclip)
        for e in list(HAND)+[e for e in ems if e not in HAND]:
            if e>=TEXT_END or e==0x204f00 and USECLIP or not o.at.get(e) or e==0x5e5e8: continue
            lo=c.G.LO[e]&(GP(2)|CSAVED if e in HAND else -1)&(~GP(2) if e==0xac8ac else -1); g=(lo&0xffffffff)&~(1<<31)&~1; fr=(lo>>32)&0xffffffff
            vi,vo=c.vin(e),c.vout(e); h=c.memhome.get(e,0)
            f.write('%x %x %x %x '%(e,o.at[e],g,fr)+' '.join('%x'%((vi>>(32*i))&0xffffffff) for i in range(4))+' '+' '.join('%x'%((vo>>(32*i))&0xffffffff) for i in range(4))+' %x\n'%h)
def score(c,m):
    """instructions per call on the measured frames, plus a little for size"""
    H=c.freq; e=m.t.e
    if H is None: return len(m.L)
    w=n=0.0; f=max(H[e>>2],1e-6); w=1.0
    for it in m.L:
        for l in it.lab:
            if isinstance(l,int): w=H[l>>2]/f
            elif l[0]=='L': w=H[(l[1]>>2)+1]/f
            elif l[0]=='V': w*=0.8
        n+=w
    return n+0.02*len(m.L)
def best(c,e):
    t=T(c,e); m=Emit(t.run())
    try:
        t2=T(c,e); t2.LAZY=False; m2=Emit(t2.run())
        if score(c,m2)<=score(c,m): m=m2; t=t2
    except Fail as x: pass
    if t.nspill:
        try:
            lz=t.LAZY; t=T(c,e); t.CS=True; t.LAZY=lz; m2=Emit(t.run())
            if score(c,m2)<score(c,m): m=m2
        except Fail as x: c.csfail[e]=str(x)
    return m
def translate(c,es,log=None):
    ems={}; bad={}
    for e in es:
        try: ems[e]=best(c,e)
        except Fail as x: bad[e]=str(x)
        except Exception as x: bad[e]='EXC '+repr(x)
    return ems,bad
def ranking(c):
    import numpy as np
    c.csfail={}; import freq
    c.D=D=freq.scenes(c.P); c.freq=np.maximum.reduce(list(D.values())); H=c.freq
    r=[]
    for e,f in c.P.F.items():
        v=sum(H[a//4] for a in f.ins if isv(c.P.w(a)))
        if v>0: r.append((v,e))
    return sorted(r,reverse=True),H
if __name__=='__main__':
    c=Ctx('/home/claude/v29/PSP_GAME/SYSDIR/EBOOT.BIN'); rk,H=ranking(c)
    import sel; base_,rest,g,mx=sel.run(False); es=base_+[e for e in rest if g[e]<=12*max(mx[e],1e-3)]
    while True:
        o=[e for e,x in closure(c,es) if e<TEXT_END and e not in es]
        if not o: break
        es+=o
    ems,bad=translate(c,es)
    print(len(ems),'translated',len(bad),'failed'); 
    for e,b in bad.items(): print('  %06x %s'%(e,b[:150]))
    for e,x in closure(c,ems): print('  OPEN %06x %s'%(e,x))
    o=Out(c,ems,test=True); X=o.write('EBOOT_ab.BIN'); print('ext',X,'clip data %x:%x'%(o.cdata,o.newclip))
    abfile(c,ems,o,'ab.txt')
