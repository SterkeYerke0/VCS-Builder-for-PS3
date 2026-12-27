"""General register usage (GPR/FPR/fcc) + interprocedural liveness for them."""
from flow import *
GP=lambda r:1<<r; FP=lambda r:1<<(32+r); FCC=1<<64; HILO=1<<65
STDUSE=sum(GP(r) for r in range(4,12))|sum(FP(r) for r in range(12,20))|GP(28)|GP(29)
CSAVED=sum(GP(r) for r in (16,17,18,19,20,21,22,23,28,29,30,31))|sum(FP(r) for r in range(20,32))
CKILL=sum(GP(r) for r in (1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,25,31))|sum(FP(r) for r in range(20))|FCC|HILO
STDRET=CSAVED|GP(2)|GP(3)|FP(0)|FP(1)
def rud(w):
    """(use,def) for a non-VFPU instruction (VFPU ones: only their GPR side). r0 excluded."""
    o=w>>26; rs,rt,rd=(w>>21)&31,(w>>16)&31,(w>>11)&31; f=w&0x3f; sa=(w>>6)&31
    u=d=0
    if w==0: return 0,0
    if o==0:
        if f in(0,2,3): u,d=GP(rt),GP(rd)
        elif f in(4,6,7): u,d=GP(rs)|GP(rt),GP(rd)
        elif f==8: u=GP(rs)
        elif f==9: u,d=GP(rs),GP(rd)
        elif f in(0xa,0xb): u,d=GP(rs)|GP(rt)|GP(rd),GP(rd)
        elif f in(0xc,0xd,0xf): pass
        elif f in(0x10,0x12): u,d=HILO,GP(rd)
        elif f in(0x11,0x13): u,d=GP(rs)|HILO,HILO
        elif f in(0x16,0x17): u,d=GP(rs),GP(rd)
        elif f in(0x18,0x19,0x1a,0x1b): u,d=GP(rs)|GP(rt),HILO
        elif f in(0x1c,0x1d,0x2e,0x2f): u,d=GP(rs)|GP(rt)|HILO,HILO
        elif 0x20<=f<=0x2d: u,d=GP(rs)|GP(rt),GP(rd)
        else: raise NotImplementedError('spec %08x'%w)
    elif o==1: u=GP(rs); d=GP(31) if rt&0x10 else 0
    elif o==2: pass
    elif o==3: d=GP(31)
    elif o in(4,5,20,21): u=GP(rs)|GP(rt)
    elif o in(6,7,22,23): u=GP(rs)
    elif 8<=o<=0xf: u,d=GP(rs),GP(rt)
    elif o==0x11:
        s=rs
        if s==0: u,d=FP(rd),GP(rt)
        elif s==4: u,d=GP(rt),FP(rd)
        elif s==2: d=GP(rt)
        elif s==6: u=GP(rt)
        elif s==8: u=FCC
        elif s in(16,20):
            if f>=0x30: u,d=FP(rd)|FP(rt),FCC
            elif f<4 : u,d=FP(rd)|FP(rt),FP(sa)
            else: u,d=FP(rd),FP(sa)
        else: raise NotImplementedError('cop1 %08x'%w)
    elif o in(0x20,0x21,0x23,0x24,0x25,0x30): u,d=GP(rs),GP(rt)
    elif o in(0x22,0x26): u,d=GP(rs)|GP(rt),GP(rt)
    elif o in(0x28,0x29,0x2a,0x2b,0x2e): u=GP(rs)|GP(rt)
    elif o==0x38: u,d=GP(rs)|GP(rt),GP(rt)
    elif o==0x2f: u=GP(rs)
    elif o==0x31: u,d=GP(rs),FP(rt)
    elif o==0x39: u=GP(rs)|FP(rt)
    elif o==0x1f:
        if f==0: u,d=GP(rs),GP(rt)
        elif f==4: u,d=GP(rs)|GP(rt),GP(rt)
        elif f==0x20: u,d=GP(rt),GP(rd)
        else: raise NotImplementedError('spec3 %08x'%w)
    elif o in(0x32,0x36,0x35,0x3a,0x3e,0x3d): u=GP(rs)
    elif o==0x12:
        if rs==3: d=GP(rt)
        if rs==7: u=GP(rt)
    elif isv(w): pass
    else: raise NotImplementedError('op %08x'%w)
    return u&~1,d&~1
class GFlow:
    def __init__(s,P,FL):
        s.P=P; s.FL=FL; s.UE=collections.defaultdict(int); s.MD=collections.defaultdict(int); s.MU=collections.defaultdict(int); s.LO=collections.defaultdict(int)
        s.bad=set(); s.gk={}
        for e,B in FL.B.items():
            G={}
            for l,b in B.items():
                # block summary as event list with coalescing
                L=[]; 
                for a in b['ins']:
                    w=P.w(a); c=cinfo(a,w)
                    if c and c[0]in('jal','bal'): L.append((0,0,c[1],a)); continue
                    if c and c[0]=='jalr': u,d=rud(w); L.append((u|STDUSE,CKILL,None,a)); continue
                    if c and c[0]=='j' and b['kind']=='tail': L.append((0,0,c[1],a)); continue
                    try: u,d=rud(w)
                    except NotImplementedError as x: s.bad.add(e); u=d=0
                    if u|d: L.append((u,d,None,a))
                if b['kind']=='fall' and P.F[e].fall: L.append((0,0,P.F[e].fall,-1))
                G[l]=L
            s.gk[e]=G
        s.callers=collections.defaultdict(set)
        for e,G in s.gk.items():
            for L in G.values():
                for u,d,c,a in L:
                    if c is not None: s.callers[c].add(e)
        s.strict=False; s.up(); s.down(); s.UE2=dict(s.UE); s.strict=True; s.up()
    def ret(s,e): return s.LO[e]
    strict=True
    def step(s,ev,lv):
        u,d,c,a=ev
        if not s.strict and c is None and d==CKILL: u&=~STDUSE
        if c is not None:
            if c not in s.gk or c>=0x36e000 and c<CAVE: return (lv&~CKILL)|(STDUSE if s.strict else 0)
            return (lv&~(s.MU[c]|GP(31)))|s.UE[c]
        return (lv&~d)|u
    def live(s,e,out,rec=None):
        B=s.FL.B[e]; G=s.gk[e]; IN=dict.fromkeys(B,0); ch=True
        order=sorted(B,key=lambda x:-(x if isinstance(x,int) else x[1]))
        def lo(l):
            b=B[l]; lv=out if b['kind'] in('exit','tail','fall') else 0
            for t in b['succ']: lv|=IN.get(t,0)
            return lv
        while ch:
            ch=False
            for l in order:
                lv=lo(l)
                for ev in reversed(G[l]): lv=s.step(ev,lv)
                if lv!=IN[l]: IN[l]=lv; ch=True
        if rec is not None:
            for l in B:
                lv=lo(l)
                for ev in reversed(G[l]):
                    if ev[2] is not None: rec.append((ev[2],lv))
                    lv=s.step(ev,lv)
        return IN
    def up(s):
        wl=set(s.gk); it=0
        while wl:
            e=wl.pop(); it+=1
            if it>600000: print('gup'); break
            G=s.gk[e]; B=s.FL.B[e]; md=0
            for L in G.values():
                for u,d,c,a in L: md|=d if c is None else (s.MD[c] if c in s.gk else CKILL)
            full=(1<<66)-1; OUT=dict.fromkeys(B,full); pred=collections.defaultdict(list)
            for l,b in B.items():
                for t in b['succ']: pred[t].append(l)
            dd={}
            for l,L in G.items():
                m=0
                for u,d,c,a in L: m|=d if c is None else (s.MU[c] if c in s.gk else CKILL)
                dd[l]=m
            ch=True
            while ch:
                ch=False
                for l in B:
                    v=0 if l==e else full
                    if l!=e:
                        for p in pred[l]: v&=OUT[p]
                    n=v|dd[l]
                    if n!=OUT[l]: OUT[l]=n; ch=True
            ex=full
            for l,b in B.items():
                if b['kind'] in('exit','tail','fall'): ex&=OUT[l]
            if ex==full: ex=0
            # a register saved and restored is not "defined": MU only for caller-saved regs unless hand written; keep kill to CKILL
            ex&=CKILL
            ue=s.live(e,0)[e]
            new=(ue,md,ex)
            if new!=(s.UE[e],s.MD[e],s.MU[e]):
                s.UE[e],s.MD[e],s.MU[e]=ue,md|s.MD[e],ex; wl|=s.callers[e]
    def down(s):
        for e in s.gk:
            s.LO[e]=CSAVED
            if e in s.P.taken or not s.callers[e]: s.LO[e]=STDRET
        wl=set(s.gk); it=0
        while wl:
            e=wl.pop(); it+=1
            if it>600000: print('gdown'); break
            rec=[]; s.live(e,s.LO[e],rec)
            for c,lv in rec:
                n=s.LO[c]|lv
                if n!=s.LO[c]:
                    s.LO[c]=n
                    if c in s.gk: wl.add(c)
def gn(m):
    G='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
    return ' '.join([G[i] for i in range(32) if m>>i&1]+['f%d'%i for i in range(32) if m>>(32+i)&1]+(['fcc'] if m&FCC else []))
