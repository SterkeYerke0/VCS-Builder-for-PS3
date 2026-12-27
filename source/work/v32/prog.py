"""Whole-program function discovery and VFPU interface analysis."""
from dec import *
R_RA=31
def btarget(va,w): return va+4+4*sx(w&0xffff)
def cinfo(va,w):
    """control-flow class: None or (kind,target,likely)  kinds: br, b, j, jal, jalr, jr, bal"""
    o=w>>26
    if o==2: return ('j',(w&0x3ffffff)<<2,0)
    if o==3: return ('jal',(w&0x3ffffff)<<2,0)
    if o==0:
        f=w&0x3f
        if f==8: return ('jr',(w>>21)&31,0)
        if f==9: return ('jalr',(w>>21)&31,0)
        return None
    if o in (4,5,6,7,20,21,22,23):
        rs,rt=(w>>21)&31,(w>>16)&31
        if o==4 and rs==rt: return ('b',btarget(va,w),0)
        return ('br',btarget(va,w),o>=20)
    if o==1:
        rt=(w>>16)&31
        if rt in (0x10,0x11,0x12,0x13): return ('bal',btarget(va,w),rt>=0x12)
        if rt==1 and (w>>21)&31==0: return ('b',btarget(va,w),0)
        return ('br',btarget(va,w),rt in (2,3))
    if o==0x11 and (w>>21)&31==8: return ('br',btarget(va,w),(w>>17)&1)
    if o==0x12 and (w>>21)&31==8: return ('br',btarget(va,w),(w>>17)&1)
    return None
class Func: pass
class Prog:
    def __init__(s,im,xbases={}):
        s.xbases=xbases; s.xn={0x618d4:11}; s.im=im; s.W=[im.w(a) for a in range(0,TEXT_END,4)]; s.cave={a:im.w(a) for a in range(CAVE,CAVE_END-0x1000,4)}
        s.tables(); ent=set()
        for a in range(0,TEXT_END,4):
            c=cinfo(a,s.W[a>>2])
            if c and c[0]=='jal': ent.add(c[1])
        for a in range(CAVE,CAVE_END-0x1000,4):
            c=cinfo(a,s.cave[a])
            if c and c[0]=='jal': ent.add(c[1])
        s.taken=set()
        tabw=set(x for t in s.tab.values() for x in t[0])
        for r in im.rel:
            if r[2]==2 and r[1] not in tabw and r[4]==0:
                v=im.w(r[1])
                if v<TEXT_END and v%4==0 and r[1]>=0x36ff00: s.taken.add(v)
        for hi,lo,v in s.hilo:
            if 0<v<TEXT_END and v%4==0 and im.w(lo)>>26==9: s.taken.add(v)
        s.ent=set(e for e in ent if 0<=e<TEXT_END or e>=CAVE)|s.taken
        s.F={}; todo=list(s.ent)
        while todo:
            e=todo.pop()
            if e in s.F: continue
            f=s.walk(e); s.F[e]=f
            for t in f.tail:
                if t not in s.F: s.ent.add(t); todo.append(t)
    def w(s,a): return s.W[a>>2] if a<TEXT_END else s.cave.get(a,0)
    def tables(s):
        im=s.im; s.hilo=[]; s.tab={}; pend=[]
        for k,r in enumerate(im.rel):
            if r[2]==5: pend.append(r)
            elif r[2]==6:
                if pend:
                    lo=im.w(r[1])&0xffff
                    for h in pend: s.hilo.append((h[1],r[1],((im.w(h[1])&0xffff)<<16)+sx(lo)+0))
                    lastpend=pend; pend=[]
                else:
                    s.hilo.append((lastpend[-1][1],r[1],((im.w(lastpend[-1][1])&0xffff)<<16)+sx(im.w(r[1])&0xffff)))
        # jump tables: lw rX,lo(rX) ; jr rX
        bases={}
        for hi,lo,v in s.hilo:
            if lo<TEXT_END and im.w(lo)>>26==0x23:
                rt=(im.w(lo)>>16)&31
                for k in (4,8):
                    if im.w(lo+k)==((rt<<21)|8): bases[lo+k]=v
        s.rel32=set(r[1] for r in im.rel if r[2]==2)
        bases.update(s.xbases)
        allb=set(bases.values())
        for jr,b in bases.items():
            ws=[]; a=b
            while a in s.rel32 and im.w(a)<TEXT_END and abs(im.w(a)-jr)<0x10000 and (a==b or a not in allb) and len(ws)<s.xn.get(jr,9999): ws.append(a); a+=4
            s.tab[jr]=(ws,[im.w(x) for x in ws])
    def walk(s,e):
        f=Func(); f.e=e; f.ins=set(); f.succ={}; f.calls={}; f.tail={}; f.icall=set(); f.exits=set(); f.err=None; f.lab=set(); f.fall=None
        todo=[e]
        while todo:
            a=todo.pop()
            while a not in f.ins:
                if not (0<=a<TEXT_END or a>=CAVE): f.err='runaway %x'%a; break
                if a!=e and a in s.ent and a not in f.lab: f.fall=a; break
                if len(f.ins)>20000: f.err='huge %x'%a; todo=[]; break
                f.ins.add(a); w=s.w(a); c=cinfo(a,w)
                if c is None: a+=4; continue
                k,t,l=c; f.ins.add(a+4)
                if k in('br','bal'):
                    if k=='bal': f.calls[a]=t; a+=8; continue
                    f.lab.add(t); todo.append(t); a+=8
                elif k=='b': f.lab.add(t); a=t
                elif k=='j':
                    if t in s.ent and t!=e and not (e<t<e+0x4000 and t in f.ins): f.tail[t]=a; break
                    f.lab.add(t); a=t
                elif k=='jal': f.calls[a]=t; a+=8
                elif k=='jalr': f.icall.add(a); a+=8
                elif k=='jr':
                    if t==31: f.exits.add(a)
                    elif a in s.tab:
                        for x in s.tab[a][1]: f.lab.add(x); todo.append(x)
                    else: f.exits.add(a); f.err='jr reg %x'%a
                    break
        f.lo=min(f.ins); f.hi=max(f.ins)+4
        return f
