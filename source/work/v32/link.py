"""Context, linking and image writing."""
from emit import *
FAM={}   # callee -> family id
def fam(ids,*fs):
    for f in fs: FAM[f]=ids
fam(0,0x0ac8ac,0x0acbd0,0x0acd44,0x0acdd4,0x0ace34,0x0acee0,0x0acfa4)
fam(1,0x151444,0x1514a8,0x153500,0x156760,0x205cf4,0x2055fc,0x689530,0x157ba4,0x205b2c)
fam(2,0x16f764,0x184848,0x184ab8)
fam(3,0x157934,0x183df4)
REQ=[0x2055fc,0x184ab8,0x183df4,0x157934,0x157aa4,0x291acc]   # must always be translated
NOTRANS={0x1d718,0x1d6bc,0x26510,0x25f60,0x159d4,0x15a54,0x112f0}   # split/shared fragments, never hot: stay as they are
import flow
flow.KEEPW.update(FAM)
VF=0x68b000      # static homes, 512 bytes per family
PT=0x68b400
class Ctx:
    freq=None
    def __init__(c,src):
        c.im=Image(src); im=c.im; c.relovr={}; c.patch={}
        # 0x204f00: the clip planes in mesh space are computed once per mesh by the clip driver (PT), not once per polygon
        for a,w,r in((0x204f08,0x3c130000|((PT-0x80+0x8000)>>16),5),(0x204f14,0x26730000|((PT-0x80)&0xffff),6),(0x205084,0xda630000,None),(0x205088,0,None)):
            c.patch[a]=im.w(a); im.p(a,w)
            if r: c.relovr[a]=[(r,0,None)]
        # float * constant (2/pi, 0.01) went through the software double routines (about 500 instructions); one mul.s does it
        def seq(a,old,new):
            assert len(old)==len(new)
            for i,(x,y) in enumerate(zip(old,new)):
                b=a+4*i; assert im.w(b)==x or x is None,(hex(b),hex(im.w(b)))
                if im.w(b)!=y: c.patch[b]=im.w(b); im.p(b,y); c.relovr[b]=None
        J=lambda t:(3<<26)|(t>>2); K1,K2,K3=J(0x35db60),J(0x35dfd0),J(0x35e7f0)
        LK=(0x3c043f22,0x3484f983,0x44840000)          # lui/ori a0,2/pi ; mtc1 a0,f0
        LC=(0x3c043c23,0x3484d70a,0x44840000)          # 0.01
        seq(0x183d30,(K1,0xc60c0000,None,None,None,K2,None,None,K3,None),(0xc60c0000,)+LK+(0x46006002,0,0,0,0,0))
        seq(0x305f78,(K1,0,None,None,None,None,None,K2,None,None,K3,None),(0,0)+LC+(0x46006002,0,0,0,0,0,0))
        seq(0x305fac,(K1,0x4600d306,None,None,None,K2,None,None,K3,None),(0x4600d306,)+LC+(0x46006002,0,0,0,0,0))
        P0=Prog(im); base=[v for h,l,v in P0.hilo if l==0x618b4][0]
        c.P=P=Prog(im,{0x618d4:base}); c.xt={0x618d4:(0x618b0,0x618b4)}
        c.thilo={}
        for h,l,v in P.hilo:
            for k in(4,8):
                if l+k in P.tab and l+k not in c.xt and im.w(l)>>26==0x23: c.thilo[l+k]=(h,l)
        c.thilo.update(c.xt)
        c.FL=Flow(P)
        # only families have genuine VFPU inputs
        c.FL.MU[0x1605dc]=c.FL.MD[0x1605dc]
        c.FL.UEraw=dict(c.FL.UE); c.clean()
        # set-up routines whose results stay in the VFPU for functions reached another way
        P4=sum(1<<(m*4+k+32*r) for m in(4,5,6) for k in range(4) for r in range(4)); C7=sum(1<<(31+32*r) for r in range(4)); C03=sum(1<<(3+32*r) for r in range(4))
        for e in(0x157934,0x291acc,0x153500): c.FL.LO[e]|=(P4|C7|C03)&c.FL.MD[e]
        c.FL.down()
        c.G=GFlow(P,c.FL); c.relset=set(a for a in im.relat)
        c.done={}   # e -> Emit
        c.frag=c.fragments()
        c.memhome={}
        for e in c.FL.B:
            if c.vin(e) or c.vout(e): c.memhome[e]=VF
    def fragments(c):
        """routines that read callee-saved FPRs other than to save them"""
        F20=sum(FP(i) for i in range(20,32)); out=set()
        for e,B in c.FL.B.items():
            if not c.G.UE[e]&F20: continue
            IN={l:0 for l in B}; IN[e]=F20; wl=[e]; hit=0
            while wl:
                l=wl.pop(); v=IN[l]
                for a in B[l]['ins']:
                    try: u,d=rud(c.P.w(a))
                    except NotImplementedError: continue
                    if c.P.w(a)>>26==0x39 and (c.P.w(a)>>21)&31==29: u&=~F20
                    hit|=u&v&F20; v&=~d
                for t in B[l]['succ']:
                    if t in B and v&~IN[t]: IN[t]|=v; wl.append(t)
            if hit: out.add(e)
        return out
    def clean(c):
        FL=c.FL
        base={}
        sv=FL.UE; FL.UE=collections.defaultdict(int)
        for e in FAM:
            if e in FL.B: base[e]=FL.live(e,0)
        base[0x689530]=base.get(0x689530,0)
        # transitive only inside families
        for _ in range(6):
            for e in FAM:
                if e in FL.B: FL.UE[e]=FL.live(e,0)
        FL.LO=collections.defaultdict(int); FL.down()
        # inputs that only feed outputs
        for _ in range(12):
            ch=False
            for e in FAM:
                if e in FL.B:
                    n=FL.live(e,FL.LO[e]&FL.MD[e])
                    # pass-through of conditionally written outputs is not an input
                    n&=~(FL.LO[e]&FL.MD[e]&~FL.MU[e])|FL.live(e,0)
                    if n&~FL.UE[e]: FL.UE[e]|=n; ch=True
            if not ch: break
            FL.down()
        c.rounds=_
    def vin(c,e):
        if e in c.NOOUT: return 0
        return (c.FL.UE.get(e,0)|(c.FL.LO.get(e,0)&c.FL.MD.get(e,0)&~c.FL.MU.get(e,0)))&((1<<128)-1)
    NOOUT={0x1605dc,0x5b828,0x5c358,0x14f97c}      # block copy: only leaves garbage behind
    def vout(c,e): return 0 if e in c.NOOUT else c.FL.LO.get(e,0)&c.FL.MD.get(e,0)&((1<<128)-1)
    def vcall(c,tgt):
        if tgt is None: return 0,0
        return c.vin(tgt),c.vout(tgt)
    def exitlive(c,e): return c.G.LO[e]|CSAVED
    def rels(c,a): 
        if a in c.relovr: return c.relovr[a]
        L=c.im.relat.get(a)
        return [(c.im.rel[k][2],c.im.rel[k][4],k) for k in L] if L else None
    def home(c,x):
        """memory home for an interface, or None for the real VFPU registers"""
        return c.memhome.get(x[1])
def report(m): return dict(n=len(m.L),v=sum(1 for i in m.L if isv(i.w) or i.w==0xffff0000),spill=m.t.nspill,slots=m.t.slots,keep=m.t.keepn)
def closure(c,ems):
    """VFPU functions left alone that exchange registers with translated ones"""
    bad=[]
    for e,E in c.FL.ev.items():
        if e in ems or e in NOTRANS: continue
        d=0; cs=0
        for L in E.values():
            for a,u,df,cc in L:
                if cc is None: d|=u|df
                else: cs|=c.vin(cc)
        rec=[]; c.FL.live(e,c.vout(e),rec)
        for cc,a,lv in rec: cs|=c.vout(cc)&lv
        x=(c.vin(e)|c.vout(e)|cs)&d&((1<<128)-1)
        if x: bad.append((e,[r for r in range(128) if x>>r&1]))
    return bad
if __name__=='__main__':
    import sys,time,numpy as np,traceback
    c=Ctx('/home/claude/v29/PSP_GAME/SYSDIR/EBOOT.BIN')
    H=np.fromfile('/home/claude/runs/h_d29.bin','<u4')/2010+np.fromfile('/home/claude/runs/h_w29.bin','<u4')/780; H/=2
    dyn=[]
    for e,f in c.P.F.items():
        v=sum(H[a//4] for a in f.ins if isv(c.P.w(a)))
        if v>1: dyn.append((v,e))
    dyn.sort(reverse=True); tot=sum(v for v,e in dyn); print('total vfpu',tot,len(dyn))
    ok=0; fails=collections.Counter()
    for v,e in dyn[:200]:
        t0=time.time()
        try:
            m=Emit(T(c,e).run()); r=report(m); ok+=v
            print('%06x %6.0f  %4d -> %4d  %s  %.1fs'%(e,v,len(c.P.F[e].ins),r['n'],{k:r[k] for k in('v','spill','slots','keep')},time.time()-t0))
        except Fail as x: fails[str(x)[:40]]+=v; print('%06x %6.0f FAIL %s'%(e,v,x))
        except Exception as x: fails['EXC '+repr(x)[:60]]+=v; print('%06x %6.0f EXC %s'%(e,v,traceback.format_exc()[-300:]))
    print('covered',ok/tot); 
    for k,v in fails.most_common(): print('  %.0f %s'%(v,k))
