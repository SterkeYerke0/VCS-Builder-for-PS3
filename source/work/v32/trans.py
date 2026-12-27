"""Function translator VFPU -> scalar FPU."""
import math
from gen import *
class Fail(Exception): pass
def fb(x): return struct.unpack('<I',struct.pack('<f',x))[0]
def bf(b): return struct.unpack('<f',struct.pack('<I',b))[0]
CST=[0,float('inf'),math.sqrt(2),math.sqrt(.5),2/math.sqrt(math.pi),2/math.pi,1/math.pi,math.pi/4,math.pi/2,math.pi,math.e,math.log2(math.e),math.log10(math.e),math.log(2),math.log(10),2*math.pi,math.pi/6,math.log10(2),math.log2(10),math.sqrt(3)/2]
class Op:
    __slots__=('k','d','s','imm','base','off','w','a','gd','gs','x','ln')
    def __init__(o,k,d=(),s=(),**kw):
        o.k=k; o.d=list(d); o.s=list(s); o.imm=o.base=o.off=o.w=o.a=o.gd=o.gs=o.x=o.ln=None
        for n,v in kw.items(): setattr(o,n,v)
    def __repr__(o): return '%s %s<-%s %s'%(o.k,o.d,o.s,{n:getattr(o,n) for n in('imm','base','off','w','a','gd','gs','x') if getattr(o,n) is not None})
PURE={'k','mov','neg','abs','sqrt','add','sub','mul','div','cvt','trunc','ld','ldh','ldhf','mtc','mtch','movf','shl16','himask','cmov','sel','h2f','vrd','ldc','f2h','h2fg'}
class T:
    """translate one function.  ctx gives: P,FL,G, vin(e)->mask, vcall(callee)->(uses,defs masks), slots"""
    def __init__(t,ctx,e):
        t.c=ctx; t.P=ctx.P; t.e=e; t.f=t.P.F[e]; t.nt=0; t.keepn=0
        if t.f.err: raise Fail(t.f.err)
        t.B={}; t.order=[]
        t.build()
    def tmp(t): t.nt+=1; return 't%d'%t.nt
    # ---------------------------------------------------------------- lowering
    def build(t):
        P=t.P; B0=bbs(P,t.f)
        t.fall=t.f.fall
        keys=[k for k in B0 if isinstance(k,int)]; keys.sort()
        # split positions: check overlapping (label in delay slot) duplicates
        seen=set()
        for l in keys:
            b=B0[l]; ops=[]; term=None; pfx={}; ccstate=None
            ins=b['ins']; i=0
            # re-walk addresses to pair delay slots
            a=l; dl=[]
            while True:
                if a in b['ins'] or True: w=P.w(a)
                c=cinfo(a,w)
                if a not in t.f.ins: raise Fail('falls through %x'%a)
                if c is None:
                    t.lower(a,w,ops,pfx); seen.add(a); a+=4
                    if a in B0: term=dict(k='b',t=a,d=None); break
                    continue
                k,tg,lk=c; dw=P.w(a+4); dv=isv(dw)
                if cinfo(a+4,dw): raise Fail('branch in delay slot %x'%a)
                if k in('jal','bal','jalr'):
                    if dv: t.lower(a+4,dw,ops,pfx); dl=None
                    else: dl=(a+4,dw)
                    if k=='bal': raise Fail('bal')
                    tgt=tg if k=='jal' else None
                    vu,vd=t.c.vcall(tgt)
                    ops+=t.vio('out',vu,('call',tgt))
                    ops.append(Op('call',(),(),w=w,a=a,x=dict(tgt=tgt,delay=dl)))
                    ops+=t.vio('in',vd,('call',tgt))
                    a+=8
                    if a in B0: term=dict(k='b',t=a,d=None); break
                    continue
                if k=='br':
                    isvb=isv(w); oldcc=False
                    if lk:
                        e2=('L',a); ops2=[]
                        if dv or isvb or True:
                            if dv: t.lower(a+4,dw,ops2,{})
                            else: ops2.append(Op('raw',w=dw,a=a+4))
                        t.B[e2]=dict(ops=ops2,term=dict(k='b',t=tg,d=None),ph=not dv and not isvb)
                        tgx=e2
                    else:
                        if dv:
                            n0=len(ops); t.lower(a+4,dw,ops,pfx)
                            if isvb and any(o.k=='ccdef' for o in ops[n0:]): ops.insert(n0,Op('ccold',a=a)); ops[n0].x=dec(w)['cc']; oldcc=True
                            gd=0
                            for o in ops[n0:]:
                                if o.gd: gd|=GP(o.gd)
                            if gd&rud(w)[0]: raise Fail('delay mfv conflict %x'%a)
                        elif isvb and dw: ops.append(Op('raw',w=dw,a=a+4))
                        tgx=tg
                    if isvb:
                        x=dec(w); term=dict(k='vbr',cc=x['cc'],tf=x['tf'],t=tgx,n=a+8,a=a,old=oldcc)
                    else: term=dict(k='br',w=w,a=a,t=tgx,n=a+8,likely=lk,d=None if (dv or lk) else (a+4,dw))
                    break
                # unconditional
                if dv: t.lower(a+4,dw,ops,pfx); d=None
                else: d=(a+4,dw)
                if k=='b': term=dict(k='b',t=tg,d=d)
                elif k=='j':
                    if tg in t.f.lab and tg not in t.f.tail: term=dict(k='b',t=tg,d=d)
                    else: term=dict(k='tail',t=tg,d=d,a=a,w=w)
                elif k=='jr':
                    if tg==31: term=dict(k='ret',d=d,a=a,w=w)
                    elif a in P.tab: term=dict(k='jtab',d=d,a=a,w=w,tab=P.tab[a])
                    else: raise Fail('jr')
                break
            t.B[l]=dict(ops=ops,term=term); t.order.append(l)
        t.order+=[k for k in t.B if not isinstance(k,int)]
        vi=t.c.vin(t.e)
        vio=t.vio('in',vi,('entry',t.e)) if vi else []
        # entry must not be a loop target when vin present
        vo=t.c.vout(t.e)
        if vo:
            for l,b in t.B.items():
                if b['term']['k'] in('ret','tail','fall'): b['ops']+=t.vio('out',vo,('exit',t.e))
        # registers only touched by calls simply stay in their memory homes
        dr=set()
        for b in list(t.B.values()):
            for o in b['ops']:
                if o.k!='call' and o.base!='vf':
                    dr.update(x for x in o.d if isinstance(x,int)); dr.update(x for x in o.s if isinstance(x,int))
            dr.update(x for x in (b['term'].get('s') or ()) if isinstance(x,int))
        def keep(o): return o.base!='vf' or (o.d or o.s)[0] in dr
        for b in t.B.values(): b['ops']=[o for o in b['ops'] if keep(o)]
        vio=[o for o in vio if keep(o)]
        t.entry=t.e
        if t.e in t.f.lab:
            t.B['E']=dict(ops=vio,term=dict(k='b',t=t.e,d=None)); t.order.insert(0,'E'); t.entry='E'
        elif t.order[0]!=t.e: t.B['E']=dict(ops=vio,term=dict(k='b',t=t.e,d=None)); t.order.insert(0,'E'); t.entry='E'
        else: t.B[t.e]['ops'][:0]=vio
    def vio(t,dir,mask,x):
        if not mask: return []
        h=t.c.home(x); R=[r for r in range(128) if mask>>r&1]
        if h is None: return [Op('vrd',[r],imm=r) if dir=='in' else Op('vwr',(),[r],imm=r) for r in R]
        return [Op('ld',[r],base='vf',off=h+4*r) if dir=='in' else Op('st',(),[r],base='vf',off=h+4*r) for r in R]
    def lower(t,a,w,ops,pfx):
        if not isv(w): ops.append(Op('raw',w=w,a=a)); return
        x=dec(w); op=x['op']; n=x['n']; E=lambda *q,**k: ops.append(Op(*q,**k))
        if op=='vflush': return
        if op=='vpfx': pfx[x['which']]=x['data']; return
        ps,pt,pd=pfx.pop(0,None),pfx.pop(1,None),pfx.pop(2,None)
        if pd is not None: raise Fail('vpfxd %x'%a)
        def K(v): r=t.tmp(); E('k',[r],imm=fb(v)); return r
        def KB(b): r=t.tmp(); E('k',[r],imm=b); return r
        def ap(L,p):
            if p is None: return list(L)
            R=[]
            for i in range(len(L)):
                sw=(p>>(2*i))&3; ab=(p>>(8+i))&1; cn=(p>>(12+i))&1; ng=(p>>(16+i))&1
                if cn:
                    v=[0,1,2,.5,3,1/3,.25,1/6][sw+4*ab]; R.append(K(-v if ng else v)); continue
                if sw>=len(L): raise Fail('pfx swizzle %x'%a)
                r=L[sw]
                if ab: q=t.tmp(); E('abs',[q],[r]); r=q
                if ng: q=t.tmp(); E('neg',[q],[r]); r=q
                R.append(r)
            return R
        if (ps is not None or pt is not None) and op not in('vadd','vsub','vmul','vdot','vcmp','vmov','vdiv','vmin','vmax','vhdp','vcmov'): raise Fail('pfx on %s %x'%(op,a))
        S=ap(x['s'],ps); TT=ap(x['t'],pt); D=x['d']
        def out(R,D=D):
            if len(D)==1: 
                ops[-1].d==[R[0]]
            for d,r in zip(D,R): E('mov',[d],[r])
        def b2(k,p,q): r=t.tmp(); E(k,[r],[p,q]); return r
        def u1(k,p): r=t.tmp(); E(k,[r],[p]); return r
        def dot(p,q):
            m=[b2('mul',i,j) for i,j in zip(p,q)]; r=m[0]
            for y in m[1:]: r=b2('add',r,y)
            return r
        def dots(rows,q):   # interleaved
            ms=[[b2('mul',r[j],q[j]) for r in rows] for j in range(len(q))]
            acc=ms[0]
            for m in ms[1:]: acc=[b2('add',p,y) for p,y in zip(acc,m)]
            return acc
        def cs(k,p,**kw): r=t.tmp(); E(k,[r],[p],**kw); return r
        if op in('lvq','lvs'):
            if (x['base']) in(0,): raise Fail('lv base0')
            for i,d in enumerate(D): E('ld',[d],base=x['base'],off=x['off']+4*i,a=a,ln=i if op=='lvq' else None)
        elif op in('svq','svs'):
            for i,s in enumerate(S): E('st',(),[s],base=x['base'],off=x['off']+4*i,a=a,x='w' if op=='svq' and i==3 else None,ln=i if op=='svq' else None)
        elif op=='mtv': E('mtc',D,gs=x['gs']) if x['gs'] else E('k',D,imm=0)
        elif op=='mfv': E('mfc',(),S,gd=x['gd'])
        elif op in('vadd','vsub','vmul','vdiv'): out([b2(op[1:],p,q) for p,q in zip(S,TT)])
        elif op=='vscl': out([b2('mul',p,TT[0]) for p in S])
        elif op=='vdot': out([dot(S,TT)])
        elif op=='vhdp':
            r=dot(S[:-1],TT[:-1]); out([b2('add',r,TT[-1])])
        elif op=='vtfm':
            N=x['N']; q=x['t']; rows=[[x['S'][i,k] for k in range(N)] for i in range(N)]
            acc=dots([r[:len(q)] for r in rows],q)
            if x['hom']: acc=[b2('add',p,rows[i][N-1]) for i,p in enumerate(acc)]
            out(acc)
        elif op=='vmmul':
            R={}
            for i in range(n):
                acc=dots([[x['S'][b,k] for k in range(n)] for b in range(n)],[x['T'][i,k] for k in range(n)])
                for b in range(n): R[i,b]=acc[b]
            for k in R: E('mov',[x['D'][k]],[R[k]])
        elif op=='vmscl':
            R={k:b2('mul',x['S'][k],TT[0]) for k in x['S']}
            for k in R: E('mov',[x['D'][k]],[R[k]])
        elif op=='vmmov':
            R={k:u1('mov',x['S'][k]) for k in x['S']}
            for k in R: E('mov',[x['D'][k]],[R[k]])
        elif op=='vmidt':
            for (j,i),r in x['D'].items(): E('k',[r],imm=fb(1.0 if i==j else 0.0))
        elif op=='vmzero':
            for r in D: E('k',[r],imm=0)
        elif op=='vcrsp':
            s,q=S,TT; m=[(b2('mul',s[(i+1)%3],q[(i+2)%3]),b2('mul',s[(i+2)%3],q[(i+1)%3])) for i in range(3)]
            out([b2('sub',p,y) for p,y in m])
        elif op=='vmov': out([u1('mov',s) for s in S]) if n>1 else E('mov',D,S)
        elif op in('vabs','vneg'): out([u1(op[1:],s) for s in S])
        elif op=='vsqrt': out([u1('sqrt',s) for s in S])
        elif op in('vrcp','vrsq'):
            o1=K(1.0); out([b2('div',o1,s if op=='vrcp' else u1('sqrt',s)) for s in S])
        elif op=='vocp': o1=K(1.0); out([b2('sub',o1,s) for s in S])
        elif op=='vavg':
            r=S[0]
            for s in S[1:]: r=b2('add',r,s)
            out([b2('mul',r,K([1,1,.5,1/3,.25][n]))])
        elif op=='vfad':
            r=S[0]
            for s in S[1:]: r=b2('add',r,s)
            out([r])
        elif op=='vidt':
            for i,d in enumerate(D): E('k',[d],imm=fb(1.0 if x['idoff']&(1 if n==2 else 3)==i else 0.0))
        elif op=='vzero':
            for d in D: E('k',[d],imm=0)
        elif op=='vone':
            for d in D: E('k',[d],imm=fb(1.0))
        elif op=='vcst':
            for d in D: E('k',[d],imm=fb(CST[x['k']]))
        elif op=='vfim':
            h=x['half']; s=h>>15; ex=(h>>10)&31; m=h&1023
            v=0.0 if ex==0 and m==0 else (m/1024*2**-14 if ex==0 else (1+m/1024)*2**(ex-15))
            if ex==31: raise Fail('vfim inf')
            E('k',D,imm=fb(-v if s else v))
        elif op=='viim': E('k',D,imm=fb(float(x['imm'])))
        elif op=='vs2i':
            R=[]
            for s in S: R+= [u1('shl16',s),u1('himask',s)]
            out(R)
        elif op=='vi2f':
            R=[]
            for s in S:
                r=u1('cvt',s)
                if x['imm']: r=b2('mul',r,K(2.0**-x['imm']))
                R.append(r)
            out(R)
        elif op=='vf2i':
            if x['mode']!='z': raise Fail('vf2i mode')
            R=[]
            for s in S:
                r=s if not x['imm'] else b2('mul',s,K(2.0**x['imm']))
                R.append(u1('trunc',r))
            out(R)
        elif op=='vh2f':
            R=[]
            for s in S: R+=[cs('h2f',s,x=0),cs('h2f',s,x=1)]
            k=K(2.0**112); out([b2('mul',r,k) for r in R])
        elif op in('vmin','vmax'):
            R=[]
            for s,q in zip(S,TT):
                r=t.tmp()   # max: s>t ? s : t
                c=('lt',q,s,0) if op=='vmax' else ('lt',s,q,0)
                E('sel',[r],[s,q,c[1],c[2]],x=('lt',0)); R.append(r)
            out(R)
        elif op=='vsat1':
            R=[]
            for s in S:
                o1,m1=K(1.0),K(-1.0); r=t.tmp(); E('sel',[r],[m1,s,s,m1],x=('lt',0)); r2=t.tmp(); E('sel',[r2],[o1,r,o1,r],x=('lt',0)); R.append(r2)
            out(R)
        elif op=='vcmp':
            cond=x['cond']; cn=t.CMP.get(cond)
            if cn is None: raise Fail('vcmp cond %d'%cond)
            fn,sw,inv,zero=cn
            for i in range(n):
                p,q=S[i],(TT[i] if not zero else K(0.0))
                if sw: p,q=q,p
                E('mov',['ca%d'%i],[p],x='cc'); E('mov',['cb%d'%i],[q],x='cc')
            E('ccdef',(),(),x=(fn,inv,n),a=a)
        elif op=='vcmov':
            if x['cc']==6:
                for i in range(n): E('cmov',[D[i]],[S[i],TT[i]],x=dict(cc=i,tf=1-x['tf']),a=a)
            else: E('cmovn',list(D),list(S)+list(TT),x=dict(cc=x['cc'],tf=1-x['tf']),a=a)
        elif op=='mfvc':
            if x['c']!=3: raise Fail('mfvc ctrl')
            nx=t.P.w(a+4); wt=nx&0xffff if nx>>26==0xc and (nx>>21&31)==x['gd'] else 15 if a in(0x205e00,0x205e0c,0x205e18) else None
            if wt is None: raise Fail('mfvc use')
            E('mfcc',(),(),gd=x['gd'],a=a,x=wt)
        elif op in('vsin','vcos'):
            R=[]
            for s in S:
                C=lambda i: (lambda r:(E('ldc',[r],imm=i),r)[1])(t.tmp())
                # nearest multiple of four (for the sine: of x-1); the remainder is exact
                y=b2('sub',s,K(1.0)) if op=='vsin' else s
                y=b2('add',y,K(50331648.0)); y=b2('sub',y,K(50331648.0)); y=b2('sub',s,y)
                if op=='vsin': y=b2('sub',y,K(1.0))
                w=b2('sub',K(1.0),u1('abs',y)); u=b2('mul',w,w); p=C(4)
                for i in(3,2,1,0): p=b2('add',b2('mul',p,u),C(i))
                R.append(b2('mul',p,w))
            out(R)
        elif op=='vasin':
            R=[]
            for s in S:
                C=lambda i: (lambda r:(E('ldc',[r],imm=i),r)[1])(t.tmp())
                q=u1('abs',s); p=C(12)
                for i in range(11,4,-1): p=b2('add',b2('mul',p,q),C(i))
                p=b2('mul',p,u1('sqrt',b2('sub',K(1.0),q))); p=b2('sub',K(1.0),p); g=u1('neg',p); z=K(0.0)
                r=t.tmp(); E('sel',[r],[g,p,s,z],x=('lt',0)); R.append(r)
            out(R)
        elif op=='vf2h' and n==2 and len(D)==1:
            r=t.tmp(); E('f2h',[r],list(S)); out([r])
        elif op in('vexp2','vlog2','vrot','vf2h','vnsin'):
            t.keepn+=1; E('keep',list(D),list(x['s']),w=w,a=a)
        else: raise Fail('op %s %x'%(op,a))
    #            fn  swap inv zero
    CMP={1:('eq',0,0,0),2:('lt',0,0,0),3:('le',0,0,0),5:('eq',0,1,0),6:('le',1,0,0),7:('lt',1,0,0),8:('eq',0,0,1),12:('eq',0,1,1)}
    # ---------------------------------------------------------------- CFG helpers
    def succs(t,l):
        T_=t.B[l]['term']; k=T_['k']
        if k=='b': return [T_['t']]
        if k in('br','vbr'): return [T_['t'],T_['n']]
        if k=='jtab': return list(dict.fromkeys(T_['tab'][1]))
        return []
    # ---------------------------------------------------------------- cc resolution
    def cclanes(st,cc):
        fn,inv,n=st
        if cc<4:
            if cc>=n: raise Fail('cc lane')
            return [cc],'one'
        return list(range(n)),('any' if cc==4 else 'all')
    def rescc(t):
        IN={l:None for l in t.B}; ch=True; START=('none',)
        IN[t.entry]={START}
        pred=collections.defaultdict(set)
        while ch:
            ch=False
            for l in t.B:
                st=IN[l]
                if st is None: continue
                for o in t.B[l]['ops']:
                    if o.k=='ccdef': st={o.x}
                for s in t.succs(l):
                    n=(IN[s] or set())|st
                    if n!=IN[s]: IN[s]=n; ch=True
        def one(st,a):
            if st is None: return ('lt',0,4)
            st=st-{START} if len(st)>1 else st
            if len(st)!=1 or START in st: raise Fail('cc reach %s %x'%(st,a or 0))
            return next(iter(st))
        for l,b in t.B.items():
            st=IN[l]; N=[]
            for o in b['ops']:
                if o.k=='ccdef': st={o.x}; continue
                if o.k=='ccold':
                    olds=one(st,o.a); L,m=T.cclanes(olds,o.x)
                    for i in L:
                        for y in('ca%d'%i,'cb%d'%i): N.append(Op('mov',['o'+y],[y],x='cc',a=o.a))
                    continue
                if o.k in('cmov','cmovn','mfcc'):
                    s=one(st,o.a); fn,inv,n=s
                    if o.k=='mfcc': o.s=[y for i in range(n) for y in('ca%d'%i,'cb%d'%i)]; o.x=dict(fn=fn,inv=inv,n=n,want=o.x)
                    else:
                        L,m=T.cclanes(s,o.x['cc']); o.x.update(fn=fn,inv=inv,mode=m,nv=len(o.d))
                        o.s=o.s+[y for i in L for y in('ca%d'%i,'cb%d'%i)]
                N.append(o)
            b['ops']=N; T_=b['term']
            if T_['k']=='vbr':
                old=T_.get('old'); s=olds if old else one(st,T_['a']); L,m=T.cclanes(s,T_['cc']); T_.update(fn=s[0],inv=s[1],mode=m); T_['s']=[('o'+y if old else y) for i in L for y in('ca%d'%i,'cb%d'%i)]
    # ---------------------------------------------------------------- memory forwarding inside a block
    AGE=60; FWD=True
    def memfwd(t):
        sv=[(o,o.d,o.s) for b in t.B.values() for o in b['ops']]; ts=[(b['term'],b['term']['s']) for b in t.B.values() if b['term'].get('s')]
        for o,_,_ in sv: o.d=[]; o.s=[]
        for T_,_ in ts: T_['s']=[]
        t.nodead=True; t.live(); spesc=t.spescape(); t.nodead=False
        for o,d,s_ in sv: o.d=d; o.s=s_
        for T_,s_ in ts: T_['s']=s_
        for l,b in t.B.items():
            env={}; ver=[0]; M={}; vid={}; N=[]; nid=[0]
            def root(g):
                if g not in env: env[g]=(('g',g,0),0)
                return env[g]
            def fresh(g): ver[0]+=1; env[g]=(('n',ver[0]),0)
            def newid(): nid[0]+=1; return nid[0]
            def idof(v):
                if v not in vid: vid[v]=newid()
                return vid[v]
            sproot=root(29)[0]
            def key(base,off):
                if base in('vf','sl'): return (base,off)
                if base in(0,None): return None
                r,o=root(base); return (r,o+off)
            def may(k,k2,n=4,ln=None):
                if ln is not None and M[k2][3] is not None and ln!=M[k2][3]: return False      # aligned vectors: different lanes never overlap
                if k is None: return k2[0]!='vf'
                if k[0]==k2[0]: return k2[1]<k[1]+n and k[1]<k2[1]+4
                if 'vf' in(k[0],k2[0]): return False
                if not spesc and (k[0]==sproot)!=(k2[0]==sproot): return False
                return True
            def kill(k,n=4,ln=None):
                for q in [q for q in M if may(k,q,n,ln)]: del M[q]
            for ix,o in enumerate(b['ops']):
                k=o.k; done=False
                if k=='ld':
                    q=key(o.base,o.off)
                    if q and q in M and ix-M[q][2]<=t.AGE:
                        T_,i=M[q][:2]; N.append(Op('mov',[o.d[0]],[T_],a=o.a)); vid[o.d[0]]=i; continue
                    if q:
                        T_=t.tmp(); d=o.d[0]; o.d=[T_]; i=newid(); vid[T_]=i; vid[d]=i; N.append(o); N.append(Op('mov',[d],[T_],a=o.a)); M[q]=(T_,i,ix,o.ln); continue
                elif k=='st':
                    q=key(o.base,o.off); i=idof(o.s[0])
                    if q and q in M and M[q][1]==i: continue          # memory already holds this value
                    kill(q,4,o.ln)
                    if q: T_=t.tmp(); N.append(Op('mov',[T_],[o.s[0]],a=o.a)); vid[T_]=i; M[q]=(T_,i,ix,o.ln)
                    N.append(o); continue
                elif k=='mov': N.append(o); vid[o.d[0]]=idof(o.s[0]); continue
                elif k=='call': N.append(o); M.clear(); env.clear(); ver[0]+=1; [fresh(g) for g in range(1,29)]; continue
                elif k=='raw':
                    w=o.w; op=w>>26; rs,rt=(w>>21)&31,(w>>16)&31; im=sx(w&0xffff); rl=o.a in t.c.relset
                    if op==0x31 and not rl:
                        q=key(rs,im)
                        if q and q in M and ix-M[q][2]<=t.AGE: N.append(Op('movt',(),[M[q][0]],x=rt,a=o.a)); continue
                        N.append(o)
                        if q: T_=t.tmp(); N.append(Op('movf',[T_],x=rt,a=o.a)); i=newid(); vid[T_]=i; M[q]=(T_,i,ix,None)
                        continue
                    if op==0x39:
                        q=None if rl else key(rs,im); kill(q); N.append(o)
                        if q: T_=t.tmp(); N.append(Op('movf',[T_],x=rt,a=o.a)); i=newid(); vid[T_]=i; M[q]=(T_,i,ix,None)
                        continue
                    if op in(0x28,0x29,0x2b):
                        q=None if rl else key(rs,im); kill(q,{0x28:1,0x29:2,0x2b:4}[op]); N.append(o)
                        if op==0x2b and rt==0 and q: T_=t.tmp(); N.append(Op('k',[T_],imm=0,a=o.a)); i=newid(); vid[T_]=i; M[q]=(T_,i,ix,None)
                        continue
                    if op in(0x2a,0x2e):
                        q=None if rl else key(rs,im); q=q and (q[0],q[1]-4); kill(q,8); N.append(o); continue
                    if op in(0x3a,0x3e,0x35,0x3d,0x38): M.clear()
                    N.append(o); u,d=rud(w)
                    nv=None
                    if op==9 and not rl: r,x=root(rs); nv=(rt,(r,x+im)) if rs else None
                    elif op==0 and w&0x3f in(0x21,0x25) and (rs==0)!=(rt==0): nv=((w>>11)&31,root(rs or rt))
                    for g in range(1,32):
                        if d>>g&1: fresh(g)
                    if nv and nv[0]: env[nv[0]]=nv[1]
                    continue
                N.append(o)
                for d in o.d: vid[d]=newid()
                if o.gd: fresh(o.gd)
            b['ops']=N
    def spescape(t):
        """does the address of a stack variable leave a block or reach a call / memory?"""
        for l,b in t.B.items():
            S={29}
            for o in b['ops']:
                if o.k=='raw':
                    w=o.w; op=w>>26; rs,rt,rd=(w>>21)&31,(w>>16)&31,(w>>11)&31
                    if op==0x2b and rt in S and rt!=29: return True
                    u,d=rud(w); der=False; use={g for g in S if u>>g&1}
                    if use:
                        if op==9: der=rs in S; dst=rt
                        elif op==0 and w&0x3f in(0x21,0x25) and 0 in(rs,rt): der=True; dst=rd
                        elif op in(0x20,0x21,0x22,0x23,0x24,0x25,0x26,0x28,0x29,0x2a,0x2e,0x31,0x39,0x2b): pass
                        else: return True          # arithmetic on an address: give up
                    for g in range(1,32):
                        if d>>g&1 and g!=29: S.discard(g)
                    if der and dst!=29: S.add(dst)
                elif o.k=='call':
                    if any(t.opgp(o)[0]>>g&1 for g in S if g!=29): return True
                    S={29}|{g for g in S if 16<=g<=23 or g==30}
                elif o.gd: S.discard(o.gd)
            w,p=t.outs(l)
            if any(p>>g&1 for g in S if g!=29): return True
        return False
    # ---------------------------------------------------------------- local value propagation
    def local(t):
        for l,b in t.B.items():
            val={}; gv={}; N=[]; kc={}      # val: vreg->('k',bits)|('v',vreg)|('f',n)
            def kill(d):
                val.pop(d,None)
                for q in [q for q,v in val.items() if v==('v',d)]: del val[q]
                for q in [q for q,v in kc.items() if v==d]: del kc[q]
                for q in [q for q,v in gv.items() if v==('v',d)]: del gv[q]
            def rs(s):
                v=val.get(s)
                return v[1] if v and v[0]=='v' else s
            def kv(s):
                v=val.get(s); return v[1] if v and v[0]=='k' else None
            def killg(g):
                gv.pop(g,None)
            def killf(n):
                for q in [q for q,v in val.items() if v==('f',n)]: del val[q]
                for q in [q for q,v in gv.items() if v==('f',n)]: del gv[q]
            def setk(o,bits):
                o.k='k'; o.s=[]; o.imm=bits
            for o in b['ops']:
                o.s=[rs(s) for s in o.s]
                k=o.k
                if k in('add','sub','mul','div'):
                    p,q=kv(o.s[0]),kv(o.s[1])
                    if p is not None and q is not None:
                        x,y=bf(p),bf(q)
                        try: setk(o,fb({'add':x+y,'sub':x-y,'mul':x*y,'div':x/y if y else None}[k]))
                        except Exception: pass
                    elif k=='mul':
                        if p==0 or q==0: setk(o,0)
                        elif p==0x3f800000: o.k='mov'; o.s=[o.s[1]]
                        elif q==0x3f800000: o.k='mov'; o.s=[o.s[0]]
                        elif p==0xbf800000: o.k='neg'; o.s=[o.s[1]]
                        elif q==0xbf800000: o.k='neg'; o.s=[o.s[0]]
                    elif k=='add':
                        if p in(0,0x80000000): o.k='mov'; o.s=[o.s[1]]
                        elif q in(0,0x80000000): o.k='mov'; o.s=[o.s[0]]
                    elif k=='sub':
                        if q==0: o.k='mov'; o.s=[o.s[0]]
                        elif p==0: o.k='neg'; o.s=[o.s[1]]
                elif k in('neg','abs') and kv(o.s[0]) is not None:
                    v=kv(o.s[0]); setk(o,v^0x80000000 if k=='neg' else v&0x7fffffff)
                elif k=='mtc':
                    v=gv.get(o.gs)
                    if v:
                        if v[0]=='k': o.k='k'; o.imm=v[1]; o.gs=None
                        elif v[0]=='f': o.k='movf'; o.x=v[1]; o.gs=None
                        elif v[0]=='v': o.k='mov'; o.s=[v[1]]; o.gs=None
                if o.k=='mov' and kv(o.s[0]) is not None: setk(o,kv(o.s[0]))
                # effects on GPR/FPR facts
                if o.k=='raw' or o.k=='call':
                    w=o.w; op_=w>>26
                    if o.k=='call': gv.clear(); [val.pop(q) for q in [q for q,v in val.items() if v[0]=='f']]
                    else:
                        u,d=rud(w); nv=None; fm=(w>>21)&31
                        if op_==0x11 and fm==4 and w&0x7ff==0 and gv.get((w>>16)&31,(0,))[0]=='v':   # mtc1 rt,fs from vreg
                            o.k='movt'; o.x=(w>>11)&31; o.s=[gv[(w>>16)&31][1]]; 
                        if op_==0x11 and fm==0 and w&0x7ff==0: nv=((w>>16)&31,('f',(w>>11)&31))
                        elif op_==0xf and o.a not in t.c.relset: nv=((w>>16)&31,('k',(w&0xffff)<<16))
                        elif op_ in(0xd,9) and o.a not in t.c.relset:
                            r=(w>>21)&31; pv=('k',0) if r==0 else gv.get(r)
                            if pv and pv[0]=='k': nv=((w>>16)&31,('k',(pv[1]|(w&0xffff)) if op_==0xd else (pv[1]+sx(w&0xffff))&0xffffffff))
                        elif op_==0 and w&0x3f in(0x21,0x25) :
                            r1,r2=(w>>21)&31,(w>>16)&31
                            if r2==0 and gv.get(r1): nv=((w>>11)&31,gv[r1])
                            if r1==0 and gv.get(r2): nv=((w>>11)&31,gv[r2])
                            if r1==0 and r2==0: nv=((w>>11)&31,('k',0))
                        for g in range(32):
                            if d>>g&1: killg(g)
                        for n in range(32):
                            if d>>(32+n)&1: killf(n)
                        if nv and nv[0]!=0: gv[nv[0]]=nv[1]
                elif o.k=='mfc':
                    killg(o.gd); v=val.get(o.s[0])
                    gv[o.gd]=('v',o.s[0]) if not v else (v if v[0]!='v' else v)
                elif o.k=='mfcc': killg(o.gd)
                for d in o.d: kill(d)
                if o.k=='k':
                    if o.imm in kc and kc[o.imm]!=o.d[0] and o.imm!=0 or (o.imm in kc and kc[o.imm]!=o.d[0]):
                        val[o.d[0]]=('k',o.imm)
                        o.k='mov'; o.s=[kc[o.imm]]; 
                    else: val[o.d[0]]=('k',o.imm); kc[o.imm]=o.d[0]
                elif o.k=='mov' and o.s[0]!=o.d[0]: val[o.d[0]]=('v',o.s[0])
                elif o.k=='movf': val[o.d[0]]=('f',o.x)
                N.append(o)
            b['ops']=N
            if b['term'].get('s'): b['term']['s']=[rs(s) for s in b['term']['s']]
    # ---------------------------------------------------------------- webs
    def webs(t):
        """rename variables into webs (union-find over reaching defs)"""
        var=set(); 
        for b in t.B.values():
            for o in b['ops']: var|=set(o.d)|set(o.s)
            var|=set(b['term'].get('s') or ())
        defs=[]; bydef=collections.defaultdict(list)
        for v in var: bydef[v].append(len(defs)); defs.append((v,None))     # undef pseudo def
        und=dict((v,bydef[v][0]) for v in var)
        dnum={}
        for l,b in t.B.items():
            for i,o in enumerate(b['ops']):
                for d in o.d: bydef[d].append(len(defs)); dnum[id(o),d]=len(defs); defs.append((d,o))
        mask={v:sum(1<<i for i in L) for v,L in bydef.items()}
        gen={}; kil={}
        for l,b in t.B.items():
            g=0; kk=0
            for o in b['ops']:
                for d in o.d: g=(g&~mask[d])|(1<<dnum[id(o),d]); kk|=mask[d]
            gen[l]=g; kil[l]=kk
        IN={l:0 for l in t.B}; IN[t.entry]=sum(1<<i for i in und.values()); OUT={l:gen[l]|(IN[l]&~kil[l]) for l in t.B}
        pred=collections.defaultdict(list)
        for l in t.B:
            for s in t.succs(l): pred[s].append(l)
        wl=list(t.B); ins=set(wl)
        while wl:
            l=wl.pop(0); ins.discard(l); v=IN[t.entry] if l==t.entry and not pred[l] else (sum(1<<i for i in und.values()) if l==t.entry else 0)
            for p in pred[l]: v|=OUT[p]
            IN[l]=v; o=gen[l]|(v&~kil[l])
            if o!=OUT[l]:
                OUT[l]=o
                for s in t.succs(l):
                    if s not in ins: ins.add(s); wl.append(s)
        par=list(range(len(defs)))
        def fd(x):
            while par[x]!=x: par[x]=par[par[x]]; x=par[x]
            return x
        useof=[]
        for l,b in t.B.items():
            cur=IN[l]
            def use(v):
                m=cur&mask[v]
                if m==0: m=1<<und[v]
                r=None; base=None
                while m:
                    i=(m&-m).bit_length()-1; m&=m-1
                    if base is None: base=fd(i)
                    else: par[fd(i)]=base; base=fd(base)
                return base
            for o in b['ops']:
                o_u=[(s,use(s)) for s in o.s]; useof.append((o,o_u))
                for d in o.d: cur=(cur&~mask[d])|(1<<dnum[id(o),d])
            if b['term'].get('s'): useof.append((b['term'],[(s,use(s)) for s in b['term']['s']]))
        t.wdefs=collections.defaultdict(list); 
        name=lambda i:fd(i)
        realdef=set()
        for i,(v,o) in enumerate(defs):
            if o is not None: realdef.add(fd(i)); t.wdefs[fd(i)].append(o)
        t.undef=set(fd(i) for i in und.values())-realdef
        for o,L in useof:
            R=[fd(u) for s,u in L]
            if isinstance(o,Op): o.s=R
            else: o['s']=R
        for l,b in t.B.items():
            for o in b['ops']: o.d=[fd(dnum[id(o),d]) for d in o.d]
        t.nweb=len(defs)
    def uses(t):
        U=collections.defaultdict(list)
        for l,b in t.B.items():
            for o in b['ops']:
                for s in o.s: U[s].append(o)
            for s in b['term'].get('s') or (): U[s].append(b['term'])
        return U
    def fuse(t):
        """short -> float: vs2i/vi2f chains on loaded words or GPRs"""
        for l,b in t.B.items():
            for o in b['ops']:
                if o.k!='cvt': continue
                D1=t.wdefs[o.s[0]]
                if o.s[0] in t.undef or len(D1)!=1 or D1[0].k not in('shl16','himask','mov'): continue
                h=D1[0]
                while h.k=='mov':
                    q=t.wdefs[h.s[0]]
                    if len(q)!=1: break
                    h=q[0]
                if h.k not in('shl16','himask'): continue
                src=h.s[0]; q=t.wdefs[src]
                if len(q)!=1 or q[0].k not in('ld','mtc'): continue
                q=q[0]; part=0 if h.k=='shl16' else 1
                # result = cvt(short<<16) ; multiply follows: find it
                key=(id(q),part)
                nw=t.newweb()
                n=Op('ldh',[nw],(),base=q.base,off=q.off+2*part,a=q.a) if q.k=='ld' else Op('mtch',[nw],(),gs=q.gs,x=part)
                for bb in t.B.values():
                    for i,z in enumerate(bb['ops']):
                        if z is q: bb['ops'].insert(i+1,n); break
                    else: continue
                    break
                t.wdefs[nw].append(n); o.s=[nw]; o.x='h'      # cvt of plain short; needs *65536
        # half floats straight from memory
        for l,b in t.B.items():
            for o in [o for o in b['ops'] if o.k=='h2f']:
                src=o.s[0]; q=t.wdefs[src]
                while len(q)==1 and q[0].k=='mov' and src not in t.undef: src=q[0].s[0]; q=t.wdefs[src]
                if src not in t.undef and len(q)==1 and q[0].k=='mtc':
                    q=q[0]; nw=t.newweb(); n=Op('h2fg',[nw],(),gs=q.gs,x=o.x,a=q.a)
                    for bb in t.B.values():
                        for i,z in enumerate(bb['ops']):
                            if z is q: bb['ops'].insert(i+1,n); break
                        else: continue
                        break
                    t.wdefs[nw].append(n); o.k='mov'; o.s=[nw]; o.x=None; t.repl[o.d[0]]=nw if len(t.wdefs[o.d[0]])==1 else t.repl.get(o.d[0],o.d[0]); continue
                if src in t.undef or len(q)!=1 or q[0].k!='ld' or q[0].base in('sl','vf',0): continue
                q=q[0]; nw=t.newweb(); n=Op('ldhf',[nw],(),base=q.base,off=q.off+2*o.x,a=q.a)
                for bb in t.B.values():
                    for i,z in enumerate(bb['ops']):
                        if z is q: bb['ops'].insert(i+1,n); break
                    else: continue
                    break
                t.wdefs[nw].append(n); o.k='mov'; o.s=[nw]; o.x=None; t.repl[o.d[0]]=nw if len(t.wdefs[o.d[0]])==1 else t.repl.get(o.d[0],o.d[0])
        U=t.uses()
        for l,b in t.B.items():
            N=[]
            for o in b['ops']:
                N.append(o)
                if o.k=='cvt' and o.x=='h':
                    us=U[o.d[0]]
                    ok=all(isinstance(u,Op) and u.k=='mul' for u in us) and us
                    if ok:
                        for u in us:
                            j=1 if u.s[0]==o.d[0] else 0; kd=t.wdefs[u.s[j]]
                            while len(kd)==1 and kd[0].k=='mov': kd=t.wdefs[kd[0].s[0]]
                            if not(kd and all(z.k=='k' and z.imm==kd[0].imm for z in kd)): raise Fail('fuse mul')
                            bits=fb(bf(kd[0].imm)*65536.0); nw=t.newweb(); kk=Op('k',[nw],imm=bits); t.wdefs[nw].append(kk); u.s[j]=nw; u.x=('kins',kk)
                    else:
                        nw=t.newweb(); kk=Op('k',[nw],imm=fb(65536.0)); t.wdefs[nw].append(kk); d=o.d[0]; m=t.newweb(); o.d=[m]; t.wdefs[m]=[o]
                        N.append(kk); mu=Op('mul',[d],[m,nw]); t.wdefs[d]=[z if z is not o else mu for z in t.wdefs[d]]; N.append(mu)
            b['ops']=N
        for l,b in t.B.items():
            N=[]
            for o in b['ops']:
                if o.k=='mul' and isinstance(o.x,tuple) and o.x[0]=='kins': N.append(o.x[1]); o.x=None
                N.append(o)
            b['ops']=N
        # share identical constants inside a block
        for l,b in t.B.items():
            kc={}
            for o in b['ops']:
                o.s=[t.repl.get(s,s) for s in o.s]
                if o.k=='k' and len(t.wdefs[o.d[0]])==1:
                    if o.imm in kc: t.repl[o.d[0]]=kc[o.imm]
                    else: kc[o.imm]=o.d[0]
    def newweb(t): t.nweb+=1; return t.nweb-1
    # ---------------------------------------------------------------- liveness
    CLOBF=sum(1<<i for i in range(20))
    def opgp(t,o):
        """phys (use,def,kill) of op in gen masks"""
        k=o.k
        if k=='raw': u,d=rud(o.w); return u,d
        if k=='movt': return 0,FP(o.x)
        if k=='movf': return FP(o.x),0
        if k=='stg': return GP(o.gs)|(GP(o.base) if o.base not in('sl','vf') else 0),0
        if k=='cpy': return GP(o.base)|GP(o.x[0]),0
        if k=='stk': return GP(o.base),0
        if k=='ldg': return (GP(o.base) if o.base not in('sl','vf') else 0),GP(o.gd)
        if k in('ld','st','ldh','ldhf') and o.base in('sl','vf'): return 0,0
        if k in('ld','st','ldh','ldhf'): return (GP(o.base) if o.base else 0),0
        if k in('mtc','mtch','h2fg'): return GP(o.gs),0
        if k in('mfc','mfcc'): return 0,GP(o.gd)
        if k=='call':
            dl=o.x['delay']; u2=d2=0
            if dl: u2,d2=rud(dl[1])
            if o.x['tgt'] is None: u,d=rud(o.w); u|=STDUSE; d=CKILL
            else:
                c=o.x['tgt']
                if c in t.c.G.gk and not(0x36e000<=c<CAVE): u=t.c.G.UE[c]; d=t.c.G.MU[c]|GP(31)
                else: u,d=STDUSE,CKILL
            if o.x['tgt'] not in t.c.frag: u&=~t.CSF
            return (u&~d2)|u2,d|d2
        return 0,0
    def termgp(t,T_):
        u=d=0; k=T_['k']
        if k in('br','jtab','ret'): u,d=rud(T_['w'])
        if k=='tail':
            c=T_['t']; u=t.exitlive()|(t.c.G.UE[c] if c in t.c.G.gk and not(0x36e000<=c<CAVE) else STDUSE)
        if T_.get('d'):
            u2,d2=rud(T_['d'][1]); u|=u2; d=(d|d2)
        return u,d
    def exitlive(t): return t.c.exitlive(t.e)
    def live(t):
        order=list(t.B); INw={l:0 for l in t.B}; INp={l:0 for l in t.B}
        ex=t.exitlive()
        def outs(l):
            T_=t.B[l]['term']; w=p=0
            for s in t.succs(l): w|=INw[s]; p|=INp[s]
            if T_['k'] in('ret','tail','fall'): p|=ex
            if T_['k']=='fall': p|=STDUSE
            for s in T_.get('s') or (): w|=1<<s
            u,d=t.termgp(T_)
            if T_['k']=='br' and T_.get('d'):
                bu,bd=rud(T_['w']); du,dd=rud(T_['d'][1]); p=(p&~dd)|du|bu
            elif T_['k']=='br' and T_.get('likely'): p|=rud(T_['w'])[0]
            else:
                p=(p&~d)|u
            return w,p
        ch=True
        while ch:
            ch=False
            for l in reversed(order):
                w,p=outs(l)
                for o in reversed(t.B[l]['ops']): w,p=t.back(o,w,p)
                if (w,p)!=(INw[l],INp[l]): INw[l],INp[l]=w,p; ch=True
        t.INw,t.INp,t.outs=INw,INp,outs
    nodead=False; CSF=0; CS=False
    def dead(t,o,w,p):
        if t.nodead: return False
        if o.k in PURE: return not any(w>>d&1 for d in o.d)
        if o.k=='cmovn': return not any(w>>d&1 for d in o.d)
        if o.k=='keep': return not any(w>>d&1 for d in o.d)
        if o.k in('mfc','mfcc','ldg'): return not p&GP(o.gd)
        if o.k=='raw' and o.a not in t.c.relset:
            q=o.w>>26
            if (q==0x11 and (o.w>>21)&31==0) or q in(0xf,0xd) or (q==9 and (o.w>>21)&31==0):
                u,d=rud(o.w); return d and not p&d
        return False
    def back(t,o,w,p):
        if t.dead(o,w,p): return w,p
        for d in o.d: w&=~(1<<d)
        for s in o.s: w|=1<<s
        u,d=t.opgp(o); p=(p&~d)|u
        return w,p
    def dce(t):
        n=0
        t.live()
        for l,b in t.B.items():
            w,p=t.outs(l); N=[]
            for o in reversed(b['ops']):
                if t.dead(o,w,p): n+=1; continue
                w,p=t.back(o,w,p); N.append(o)
            b['ops']=N[::-1]
        return n
    # ---------------------------------------------------------------- allocation
    def alloc(t):
        for rnd in range(12):
            t.live(); adj=collections.defaultdict(set); forb=collections.defaultdict(int); pref=collections.defaultdict(list); cost=collections.defaultdict(float)
            allw=set()
            depth=t.loopdepth()
            for l,b in t.B.items():
                w,p=t.outs(l); wt=t.weight(l,depth)
                fp=lambda p:(p>>32)&0xffffffff
                T_=b['term']
                # webs live into the terminator interfere with nothing defined there except delay slot FPR defs
                if T_.get('d'):
                    dd=(rud(T_['d'][1])[1]>>32)&0xffffffff
                    if dd:
                        ww=0
                        for s in t.succs(l): ww|=t.INw[s]
                        for s in T_.get('s') or (): ww|=1<<s
                        t.each(ww,lambda x: forb.__setitem__(x,forb[x]|dd))
                for s in T_.get('s') or (): cost[s]+=wt; allw.add(s)
                for o in reversed(b['ops']):
                    src=None
                    if o.k=='mov': src=o.s[0]
                    cl=0; u,dm=t.opgp(o); cl=(dm>>32)&0xffffffff
                    if o.k=='call': cl|=T.CLOBF
                    lw=w; lp=(p>>32)&0xffffffff
                    if cl:
                        q=lw
                        if o.k=='movt': q&=~(1<<o.s[0])
                        t.each(q,lambda x: forb.__setitem__(x,forb[x]|cl))
                    for d in o.d:
                        allw.add(d); cost[d]+=wt
                        m=lw&~(1<<d)
                        if src is not None: m&=~(1<<src); 
                        for d2 in o.d: m|=1<<d2
                        m&=~(1<<d)
                        t.each(m,lambda x:(adj[d].add(x),adj[x].add(d)))
                        fl=lp
                        if o.k=='movf': fl&=~(1<<o.x)
                        forb[d]|=fl
                    if src is not None and o.d[0]!=src: pref[o.d[0]].append(src); pref[src].append(o.d[0])
                    if o.k=='movf': pref[o.d[0]].append(('f',o.x))
                    if o.k=='movt': pref[o.s[0]].append(('f',o.x))
                    for s in o.s: cost[s]+=wt; allw.add(s)
                    # early clobber
                    if o.k in('sel','cmov','cmovn','keep','h2f'):
                        for i,d in enumerate(o.d):
                            conf=list(o.s)
                            if o.k=='sel': conf=[s for s in conf if s!=o.s[1]]
                            elif o.k in('cmov','cmovn'):
                                nv=o.x['nv']; O_=o.s[nv+i]
                                oth=[s for j,s in enumerate(o.s[:2*nv]) if j%nv!=i]
                                conf=[s for s in conf if s!=O_]+[s for s in oth if s==O_]
                            for s in conf:
                                if s!=d: adj[d].add(s); adj[s].add(d)
                        if o.k=='sel': pref[o.d[0]].append(o.s[1])
                        if o.k in('cmov','cmovn'):
                            nv=o.x['nv']
                            for i in range(nv): pref[o.d[i]].append(o.s[nv+i])
                    w,p=t.back(o,w,p)
                    # uses vs physical live-through: a web live here conflicts with live phys FPRs
                # phys live conflicts: second sweep
                w,p=t.outs(l); 
                fl=(p>>32)&0xffffffff
                t.each(w,lambda x: forb.__setitem__(x,forb[x]|fl))
                for o in reversed(b['ops']):
                    w0=w; w,p=t.back(o,w,p); fl=(p>>32)&0xffffffff
                    if o.k=='movf': pass
                    t.each(w,lambda x: forb.__setitem__(x,forb[x]|fl))
            for x in list(allw):
                adj[x].discard(x)
            # color
            avail={x:32-bin(forb[x]).count('1') for x in allw}
            deg={x:len(adj[x]) for x in allw}; rem=set(allw); stack=[]
            low=[x for x in rem if deg[x]<avail[x]]
            while rem:
                x=None
                while low:
                    y=low.pop()
                    if y in rem: x=y; break
                if x is None: x=min(rem,key=lambda q:(q in t.nospill, cost[q]/(deg[q]+1)))
                rem.discard(x); stack.append(x)
                for y in adj[x]:
                    if y in rem:
                        deg[y]-=1
                        if deg[y]==avail[y]-1: low.append(y)
            col={}; spill=[]
            for x in reversed(stack):
                used=forb[x]
                for y in adj[x]:
                    if y in col: used|=1<<col[y]
                fr=[i for i in range(32) if not used>>i&1]
                if not fr: spill.append(x); continue
                ch=None
                for q in pref[x]:
                    c=q[1] if isinstance(q,tuple) else col.get(q)
                    if c is not None and c in fr: ch=c; break
                if ch is None: ch=fr[0]
                col[x]=ch
            if not spill: t.col=col; t.rounds=rnd; return
            for x in spill:
                if x in t.nospill: raise Fail('unspillable')
                t.spill(x)
        raise Fail('alloc rounds')
    def weight(t,l,depth):
        H=t.c.freq
        if H is None: return 8**min(depth[l],4)
        a=t.e if l=='E' else l if isinstance(l,int) else l[1]+4
        return H[a>>2]/max(H[t.e>>2],1e-6)+1e-3*8**min(depth[l],3)
    def csave(t):
        """make the callee-saved FPRs this routine does not touch available (saved only where that pays)"""
        if any(b['term']['k'] in('fall',) for b in t.B.values()): return False
        used=0
        for b in t.B.values():
            for o in b['ops']:
                if o.k=='raw': u,d=rud(o.w); used|=u|d
                if o.k in('movt','movf'): used|=FP(o.x)
                if o.k=='call' and o.x['delay']: u,d=rud(o.x['delay'][1]); used|=u|d
            T_=b['term']
            if T_.get('d'): u,d=rud(T_['d'][1]); used|=u|d
        F=[f for f in range(20,32) if not used&FP(f)]
        if not F: return False
        t.CSF=sum(FP(f) for f in F)
        en=t.B[t.entry]['ops']; i=1 if en and en[0].k=='raw' and en[0].w>>16==0x27bd and en[0].w&0x8000 else 0
        W={}
        for f in F:
            w=t.newweb(); o=Op('movf',[w],x=f); t.wdefs[w]=[o]; W[f]=w; en.insert(i,o)
        for b in t.B.values():
            if b['term']['k'] not in('ret','tail'): continue
            ops=b['ops']; j=len(ops)
            for q,o in enumerate(ops):
                if o.k=='raw' and o.w>>16==0x27bd and not o.w&0x8000: j=q
            for f in F: ops.insert(j,Op('movt',(),[W[f]],x=f))
        return True
    def each(t,m,f):
        while m:
            i=(m&-m).bit_length()-1; m&=m-1; f(i)
    def spill(t,x):
        D=t.wdefs.get(x,[])
        ks=[o for o in D]; rem=bool(ks) and all(o.k=='k' and o.imm==ks[0].imm for o in ks)
        slot=None
        if not rem: slot=t.slots; t.slots+=1
        t.nspill+=1
        for l,b in t.B.items():
            N=[]
            for o in b['ops']:
                if o.k=='mov' and not rem:
                    if x in o.s and x in o.d: continue
                    if x in o.s: o.k='ld'; o.s=[]; o.base='sl'; o.off=4*slot; N.append(o); continue
                    if x in o.d: o.k='st'; o.d=[]; o.base='sl'; o.off=4*slot; o.x=None; N.append(o); continue
                if x in o.s:
                    y=t.newweb(); t.nospill.add(y)
                    N.append(Op('k',[y],imm=ks[0].imm) if rem else Op('ld',[y],base='sl',off=4*slot)); t.wdefs[y]=[N[-1]]
                    o.s=[y if s==x else s for s in o.s]
                if x in o.d:
                    if rem: continue
                    y=t.newweb(); t.nospill.add(y); o.d=[y if d==x else d for d in o.d]; t.wdefs[y]=[o]
                    N.append(o); N.append(Op('st',(),[y],base='sl',off=4*slot)); continue
                N.append(o)
            T_=b['term']
            if x in (T_.get('s') or ()):
                y=t.newweb(); t.nospill.add(y); N.append(Op('k',[y],imm=ks[0].imm) if rem else Op('ld',[y],base='sl',off=4*slot)); t.wdefs[y]=[N[-1]]
                T_['s']=[y if s==x else s for s in T_['s']]
            b['ops']=N
        t.wdefs.pop(x,None)
    def loopdepth(t):
        # approx: back edges in address order
        d={l:0 for l in t.B}; idx={l:i for i,l in enumerate(t.order)}
        for l in t.B:
            for s in t.succs(l):
                if isinstance(s,int) and isinstance(l,int) and s<=l:
                    for q in t.B:
                        if isinstance(q,int) and s<=q<=l: d[q]+=1
        for l in t.B:
            if isinstance(l,tuple): d[l]=d.get(l[1],0)
        return d
    # ---------------------------------------------------------------- driver
    def run(t):
        t.repl={}; t.nospill=set(); t.slots=0; t.nspill=0
        t.rescc()
        if t.FWD: t.memfwd()
        t.local(); t.webs()
        # drop stores of undefined w lanes; undefined elsewhere is garbage
        for b in t.B.values(): b['ops']=[o for o in b['ops'] if not(o.k=='st' and (o.x=='w' or o.base=='vf') and o.s[0] in t.undef)]
        # a fourth lane that only ever holds an unconverted short is garbage as well
        G=set(t.undef); ch=True; cand={d for d,D in t.wdefs.items() if D and all(o.k in('shl16','himask','mov') for o in D)}
        bad={d for d in cand if any(o.k=='mov' and o.s[0] not in cand and o.s[0] not in t.undef for o in t.wdefs[d])}
        while ch:
            ch=False; cand-=bad; bad=set()
            for d in cand:
                if any(o.k=='mov' and o.s[0] not in cand and o.s[0] not in t.undef for o in t.wdefs[d]): bad.add(d); ch=True
        G|=cand
        for b in t.B.values(): b['ops']=[o for o in b['ops'] if not(o.k=='st' and o.x=='w' and o.s[0] in G)]
        t.fuse()
        for b in t.B.values():
            for o in b['ops']: o.s=[t.repl.get(s,s) for s in o.s]
            if b['term'].get('s'): b['term']['s']=[t.repl.get(s,s) for s in b['term']['s']]
        while t.dce(): pass
        if t.LAZY: t.lazy()
        while t.dce(): pass
        t.mem(); t.hoist(); t.sink()
        while t.dce(): pass
        t.copies()
        while t.dce(): pass
        if t.CS: t.CS=t.csave()
        t.alloc(); t.mem()
        while t.dce(): pass
        return t
    LAZY=True
    LZ={'mov','neg','abs','sqrt','add','sub','mul','div','cvt','trunc','k','ld','ldh','ldhf','ldc','h2f','shl16','himask'}
    def lazy(t):
        """test the lanes of a comparison one by one and compute each only when it is reached"""
        n0=0
        for l in list(t.order):
            b=t.B[l]; T_=b['term']
            if T_['k']!='vbr' or T_['mode']=='one' or len(T_['s'])<4: continue
            s=T_['s']; nl=len(s)//2; v=1 if T_['mode']=='any' else 0
            X,Y=(T_['t'],T_['n']) if (T_['mode']=='any')==bool(T_['tf']) else (T_['n'],T_['t'])
            at=t.order.index(l); cur=l; base=dict(k='vbr',fn=T_['fn'],inv=T_['inv'],mode='one',tf=v,cc=0,a=T_['a'],old=False)
            for i in range(nl):
                if i==nl-1:
                    if Y==T_['n']: tm=dict(base,t=X,n=Y,s=s[2*i:2*i+2])
                    else: tm=dict(base,t=Y,n=X,tf=1-v,s=s[2*i:2*i+2])
                else: nx=('V',l if isinstance(l,int) else l[1],n0); n0+=1; tm=dict(base,t=X,n=nx,s=s[2*i:2*i+2])
                if cur==l: b['term']=tm
                else: t.B[cur]=dict(ops=[],term=tm); at+=1; t.order.insert(at,cur)
                cur=nx if i<nl-1 else None
        pred=collections.Counter(s for l in t.B for s in t.succs(l))
        for _ in range(8):
            t.live(); U=t.uses(); mv=0; pos={}
            for l in t.order:
                b=t.B[l]; T_=b['term']
                if T_['k'] not in('br','vbr') or T_.get('likely'): continue
                su=t.succs(l)
                if len(su)!=2 or su[0]==su[1] or any(t.B[s].get('ph') for s in su): continue
                ops=b['ops']; i=len(ops)-1; tu=set(T_.get('s') or ()); used=set(tu); defd=set(); stores=[]; gd=0; call=False
                dl=T_.get('d')
                if dl:
                    gd|=rud(dl[1])[1]
                    if dl[1]>>26 in(0x28,0x29,0x2a,0x2b,0x2e,0x39): stores.append(Op('raw',w=dl[1],a=dl[0]))
                heads={s:[] for s in su}
                while i>=0:
                    o=ops[i]; ok=False
                    if o.k in t.LZ and len(o.d)==1 and len(t.wdefs[o.d[0]])==1 and o.d[0] not in used and not set(o.s)&defd:
                        d=o.d[0]; L=[s for s in su if t.INw[s]>>d&1 or any(d in q.s for q in heads[s])]
                        if len(L)==1 and pred[L[0]]==1 and L[0]!=t.entry and L[0]!=l:
                            ok=True
                            if o.k in('ld','ldh','ldhf'):
                                if call or (o.base not in('sl','vf',0) and gd>>o.base&1) or any(t.alias(o,q) for q in stores): ok=False
                    if ok: heads[L[0]].insert(0,o); ops.pop(i); mv+=1; i-=1; continue
                    used|=set(o.s); defd|=set(o.d); gd|=t.opgp(o)[1]
                    if o.k=='call': call=True
                    if o.k in('st','stg','stk','cpy') or (o.k=='raw' and o.w>>26 in(0x28,0x29,0x2a,0x2b,0x2e,0x39)):
                        q=o
                        if o.k=='cpy': q=Op('st',base=o.x[0],off=o.x[1])
                        elif o.k=='stk': q=Op('st',base=o.base,off=o.off)
                        stores.append(q)
                    if o.k=='raw' and o.w>>26 in(0x3a,0x3e,0x35,0x3d): call=True
                    i-=1
                for s in su: t.B[s]['ops'][:0]=heads[s]
            if not mv: break
    def mem(t):
        """GPR stores/loads that only pass through an FPR"""
        for l,b in t.B.items():
            src={}; ldv={}
            for o in b['ops']:
                if o.k=='st' and o.base!='vf' and o.s[0] in src: o.k='stg'; o.gs=src[o.s[0]]; o.s=[]
                elif o.k=='mfc' and o.s[0] in ldv: q=ldv[o.s[0]]; o.k='ldg'; o.base,o.off=q.base,q.off; o.s=[]
                u,d=t.opgp(o); g=d&0xffffffff
                if g:
                    for v in [v for v,r in src.items() if g>>r&1]: del src[v]
                    for v in [v for v,q in ldv.items() if q.base not in('sl','vf') and g>>q.base&1]: del ldv[v]
                if o.k in('st','stg','stk','cpy','call') or (o.k=='raw' and (o.w>>26) in(0x28,0x29,0x2a,0x2b,0x2e,0x39)): ldv={}
                if o.k=='call': src={}
                for x in o.d: src.pop(x,None); ldv.pop(x,None)
                if o.k=='mtc': src[o.d[0]]=o.gs
                if o.k=='ld' and o.base not in(0,'vf'): ldv[o.d[0]]=o
    def copies(t):
        """words that are only moved or constant go through a GPR"""
        U=t.uses()
        for l,b in t.B.items():
            N=[]; ops=b['ops']; i=0
            while i<len(ops):
                o=ops[i]
                if o.k=='ld' and o.base not in('sl','vf',0) and i+1<len(ops):
                    q=ops[i+1]; d=o.d[0]
                    if q.k=='st' and q.base not in('sl','vf',0) and q.s==[d] and len(t.wdefs.get(d,()))==1 and len(U[d])==1:
                        N.append(Op('cpy',base=o.base,off=o.off,x=(q.base,q.off),a=o.a)); i+=2; continue
                if o.k=='st' and o.base not in('sl','vf',0):
                    D=t.wdefs.get(o.s[0],())
                    if D and o.s[0] not in t.undef and all(q.k=='k' and q.imm==D[0].imm for q in D) and (D[0].imm==0 or len(U[o.s[0]])==1):
                        N.append(Op('stk',base=o.base,off=o.off,imm=D[0].imm,a=o.a)); i+=1; continue
                N.append(o); i+=1
            b['ops']=N
    def hoist(t):
        # constants out of call-free loops
        idx={l:i for i,l in enumerate(t.order)}; loops=[]
        for l in t.B:
            if not isinstance(l,int): continue
            for h in t.succs(l):
                if isinstance(h,int) and h<=l:
                    body={q for q in t.B if q!='E' and h<=(q if isinstance(q,int) else q[1])<=l}
                    loops.append((l-h,h,body))
        loops.sort(key=lambda z:z[0]); merged={}
        for sz,h,body in loops: merged[h]=merged.get(h,set())|body
        L=sorted(merged.items(),key=lambda z:len(z[1]))
        for h,body in L:
            if any(o.k=='call' for q in body for o in t.B[q]['ops']): continue
            pre=[p for p in t.B if h in t.succs(p) and p not in body]
            if len(pre)!=1: continue
            # no side entries
            if any(s in body and s!=h for p in t.B if p not in body for s in t.succs(p)): continue
            P_=t.B[pre[0]]['ops']; have={o.imm:o.d[0] for o in P_ if o.k=='k' and len(t.wdefs[o.d[0]])==1}
            mp={}
            for q in body:
                N=[]
                for o in t.B[q]['ops']:
                    if o.k=='k' and len(t.wdefs[o.d[0]])==1:
                        if o.imm in have: mp[o.d[0]]=have[o.imm]
                        else: have[o.imm]=o.d[0]; P_.append(o)
                        continue
                    N.append(o)
                t.B[q]['ops']=N
            if mp:
                for b in t.B.values():
                    for o in b['ops']: o.s=[mp.get(s,s) for s in o.s]
                    if b['term'].get('s'): b['term']['s']=[mp.get(s,s) for s in b['term']['s']]
    @staticmethod
    def alias(ld,st):
        """may the store touch the loaded word?"""
        if ld.ln is not None and st.ln is not None and ld.ln!=st.ln: return False
        lo,ln=ld.off,2 if ld.k in('ldh','ldhf') else 4
        if st.k in('st','stg'): b,o,n=st.base,st.off,4
        else:
            w=st.w; b,o=(w>>21)&31,sx(w&0xffff); n={0x28:1,0x29:2,0x2b:4,0x39:4}.get(w>>26,8)
            if n==8: o-=4
        if b=='sl' or ld.base=='sl': return b==ld.base and o==lo
        if b=='vf' or ld.base=='vf': return b==ld.base and o==lo
        if b==ld.base: return not(o+n<=lo or lo+ln<=o)
        return True
    def sink(t):
        for l,b in t.B.items():
            ops=b['ops']; i=len(ops)-1
            while i>=0:
                o=ops[i]
                if o.k in('ld','ldh','ldhf','k','vrd','movf') and len(o.d)==1:
                    d=o.d[0]; j=i+1; 
                    while j<len(ops):
                        q=ops[j]
                        if d in q.s or d in q.d: break
                        if o.k=='vrd' and q.k in('call','keep','vwr'): break
                        if o.k=='movf':
                            u,dd=t.opgp(q)
                            if dd&FP(o.x) or q.k=='call': break
                        if o.k in('ld','ldh','ldhf'):
                            if q.k=='call': 
                                break
                            if (q.k in('st','stg') or (q.k=='raw' and q.w>>26 in(0x28,0x29,0x2a,0x2b,0x2e,0x39))) and t.alias(o,q): break
                            if o.base not in('sl','vf',0) and t.opgp(q)[1]&GP(o.base): break
                        j+=1
                    if j-1>i and (j<len(ops)): ops.insert(j,o); ops.pop(i)
                i-=1
