"""Interprocedural VFPU liveness."""
from prog import *
CCB=128
def vuse(w):
    """(uses,defs) bitmasks over 128 scalars + cc bits 128..133"""
    x=dec(w); op=x['op']; u=d=0
    if op in('vflush','vpfx'): return 0,0
    for r in x['s']+x['t']: u|=1<<r
    for r in x['d']: d|=1<<r
    if op=='vcmp': d|=(((1<<x['n'])-1)|0x30)<<CCB
    if op=='bv': u|=1<<(CCB+x['cc'])
    if op=='mfvc': u|=0x3f<<CCB
    if op=='mtvc': d|=0x3f<<CCB
    if op=='vcmov': u|=(((1<<x['n'])-1) if x['cc']==6 else 1<<x['cc'])<<CCB
    return u,d
def bbs(P,f):
    """basic blocks as lists of instruction addresses in *execution order* (delay slot placed before the branch effect); succ list.
    likely branches: delay slot belongs to the taken edge only -> separate pseudo block."""
    leaders={f.e}|f.lab
    for a in f.ins:
        c=cinfo(a,P.w(a))
        if c and c[0]!='jal' and c[0]!='jalr' and c[0]!='bal':
            leaders.add(a+8)
    leaders={l for l in leaders if l in f.ins}
    B={}; todo=sorted(leaders)
    for l in todo:
        a=l; ins=[]; succ=[]; kind='exit'
        while True:
            if a not in f.ins: kind='fall'; break
            c=cinfo(a,P.w(a))
            if c is None:
                ins.append(a); a+=4
                if a in leaders: succ=[a]; kind='seq'; break
                continue
            k,t,lk=c
            if k in('jal','jalr','bal'):
                ins.append(a+4); ins.append(a); a+=8
                if a in leaders: succ=[a]; kind='seq'; break
                if a not in f.ins: kind='fall'; break
                continue
            if lk:
                e=('L',a); B[e]=dict(ins=[a+4],succ=[t],kind='seq')
                ins.append(a); succ=[e,a+8]; kind='br'; break
            ins+= [a+4,a] if k!='b' else [a+4,a]
            if k=='br': succ=[t,a+8]; kind='br'
            elif k=='b' or (k=='j' and t in f.lab and t not in f.tail): succ=[t]; kind='seq'
            elif k=='j': succ=[]; kind='tail'; B_t=t
            elif k=='jr':
                if a in P.tab and t!=31: succ=list(dict.fromkeys(P.tab[a][1])); kind='table'
                else: succ=[]; kind='exit'
            break
        B[l]=dict(ins=ins,succ=succ,kind=kind)
    return B
KEEPW=set()
class Flow:
    def __init__(s,P):
        s.P=P; s.B={}; s.ud={}
        for e,f in P.F.items():
            if f.err and f.err.startswith('huge'): continue
            s.B[e]=bbs(P,f)
        s.lan={}
        s.UE=collections.defaultdict(int); s.MD=collections.defaultdict(int); s.MU=collections.defaultdict(int); s.LO=collections.defaultdict(int)
        # event lists: only VFPU instrs & calls
        s.ev={}
        for e,B in s.B.items():
            f=P.F[e]; E={}
            for l,b in B.items():
                L=[]
                for a in b['ins']:
                    w=P.w(a)
                    if isv(w):
                        try: u,d=vuse(w)
                        except NotImplementedError: f.err='undec %x'%a; continue
                        x=dec(w); la=lanes(x); pf=False
                        for k in(1,2):
                            q=P.w(a-4*k)
                            if q>>26==0x37 and not q>>25&1==1 or q>>26==0x37 and (q>>24)&3==1:
                                y=dec(q); pf=True; key='s' if y['which']==0 else 't'; L0=list(x[key]); R0=[]
                                for i in range(len(L0)):
                                    if y['data']>>(12+i)&1: continue
                                    R0.append(L0[(y['data']>>(2*i))&3])
                                x[key]=R0
                            else: break
                        if pf:
                            u=0
                            for r in x['s']+x['t']: u|=1<<r
                            if x['op']=='vcmov': u|=vuse(w)[0]>>128<<128
                        if la is not None and not pf: s.lan[a]=[(1<<r,sum(1<<q for q in set(q2))) for r,q2 in la]
                        if x['op']=='svq' and e not in KEEPW: u&=~(1<<x['s'][3])
                        if u|d: L.append((a,u,d,None))
                    else:
                        c=cinfo(a,w)
                        if c and c[0] in('jal','bal'): L.append((a,0,0,c[1]))
                        elif c and c[0]=='j' and b['kind']=='tail': L.append((a,0,0,c[1]))
                E[l]=L
                if b['kind']=='fall' and f.fall: L.append((f.fall,0,0,f.fall))
            s.ev[e]=E
        s.callers=collections.defaultdict(set)
        for e,E in s.ev.items():
            for L in E.values():
                for a,u,d,c in L:
                    if c is not None: s.callers[c].add(e)
        s.up(); s.down()
    def live(s,e,out,rec=None):
        B=s.B[e]; E=s.ev[e]; IN=dict.fromkeys(B,0); ch=True
        def tr(l,lv):
            for a,u,d,c in reversed(E[l]):
                if rec is not None and rec is not False and c is not None: rec.append((c,a,lv))
                if c is not None: lv=(lv&~s.MU[c])|s.UE[c]
                else:
                    la=s.lan.get(a)
                    if la is not None:
                        u=0
                        for r,q in la:
                            if lv&r: u|=q
                    lv=(lv&~d)|u
            return lv
        order=sorted(B,key=lambda x:-(x if isinstance(x,int) else x[1]))
        r0=rec; rec=None
        while ch:
            ch=False
            for l in order:
                b=B[l]; lv=out if b['kind'] in('exit','tail') or (b['kind']=='fall') else 0
                for t in b['succ']: lv|=IN.get(t,0)
                n=tr(l,lv)
                if n!=IN[l]: IN[l]=n; ch=True
        s.IN=IN
        if r0 is not None:
            rec=r0
            for l in B:
                b=B[l]; lv=out if b['kind'] in('exit','tail','fall') else 0
                for t in b['succ']: lv|=IN.get(t,0)
                for a,u,d,c in reversed(E[l]):
                    if c is not None: r0.append((c,a,lv)); lv=(lv&~s.MU[c])|s.UE[c]
                    else:
                        la=s.lan.get(a)
                        if la is not None:
                            u=0
                            for r,q in la:
                                if lv&r: u|=q
                        lv=(lv&~d)|u
        return IN[e]
    def up(s):
        wl=set(s.B); it=0
        intr={e for e in s.B if any(s.ev[e].values())}
        wl=set(intr)
        while wl:
            e=wl.pop(); it+=1
            if it>400000: print('no conv'); break
            md=0; E=s.ev[e]
            for L in E.values():
                for a,u,d,c in L: md|=d if c is None else s.MD[c]
            # must-def forward
            B=s.B[e]; full=(1<<134)-1; IN=dict.fromkeys(B,full); IN[e]=0; ch=True; ex=full
            pred=collections.defaultdict(list)
            for l,b in B.items():
                for t in b['succ']: pred[t].append(l)
            OUT={}
            def ftr(l):
                v=IN[l]
                for a,u,d,c in E[l]: v|=d if c is None else s.MU[c]
                return v
            for l in B: OUT[l]=ftr(l) if l==e else full
            while ch:
                ch=False
                for l in B:
                    if l!=e or pred[l]:
                        v=full if l!=e else 0
                        for p in pred[l]: v&=OUT[p]
                        IN[l]=v if l!=e else 0
                    n=ftr(l)
                    if n!=OUT[l]: OUT[l]=n; ch=True
            for l,b in B.items():
                if b['kind'] in('exit','tail','fall'): ex&=OUT[l]
            if ex==full: ex=0
            ue=s.live(e,0)
            new=(ue,md,ex)
            if new!=(s.UE[e],s.MD[e],s.MU[e]):
                # monotone merge for UE/MD
                s.UE[e],s.MD[e],s.MU[e]=ue,md|s.MD[e],ex
                wl|=s.callers[e]
    def down(s):
        wl={e for e in s.B if any(s.ev[e].values())}; it=0
        while wl:
            e=wl.pop(); it+=1
            if it>400000: print('no conv2'); break
            rec=[]; s.live(e,s.LO[e],rec)
            for c,a,lv in rec:
                n=s.LO[c]|(lv&s.MD[c])
                if n!=s.LO[c]: s.LO[c]=n; wl.add(c)
def names(m): return ' '.join([rn(i) for i in range(128) if m>>i&1]+['cc%d'%i for i in range(6) if m>>(128+i)&1])
