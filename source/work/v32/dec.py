"""VFPU decoder: word -> dict(op, n, d, s, t, ...). Raises NotImplementedError on anything unknown."""
from img import *
def dec(w):
    o=w>>26; vd=w&0x7f; vs=(w>>8)&0x7f; vt=(w>>16)&0x7f; n=1+((w>>7)&1)+2*((w>>15)&1); rs=(w>>21)&31; rt=(w>>16)&31
    V=vregs
    def r(op,d=(),s=(),t=(),**k): return dict(op=op,n=n,d=list(d),s=list(s),t=list(t),w=w,**k)
    if w==0xffff0000: return r('vflush')
    if (w>>16)==0xffff: return r('vflush')
    if o==0x12:
        f=rs
        if f==3 and (w&0xff80)==0: return r('mfv',s=[ (w&3)+(w&0x1c)+(((w>>5)&3)*32)],gd=rt)
        if f==7 and (w&0xff80)==0: return r('mtv',d=[ (w&3)+(w&0x1c)+(((w>>5)&3)*32)],gs=rt)
        if f==3: return r('mfvc',c=w&0x7f,gd=rt)
        if f==7: return r('mtvc',c=w&0x7f,gs=rt)
        if f==8: return r('bv',tf=(w>>16)&1,likely=(w>>17)&1,cc=(w>>18)&7,off=sx(w&0xffff))
    if o in (0x32,0x3a):
        v=((w>>16)&0x1f)|((w&3)<<5); reg=(v&3)+(v&0x1c)+((v>>5)&3)*32
        return r('lvs' if o==0x32 else 'svs',**{('d' if o==0x32 else 's'):[reg]},base=rs,off=sx(w&0xfffc))
    if o in (0x36,0x3e,0x35,0x3d):
        v=((w>>16)&0x1f)|((w&1)<<5); q=V(v,4); off=sx(w&0xfffc)
        if o==0x36: return r('lvq',d=q,base=rs,off=off)
        if o==0x3e: return r('svq',s=q,base=rs,off=off)
        return r({(0x35,0):'lvlq',(0x35,1):'lvrq',(0x3d,0):'svlq',(0x3d,1):'svrq'}[o,(w>>1)&1],d=q if o==0x35 else (),s=q,base=rs,off=off)
    sub=(w>>23)&7
    if o==0x18:
        nm={0:'vadd',1:'vsub',7:'vdiv'}.get(sub)
        if nm: return r(nm,V(vd,n),V(vs,n),V(vt,n))
    if o==0x19:
        if sub==0: return r('vmul',V(vd,n),V(vs,n),V(vt,n))
        if sub==1: return r('vdot',V(vd,1),V(vs,n),V(vt,n))
        if sub==2: return r('vscl',V(vd,n),V(vs,n),V(vt,1))
        if sub==4: return r('vhdp',V(vd,1),V(vs,n),V(vt,n))
    if o==0x1b:
        if sub==0: return r('vcmp',(),V(vs,n),V(vt,n),cond=w&15)
        if sub==2: return r('vmin',V(vd,n),V(vs,n),V(vt,n))
        if sub==3: return r('vmax',V(vd,n),V(vs,n),V(vt,n))
    if o==0x37:
        k=(w>>24)&3
        if k<3: return r('vpfx',which=k,data=w&0xfffff)
        if (w>>23)&1==0: return r('viim',V(vt,1),imm=sx(w&0xffff))
        return r('vfim',V(vt,1),half=w&0xffff)
    if o==0x34:
        a=(w>>21)&31; b=(w>>16)&31
        if a==0:
            nm={0:'vmov',1:'vabs',2:'vneg',4:'vsat0',5:'vsat1',16:'vrcp',17:'vrsq',18:'vsin',19:'vcos',20:'vexp2',21:'vlog2',22:'vsqrt',23:'vasin',24:'vnrcp',26:'vnsin',28:'vrexp2'}.get(b)
            if nm: return r(nm,V(vd,n),V(vs,n))
            if b==3: return r('vidt',V(vd,n),idoff=vd&3)
            if b==6: return r('vzero',V(vd,n))
            if b==7: return r('vone',V(vd,n))
        if a==1:
            if b==0x12: return r('vf2h',V(vd,max(1,n//2)) if n in(2,4) else (),V(vs,n))
            if b==0x13: return r('vh2f',V(vd,2*n) if n<=2 else (),V(vs,n))
            if b==0x1b and n<=2: return r('vs2i',V(vd,2*n),V(vs,n))
        if a==2:
            if b==4: return r('vocp',V(vd,n),V(vs,n))
            if b==6: return r('vfad',V(vd,1),V(vs,n))
            if b==7: return r('vavg',V(vd,1),V(vs,n))
        if a==3: return r('vcst',V(vd,n),k=b)
        if a in (16,17,18,19): return r('vf2i',V(vd,n),V(vs,n),mode='nzud'[a-16],imm=b)
        if a==20: return r('vi2f',V(vd,n),V(vs,n),imm=b)
        if a==21: return r('vcmov',V(vd,n),V(vs,n),V(vd,n),tf=(w>>19)&1,cc=(w>>16)&7)
    if o==0x3c:
        top=(w>>23)&7
        if top==0: S,T=mregs(vs,n),mregs(vt,n); return r('vmmul',list(mregs(vd,n).values()),list(S.values()),list(T.values()),D=mregs(vd,n),S=S,T=T)
        if top in (1,2,3):
            N=top+1; hom=(n!=N); 
            if hom and n!=N-1: raise NotImplementedError('vtfm %08x'%w)
            S=mregs(vs,N); tv=V(vt,N)[:N-1 if hom else N]
            return r('vtfm',V(vd,N),list(S.values()),tv,S=S,N=N,hom=hom)
        if top==5: return r('vcrsp' if n==3 else 'vqmul',V(vd,n),V(vs,n),V(vt,n))
        if top==7:
            if (w>>21)&3==0:
                b=(w>>16)&15
                if b==0: S,D=mregs(vs,n),mregs(vd,n); return r('vmmov',list(D.values()),list(S.values()),D=D,S=S)
                if b==3: D=mregs(vd,n); return r('vmidt',list(D.values()),D=D)
                if b==6: D=mregs(vd,n); return r('vmzero',list(D.values()),D=D)
            if (w>>21)&3==1: return r('vrot',V(vd,n),V(vs,1),imm=(w>>16)&31)
        if top==4: S,D=mregs(vs,n),mregs(vd,n); return r('vmscl',list(D.values()),list(S.values()),V(vt,1),D=D,S=S)
    raise NotImplementedError('%08x'%w)
def lanes(x):
    """list of (dreg,[srcs]) for pure ops, or None for ops with side effects / non register results"""
    op=x['op']; n=x['n']; d,s,t=x['d'],x['s'],x['t']
    if op in('vadd','vsub','vmul','vdiv','vmin','vmax'): return [(d[i],[s[i],t[i]]) for i in range(n)]
    if op=='vscl': return [(d[i],[s[i],t[0]]) for i in range(n)]
    if op=='vdot': return [(d[0],s+t)]
    if op=='vhdp': return [(d[0],s[:-1]+t)]
    if op in('vmov','vabs','vneg','vsat0','vsat1','vrcp','vrsq','vsin','vcos','vexp2','vlog2','vsqrt','vasin','vnrcp','vnsin','vrexp2','vf2i','vi2f','vocp'): return [(d[i],[s[i]]) for i in range(n)]
    if op in('vidt','vzero','vone','vcst','vfim','viim','vmidt','vmzero'): return [(r,[]) for r in d]
    if op in('vh2f','vs2i'): return [(d[2*i+k],[s[i]]) for i in range(n) for k in(0,1)]
    if op=='vf2h': return [(d[i],[s[2*i],s[2*i+1]]) for i in range(n//2)]
    if op in('vavg','vfad'): return [(d[0],s)]
    if op=='vcrsp': return [(d[i],[s[(i+1)%3],s[(i+2)%3],t[(i+1)%3],t[(i+2)%3]]) for i in range(3)]
    if op=='vmmul': return [(x['D'][a,b],[x['S'][b,k] for k in range(n)]+[x['T'][a,k] for k in range(n)]) for a in range(n) for b in range(n)]
    if op=='vtfm': return [(d[i],[x['S'][i,k] for k in range(x['N'])]+t) for i in range(x['N'])]
    if op in('vmmov',): return [(x['D'][k],[x['S'][k]]) for k in x['D']]
    if op=='vmscl': return [(x['D'][k],[x['S'][k],t[0]]) for k in x['D']]
    if op=='vrot': return [(r,s) for r in d]
    if op in('lvq','lvs','mtv'): return [(r,[]) for r in d]
    return None
