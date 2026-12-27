from trans import *
SCR=[1,24,25,15,14,13,12,3,2,11,10,9,8,7,6,5,4]
def MOVS(d,s): return 0x46000006|(s<<11)|(d<<6)
def F3(fn,d,a,b): return 0x46000000|(b<<16)|(a<<11)|(d<<6)|fn
def MTC1(g,f): return 0x44800000|(g<<16)|(f<<11)
def MFC1(g,f): return 0x44000000|(g<<16)|(f<<11)
def II(op,rs,rt,imm): return (op<<26)|(rs<<21)|(rt<<16)|(imm&0xffff)
def SH(fn,rd,rt,sa): return (rt<<16)|(rd<<11)|(sa<<6)|fn
CFN={'eq':0x32,'lt':0x3c,'le':0x3e}
FN3={'add':0,'sub':1,'mul':2,'div':3}
FN2={'sqrt':4,'abs':5,'neg':7}
CTAB=0x68b200
class It:
    __slots__=('w','rel','lab','bt','call','src','tg')
    # w word; rel: list of (type,addrseg,order); lab: label names defined before this item; bt: branch target label; call: jal target addr
    def __init__(i,w,rel=None,bt=None,call=None,src=None): i.w=w; i.rel=rel; i.lab=[]; i.bt=bt; i.call=call; i.src=src
class Emit:
    tag=None
    def __init__(m,t,tables=None):
        m.t=t; m.vfg=None; m.msk=None; m.c=t.c; m.L=[]; m.pend=[]; m.nl=0; m.tabs=[]
        t.live(); m.K=((t.slots*4+15)//16)*16; m.run()
    def lab(m,n): m.pend.append(n)
    def newl(m): m.nl+=1; return ('i',m.nl)
    def put(m,w,**k):
        i=It(w,**k); i.lab=m.pend; m.pend=[]; i.tg=m.tag; m.L.append(i); return i
    def f(m,x): return m.t.col[x]
    def scr(m,n=1):
        r=[g for g in SCR if not m.busy>>g&1]
        if len(r)<n: raise Fail('no scratch gpr')
        if m.vfg and m.vfg[0] in r and len(r)>n: r.remove(m.vfg[0])      # keep the base register of the register file
        if m.msk in r and len(r)>n: r.remove(m.msk)
        r=r[:n]
        if m.msk in r: m.msk=None
        if m.vfg and m.vfg[0] in r: m.vfg=None
        return r if n>1 else r[0]
    def raw(m,a,w):
        """original instruction (with relocs, sp fixups)"""
        rs,rt=(w>>21)&31,(w>>16)&31; op=w>>26
        if m.Kon or m.K:
            if op==9 and rs==29 and rt==29:
                x=sx(w&0xffff)
                if x<0:
                    if m.D: raise Fail('nested frame')
                    m.D=-x
                    if not m.Kon: w=II(9,29,29,x-m.K); m.Kon=True
                    m.put(w,src=a); return
                if x!=m.D: raise Fail('sp adj')
                if m.K and m.last_exit: w=II(9,29,29,x+m.K); m.Kon=False
                m.D=0; m.put(w,src=a); return
            if op in(0,) and (w>>11)&31==29 and w&0x3f in(0x21,0x23,0x25): raise Fail('sp arith')
            if rs==29 and op in(8,9,0x20,0x21,0x22,0x23,0x24,0x25,0x26,0x28,0x29,0x2a,0x2b,0x2e,0x31,0x39,0x32,0x36,0x3a,0x3e) and sx(w&0xffff)>=m.D:
                if not m.Kon: raise Fail('stack arg outside frame')
                w=(w&0xffff0000)|((w+m.K)&0xffff)
        rel=m.c.rels(a)
        i=m.put(w,rel=rel,src=a)
        if op==3: i.call=(w&0x3ffffff)<<2
    def cmp(m,fn,a,b): m.put(F3(CFN[fn],0,m.f(a),m.f(b))); m.put(0)
    def slot(m,off):
        if not m.Kon: raise Fail('slot outside frame')
        return 29,m.D+off
    def base(m,o):
        if o.base=='sl': return m.slot(o.off)
        off=o.off
        if o.base==29 and off>=m.D and m.K:
            if not m.Kon: raise Fail('stack arg')
            off+=m.K
        return o.base,off
    def cond(m,x,s,tf,target):
        """branch to target if cc value == tf  (s = lane operand webs)"""
        P=[(s[2*i],s[2*i+1]) for i in range(len(s)//2)]; inv=x['inv']; fn=x['fn']; mode=x['mode']
        def br(want,tgt): m.put(0x45010000 if want^inv else 0x45000000,bt=tgt); m.put(0)
        if mode=='one' or len(P)==1: m.cmp(fn,*P[0]); br(tf,target); return
        if (mode=='any')==bool(tf):        # any true -> branch  /  all: any false -> branch
            for p in P: m.cmp(fn,*p); br(1 if mode=='any' else 0,target)
        else:
            sk=m.newl()
            for p in P[:-1]: m.cmp(fn,*p); br(1 if mode=='any' else 0,sk)
            m.cmp(fn,*P[-1]); br(0 if mode=='any' else 1,target); m.lab(sk)
    def op(m,o,w_after):
        k=o.k; f=m.f; vg=m.vfg; m.tag=k+(':'+(o.base if isinstance(o.base,str) else 'mem') if k in('ld','st') else '')
        if m.msk is not None:
            if k=='call' or k=='raw' and rud(o.w)[1]>>m.msk&1 or o.gd==m.msk: m.msk=None
        if m.vfg:
            if k=='call': m.vfg=None
            elif k=='raw':
                if rud(o.w)[1]>>m.vfg[0]&1: m.vfg=None
            elif o.gd==m.vfg[0]: m.vfg=None
        if k=='raw': m.raw(o.a,o.w)
        elif k=='mov':
            if f(o.d[0])!=f(o.s[0]): m.put(MOVS(f(o.d[0]),f(o.s[0])))
        elif k in FN3: m.put(F3(FN3[k],f(o.d[0]),f(o.s[0]),f(o.s[1])))
        elif k in FN2: m.put(F3(FN2[k],f(o.d[0]),f(o.s[0]),0))
        elif k=='cvt': m.put(0x46800020|(f(o.s[0])<<11)|(f(o.d[0])<<6))
        elif k=='trunc': m.put(0x4600000d|(f(o.s[0])<<11)|(f(o.d[0])<<6))
        elif k=='k':
            if o.imm==0: m.put(MTC1(0,f(o.d[0])))
            else:
                g=m.scr()
                if o.imm>>16==0: m.put(II(0xd,0,g,o.imm))
                else:
                    m.put(II(0xf,0,g,o.imm>>16))
                    if o.imm&0xffff: m.put(II(0xd,g,g,o.imm))
                m.put(MTC1(g,f(o.d[0])))
        elif k in('ld','st') and o.base=='vf' or k=='ldc':
            if k=='ldc': o=Op('ld',o.d,off=CTAB+4*o.imm); k='ld'
            hi=(o.off+0x8000)>>16
            if m.vfg and m.vfg[1]==hi and not m.busy>>m.vfg[0]&1: g=m.vfg[0]
            else:
                m.vfg=None; g=[g for g in SCR if not m.busy>>g&1]
                if not g: raise Fail('no scratch gpr')
                g=g[-2] if g[-1]==m.msk and len(g)>1 else g[-1]
                if g==m.msk: m.msk=None
                m.put(II(0xf,0,g,hi),rel=[(5,0,None)])
            m.put(II(0x31 if k=='ld' else 0x39,g,f(o.d[0] if k=='ld' else o.s[0]),o.off),rel=[(6,0,None)]); m.vfg=(g,hi); return
        elif k=='ld': b,of=m.base(o); m.put(II(0x31,b,f(o.d[0]),of))
        elif k=='st': b,of=m.base(o); m.put(II(0x39,b,f(o.s[0]),of))
        elif k=='cpy':
            b,of=m.base(o); g=m.scr(); m.put(II(0x23,b,g,of)); b,of=m.base(Op('st',base=o.x[0],off=o.x[1])); m.put(II(0x2b,b,g,of))
        elif k=='stk':
            b,of=m.base(o); g=0
            if o.imm:
                g=m.scr()
                if o.imm>>16: m.put(II(0xf,0,g,o.imm>>16))
                if o.imm&0xffff: m.put(II(0xd,g if o.imm>>16 else 0,g,o.imm))
            m.put(II(0x2b,b,g,of))
        elif k=='stg': b,of=m.base(o); m.put(II(0x2b,b,o.gs,of))
        elif k=='ldg': b,of=m.base(o); m.put(II(0x23,b,o.gd,of))
        elif k=='ldh': b,of=m.base(o); g=m.scr(); m.put(II(0x21,b,g,of)); m.put(MTC1(g,f(o.d[0])))
        elif k=='ldhf':
            b,of=m.base(o)
            if m.msk is None or m.busy>>m.msk&1:
                m.msk=None; r=[g for g in SCR if not m.busy>>g&1]
                if len(r)>1:
                    c=[g for g in r if not(m.vfg and g==m.vfg[0])]; g=c[-1] if len(c)>1 else r[-1]
                    if m.vfg and g==m.vfg[0]: m.vfg=None
                    m.put(II(0xf,0,g,0x8fff)); m.put(II(0xd,g,g,0xe000)); m.msk=g
            if m.msk is not None:
                k0=m.msk; g=m.scr(); 
                if m.msk is None: raise Fail('mask register')
                m.put(II(0x21,b,g,of)); m.put(SH(0,g,g,13)); m.put((g<<21)|(k0<<16)|(g<<11)|0x24)
            else:
                g=m.scr(); m.put(II(0x21,b,g,of)); m.put(SH(0,g,g,13)); m.put(0x7c000004|(g<<16)|(30<<11)|(28<<6))
            m.put(MTC1(g,f(o.d[0])))
        elif k=='mtch':
            g=m.scr()
            if o.x==0: m.put(SH(0,g,o.gs,16)); m.put(SH(3,g,g,16))
            else: m.put(SH(3,g,o.gs,16))
            m.put(MTC1(g,f(o.d[0])))
        elif k=='mtc': m.put(MTC1(o.gs,f(o.d[0])))
        elif k=='mfc': m.put(MFC1(o.gd,f(o.s[0])))
        elif k=='movf':
            if f(o.d[0])!=o.x: m.put(MOVS(f(o.d[0]),o.x))
        elif k=='movt':
            if f(o.s[0])!=o.x: m.put(MOVS(o.x,f(o.s[0])))
        elif k=='shl16': g=m.scr(); m.put(MFC1(g,f(o.s[0]))); m.put(SH(0,g,g,16)); m.put(MTC1(g,f(o.d[0])))
        elif k=='himask': g=m.scr(); m.put(MFC1(g,f(o.s[0]))); m.put(SH(2,g,g,16)); m.put(SH(0,g,g,16)); m.put(MTC1(g,f(o.d[0])))
        elif k in('h2f','h2fg') and (m.msk is not None and not m.busy>>m.msk&1 or sum(1 for g in SCR if not m.busy>>g&1)>=3):
            if m.msk is None or m.busy>>m.msk&1:
                r=[g for g in SCR if not m.busy>>g&1]; c=[g for g in r if not(m.vfg and g==m.vfg[0])]; g=c[-1] if len(c)>1 else r[-1]
                if m.vfg and g==m.vfg[0]: m.vfg=None
                m.put(II(0xf,0,g,0x8fff)); m.put(II(0xd,g,g,0xe000)); m.msk=g
            k0=m.msk; g=[g for g in SCR if not m.busy>>g&1 and g!=k0 and not(m.vfg and g==m.vfg[0])]
            if g: g=g[0]
            else: g=[g for g in SCR if not m.busy>>g&1 and g!=k0][0]; m.vfg=None
            if k=='h2f': m.put(MFC1(g,f(o.s[0]))); q=g
            else: q=o.gs
            if o.x: m.put(SH(3,g,q,3))
            else: m.put(SH(0,g,q,16)); m.put(SH(3,g,g,3))
            m.put((g<<21)|(k0<<16)|(g<<11)|0x24); m.put(MTC1(g,f(o.d[0])))
        elif k=='h2fg' and sum(1 for g in SCR if not m.busy>>g&1)<2:
            g=m.scr(); INS=lambda pos,n: 0x7c000004|(0<<21)|(g<<16)|((pos+n-1)<<11)|(pos<<6)
            if o.x: m.put(SH(3,g,o.gs,3)); m.put(INS(0,13))
            else: m.put(SH(0,g,o.gs,16)); m.put(SH(3,g,g,3))
            m.put(INS(28,3)); m.put(MTC1(g,f(o.d[0])))
        elif k=='h2fg':
            g,h=m.scr(2); q=o.gs
            if o.x: m.put(SH(2,g,q,16)); q=g
            m.put(II(0xc,q,h,0x7fff)); m.put(SH(0,h,h,13)); m.put(II(0xc,q,g,0x8000)); m.put(SH(0,g,g,16)); m.put((g<<21)|(h<<16)|(g<<11)|0x25); m.put(MTC1(g,f(o.d[0])))
        elif k=='f2h':
            g,h,c=m.scr(3); r=None
            def half(g,x):
                m.put(MFC1(g,f(x))); m.put(SH(2,h,g,31)); m.put(SH(0,h,h,15))
                m.put(0x7c000004|(g<<16)|(31<<11)|(31<<6)); m.put(II(0xf,0,c,0x3800)); m.put((g<<21)|(c<<16)|(g<<11)|0x23)     # |x| with the exponent of a half
                m.put(II(9,g,g,0x1000)); m.put(SH(3,g,g,13)); m.put(II(0xa,g,c,0x400)); m.put((0<<21)|(c<<16)|(g<<11)|0xb)       # tiny -> 0
                m.put((g<<21)|(h<<16)|(g<<11)|0x25)
            half(g,o.s[1]); m.put(SH(0,g,g,16)); m.put(MTC1(g,f(o.d[0]))) if False else None
            m.half=g; b0=m.busy; m.busy|=1<<g
            g2,h,c=m.scr(3) if sum(1 for q in SCR if not m.busy>>q&1)>=3 else (_ for _ in ()).throw(Fail('scratch f2h'))
            half(g2,o.s[0]); m.busy=b0; m.put((g<<21)|(g2<<16)|(g<<11)|0x25); m.put(MTC1(g,f(o.d[0])))
        elif k=='h2f' and sum(1 for g in SCR if not m.busy>>g&1)<2:
            g=m.scr(); m.put(MFC1(g,f(o.s[0])))
            INS=lambda pos,n: 0x7c000004|(0<<21)|(g<<16)|((pos+n-1)<<11)|(pos<<6)
            if o.x: m.put(SH(3,g,g,3)); m.put(INS(0,13))
            else: m.put(SH(0,g,g,16)); m.put(SH(3,g,g,3))
            m.put(INS(28,3)); m.put(MTC1(g,f(o.d[0])))
        elif k=='h2f':
            g,h=m.scr(2); m.put(MFC1(g,f(o.s[0])))
            if o.x: m.put(SH(2,g,g,16))
            m.put(II(0xc,g,h,0x7fff)); m.put(SH(0,h,h,13)); m.put(II(0xc,g,g,0x8000)); m.put(SH(0,g,g,16)); m.put((g<<21)|(h<<16)|(g<<11)|0x25); m.put(MTC1(g,f(o.d[0])))
        elif k=='sel':
            d=f(o.d[0]); X,Y,p,q=o.s
            if d!=f(Y): m.put(MOVS(d,f(Y)))
            m.cmp(o.x[0],p,q); L=m.newl(); m.put(0x45030000,bt=L); m.put(MOVS(d,f(X))); m.lab(L)
        elif k in('cmov','cmovn'):
            x=o.x; nv=x['nv']; S,O,ln=o.s[:nv],o.s[nv:2*nv],o.s[2*nv:]; D=o.d
            live=[i for i in range(nv) if w_after>>D[i]&1]
            for i in live:
                if f(D[i])!=f(O[i]): m.put(MOVS(f(D[i]),f(O[i])))
            sk=m.newl()
            todo=[i for i in live if f(D[i])!=f(S[i])]
            if todo:
                if (x['mode']=='one') and len(todo)==1:
                    m.cmp(x['fn'],ln[0],ln[1]); m.put(0x45030000 if x['tf']^x['inv'] else 0x45020000,bt=sk); m.put(MOVS(f(D[todo[0]]),f(S[todo[0]]))); m.lab(sk)
                else:
                    m.cond(x,ln,1-x['tf'],sk)
                    for i in todo: m.put(MOVS(f(D[i]),f(S[i])))
                    m.lab(sk)
        elif k=='mfcc':
            x=o.x; g=o.gd; wt=x['want']
            if wt in(0x10,0x20):
                L=m.newl(); m.put(II(0xd,0,g,wt)); m.cond(dict(inv=x['inv'],fn=x['fn'],mode='any' if wt==0x10 else 'all'),o.s,1,L); m.put(II(0xd,0,g,0)); m.lab(L); return
            if wt&~15: raise Fail('mfvc mask')
            m.put(II(0xd,0,g,0))
            for i in range(x['n']):
                m.cmp(x['fn'],o.s[2*i],o.s[2*i+1]); L=m.newl(); m.put(0x45030000 if not x['inv'] else 0x45020000,bt=L); m.put(II(0xd,g,g,1<<i)); m.lab(L)
        elif k=='keep':
            x=dec(o.w); g=m.scr()
            S=lambda r:0x48e00000|(g<<16)|r; R=lambda r:0x48600000|(g<<16)|r
            for r in dict.fromkeys(x['s']): m.put(MFC1(g,f(o.s[x['s'].index(r)]))); m.put(S(r))
            m.put(o.w)
            for r,d in zip(x['d'],o.d):
                if w_after>>d&1: m.put(R(r)); m.put(MTC1(g,f(d)))
        elif k=='vrd': g=m.scr(); m.put(0x48600000|(g<<16)|o.imm); m.put(MTC1(g,f(o.d[0])))
        elif k=='vwr': g=m.scr(); m.put(MFC1(g,f(o.s[0]))); m.put(0x48e00000|(g<<16)|o.imm)
        elif k=='call':
            tg=o.x['tgt']; i=m.put(o.w,rel=m.c.rels(o.a),src=o.a); i.call=tg
            dl=o.x['delay']
            if dl: m.raw(*dl)
            else: m.put(0)
        else: raise Fail('emit '+k)
    def run(m):
        t=m.t; order=[l for l in t.order if not t.B[l].get('ph')]
        m.Kon=False; m.D=0
        depth={}
        # merged prologue?
        first=t.B[t.entry]['ops'][:1]
        need=m.K>0
        def ismerge():
            if t.entry!=t.e: return False
            o=t.B[t.e]['ops']; return bool(o) and o[0].k=='raw' and o[0].w>>16==0x27bd and o[0].w&0x8000
        if need and not ismerge(): m.lab(t.entry); m.put(II(9,29,29,-m.K)); m.Kon=True; pre=True
        else: pre=False
        st={t.entry:(0,m.Kon)}
        for ix,l in enumerate(order):
            b=t.B[l]; nxt=order[ix+1] if ix+1<len(order) else None
            m.vfg=None; m.msk=None
            if not(pre and l==t.entry): m.lab(l)
            if l not in st:
                # find a predecessor state
                ps=[p for p in t.B if l in t.succs(p) and p in m_end] if ix else []
                st[l]=m_end[ps[0]] if ps else st.get(l,(0,False)) if not need else None
                if st[l] is None:
                    # compute later: assume frame active depth of function
                    st[l]=(m.maxD(),True)
            m.D,m.Kon=st[l]
            if ix==0: m_end={}
            T_=b['term']; ops=b['ops']
            # last sp restore in an exit block may absorb K
            m.last_exit=False
            spi=None
            if T_['k'] in('ret','tail'):
                if T_.get('d') and T_['d'][1]>>16==0x27bd: spi='d'
                else:
                    for i,o in enumerate(ops):
                        if o.k=='raw' and o.w>>16==0x27bd and not o.w&0x8000: spi=i
            # per-op liveness
            w,p=t.outs(l); la=[None]*len(ops)
            for i in range(len(ops)-1,-1,-1):
                la[i]=(w,p); w,p=t.back(ops[i],w,p)
            tw,tp=t.outs(l)
            for i,o in enumerate(ops):
                w,p=la[i]; u,d=t.opgp(o)
                m.busy=(p|u|GP(26)|GP(27)|GP(28)|GP(29)|1)&0xffffffff
                if o.gd: m.busy|=0
                if o.k in('cmov','cmovn','sel','mfcc') and p&FCC: raise Fail('fcc live')
                m.last_exit=(spi==i)
                m.op(o,w)
            m.last_exit=(spi=='d')
            k=T_['k']; d=T_.get('d')
            def delay():
                if d: m.raw(*d)
                else: m.put(0)
            if k=='b':
                if d is None and T_['t']==nxt: pass
                elif d is not None and T_['t']==nxt: m.raw(*d)
                else: m.put(0x10000000,bt=T_['t']); delay()
            elif k=='br':
                w=T_['w']; tgt=T_['t']; o_=w>>26
                if T_.get('likely') and t.B[tgt].get('ph'):
                    lb=t.B[tgt]; m.put(w,bt=lb['term']['t']); q=lb['ops'][0]; m.raw(q.a,q.w)
                else:
                    if T_.get('likely'):
                        if o_ in(20,21,22,23): w=(w&0x3ffffff)|((o_-16)<<26)
                        elif o_==1 or o_==0x11: w&=~(1<<17)
                    m.put(w,bt=tgt); delay()
                if T_['n']!=nxt: m.put(0x10000000,bt=T_['n']); m.put(0)
            elif k=='vbr':
                w,p=t.outs(l)
                if p&FCC: raise Fail('fcc live vbr')
                m.cond(T_,T_['s'],T_['tf'],T_['t'])
                if T_['n']!=nxt: m.put(0x10000000,bt=T_['n']); m.put(0)
            elif k in('ret','tail','jtab'):
                if k!='jtab' and m.K and spi is None:
                    if d is None: m.put(T_['w'],rel=m.c.rels(T_['a']) if k=='tail' else None,call=T_['t'] if k=='tail' else None); m.put(II(9,29,29,m.K))
                    else:
                        du,dd=rud(d[1])
                        if (du|dd)&GP(29): raise Fail('delay sp')
                        m.put(II(9,29,29,m.K)); m.Kon=False; m.put(T_['w'],rel=m.c.rels(T_['a']) if k=='tail' else None,call=T_['t'] if k=='tail' else None); m.raw(*d)
                else:
                    m.put(T_['w'],rel=m.c.rels(T_['a']) if k=='tail' else None,call=T_['t'] if k=='tail' else None); delay()
                if k=='jtab': m.tabs.append(T_['a'])
            else: raise Fail('term '+k)
            m_end[l]=(m.D,m.Kon)
            for s in t.succs(l):
                q=(m.D,m.Kon)
                if isinstance(s,tuple) and t.B[s].get('ph'): s=t.succs(s)[0]
                if s in st and st[s]!=q and m.K: raise Fail('frame state mismatch')
                st.setdefault(s,q)
        m.end=m.pend
        m.fill()
    def maxD(m):
        D=0
        for b in m.t.B.values():
            for o in b['ops']:
                if o.k=='raw' and o.w>>16==0x27bd and o.w&0x8000: D=max(D,-sx(o.w&0xffff))
        return D
    def fill(m):
        """move the instruction before a branch into its nop delay slot when independent"""
        L=m.L; i=2
        while i<len(L)-1:
            c=cinfo(0,L[i].w)
            if c and not c[2] and c[0]!='jalr' and L[i+1].w==0 and not L[i+1].lab and not L[i].lab:
                p=L[i-1]; pc=cinfo(0,p.w); q=L[i-2]; qc=cinfo(0,q.w)
                if p.w!=0 and pc is None and qc is None and not isv(p.w):
                    u,d=rud(p.w); bu,bd=rud(L[i].w)
                    if not d&(bu|FCC) and not (u&bd) :
                        L[i].lab=p.lab; p.lab=[]; L[i-1]=L[i]; L[i]=p; L.pop(i+1); i+=1; continue
            i+=1
    def size(m): return 4*len(m.L)
