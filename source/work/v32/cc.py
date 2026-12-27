"""compile v32.c (+ thunks) for the PSP and return words + relocations"""
import subprocess,struct,re,sys
FL='-target mipsel-none-elf -march=mips2 -mfp32 -msingle-float -mno-abicalls -fno-pic -G0 -O2 -ffp-contract=off -fno-math-errno -fno-builtin -ffreestanding -fomit-frame-pointer -mstack-alignment=16 -mno-check-zero-division -fno-vectorize -fno-slp-vectorize -fno-asynchronous-unwind-tables -fno-jump-tables -mllvm -disable-mips-delay-filler=false'.split()
def run(*a): subprocess.run(a,check=True)
AFL='-target mipsel-none-elf -march=mips2 -mfp32 -msingle-float -mno-abicalls -fno-pic -Wno-unused-command-line-argument'.split()
def conds(s):
    """only the comparisons that the game itself uses (c.lt, c.le, c.eq)"""
    L=s.split('\n'); o=[]; flip=False
    for l in L:
        m=re.match(r'\s+c\.(\w+)\.s\s+(\S+), (\S+)',l)
        if m:
            assert not flip; k,a,b=m.groups()
            if k in('olt','ole','eq'): l='\tc.%s.s\t%s, %s'%({'olt':'lt','ole':'le','eq':'eq'}[k],a,b)
            elif k in('ult','ule'): l='\tc.%s.s\t%s, %s'%({'ult':'le','ule':'lt'}[k],b,a); flip=True
            elif k=='un' and a==b: l='\tc.eq.s\t%s, %s'%(a,b); flip=True
            else: raise Exception(l)
        elif flip and re.match(r'\s+(bc1[tf]|mov[tf]\.s|mov[tf])\s',l):
            assert 'bc1' in l,l
            l=l.replace('bc1t','bc1X').replace('bc1f','bc1t').replace('bc1X','bc1f'); flip=False
        elif re.match(r'\$BB|\s+(j|b\w*|jr|jal)\s',l): assert not flip,l
        o.append(l)
    assert not flip
    return '\n'.join(o)
def comp(src='/home/claude/v32/v32.c',out='/tmp/v32'):
    run('clang',*FL,'-S',src,'-o',out+'.s')
    s=open(out+'.s').read()
    bad=re.findall(r'\b(ldc1|sdc1|add\.d|mul\.d|cvt\.[sdw]\.d|madd\.s|__\w+)\b',s); assert not bad,set(bad)
    fr=[int(x) for x in re.findall(r'addiu\s+\$(?:sp|29), ?\$(?:sp|29), ?(-?\d+)',s)]; assert all(x%16==0 for x in fr),fr
    s=conds(s); open(out+'.s','w').write(s)
    run('clang',*AFL,'-c',out+'.s','-o',out+'.o')
    return obj(out+'.o')
def obj(fn):
    d=open(fn,'rb').read(); shoff=struct.unpack_from('<I',d,32)[0]; n,=struct.unpack_from('<H',d,48); sx,=struct.unpack_from('<H',d,50)
    S=[struct.unpack_from('<10I',d,shoff+40*i) for i in range(n)]; st=S[sx][4]
    nm=lambda o,b: d[b+o:d.index(b'\0',b+o)].decode()
    N=[nm(s[0],st) for s in S]
    code=bytearray(); base={}
    for i,s in enumerate(S):
        if s[1]==1 and s[2]&2 and s[5] and 'mdebug' not in N[i]:
            while len(code)%max(4,s[8]): code.append(0)
            base[i]=len(code); code+=d[s[4]:s[4]+s[5]]
    while len(code)%4: code.append(0)
    si=[i for i,s in enumerate(S) if s[1]==2][0]; so=S[S[si][6]][4]; sym=[]
    for k in range(S[si][5]//16):
        a,v,z,inf,oth,sh=struct.unpack_from('<IIIBBH',d,S[si][4]+16*k); sym.append((nm(a,so),v,z,inf,sh))
    W=list(struct.unpack('<%dI'%(len(code)//4),code)); R=[]      # (word index, type, kind 'ext'|'int', value)
    for i,s in enumerate(S):
        if s[1] in(9,4) and s[7] in base:
            assert s[1]==9
            hi=[]
            for k in range(s[5]//8):
                o,inf=struct.unpack_from('<II',d,s[4]+8*k); y=sym[inf>>8]; ty=inf&255; at=base[s[7]]+o
                if y[4]==0: assert y[0][:2] in('x_','y_'),y; val=('ext' if y[0][0]=='x' else 'real',int(y[0][2:],16))
                else: val=('int',base[y[4]]+y[1])
                R.append((at//4,ty,val[0],val[1]))
    F={y[0]:base[y[4]]+y[1] for y in sym if y[3]&15==2 and y[4] in base}
    Z={y[0]:y[2] for y in sym if y[3]&15==2}
    for i,b in base.items():
        if not S[i][2]&4: F['ro%d'%i]=b; Z['ro%d'%i]=S[i][5]
    return W,R,F,Z
def linkf(o,pos,at={},real={}):
    """pos: {function: address}; at: {original entry: new entry}; -> {va: word}, [(va,type)]"""
    W,R,F,Z=o; fs=sorted((a,Z[n],n) for n,a in F.items()); out={}; rel=[]
    def loc(off):
        for a,z,n in fs:
            if a<=off<a+z or off==a: return pos[n]+off-a
        raise Exception('outside any function %x'%off)
    for a,z,n in fs:
        for k in range(0,(z+3)&~3,4): out[pos[n]+k]=W[(a+k)//4]
    pend=[]
    for i,ty,k,v in R:
        va=loc(4*i); w=W[i]
        if ty==4:
            if k=='int': t=loc(((w&0x3ffffff)<<2)+v)
            elif k=='real': t=real.get(v,v)
            else: t=v+((w&0x3ffffff)<<2); t=at.get(t,t)
            out[va]=(w&0xfc000000)|((t>>2)&0x3ffffff); rel.append((va,4))
        elif ty==2: raise Exception('data')
        elif ty==5: pend.append((va,w,(k,v))); rel.append((va,5))
        elif ty==6:
            lo=w&0xffff; lo-=(lo&0x8000)<<1; key=(k,v); hs=[q for q in pend if q[2]==key]; assert hs or key in seen,(k,hex(v))
            ad=lambda hh: ((hh<<16)+v+lo) if k=='ext' else loc((hh<<16)+v+lo)
            for q in hs:
                hh=q[1]&0xffff; h=((ad(hh)+0x8000)>>16)&0xffff; out[q[0]]=(q[1]&0xffff0000)|h; seen[key]=(hh,h); pend.remove(q)
            hh,h=seen[key]; A=ad(hh); assert ((A+0x8000)>>16)&0xffff==h,(hex(v),lo)
            out[va]=(w&0xffff0000)|(A&0xffff); rel.append((va,6))
        else: raise Exception(ty)
    assert not pend
    return out,rel
seen={}
if __name__=='__main__':
    o=comp(); print(len(o[0])*4,'bytes',len(o[1]),'relocs'); print({k:(hex(v),o[3][k]) for k,v in o[2].items()}); linkf(o,{n:0x700000+a for n,a in o[2].items()})
    import collections; print(collections.Counter(re.findall(r'^\s+([a-z][\w.]*)',open('/tmp/v32.s').read(),re.M)).most_common(80))
