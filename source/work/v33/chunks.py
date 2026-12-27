import struct,re,collections
def chunks(D):
    """every relocatable chunk {ident,shrink,fileEnd,dataEnd,reloc,nreloc} in an archive"""
    o=[]
    for m in re.finditer(rb'xet\0|ldm\0|2loc|\0\0\0\0|mina|MINA',D):
        s=m.start()
        if s%2048 and s%16: continue
        if m.group()==b'\0\0\0\0': continue
        i,sh,fe,de,rt,nr=struct.unpack_from('<6I',D,s)
        if 0x20<fe<0x400000 and de<=fe and rt<=fe and s+fe<=len(D)+16: o.append((m.group(),s,fe,de))
    return o
def tex(D,s,z,plat):
    out={}
    for t in range(s+0x20,s+z-40,4):
        r,d,l1,l2=struct.unpack_from('<4I',D,t)
        if not(0x20<=r<z-16 and r%4==0 and 0x18<=l1<z and 0x18<=l2<z): continue
        m=re.match(rb'[A-Za-z0-9_\-\. ]{2,31}\0',D[t+16:t+48])
        if not m: continue
        a=struct.unpack_from('<4I',D,s+r)
        if plat=='psp': st,lw,lh,dep,mp=struct.unpack_from('<HBBBB',D,s+r+8); mp&=63; mp=max(mp,1)
        else: w=a[3]; lw,lh,dep,mp=w&63,w>>6&63,w>>12&63,max(w>>20&15,1)
        if dep in(4,8,16,32) and 2<=lw<=10 and 2<=lh<=10:
            sz=(1<<dep)*4 if dep<=8 else 0
            for k in range(mp): sz+=max(1<<lw>>k,1)*max(1<<lh>>k,1)*dep//8
            out[m.group()[:-1].decode()]=(1<<lw,1<<lh,dep,sz)
    return out
if __name__=='__main__':
    G='/home/claude/game/USRDIR/RUNDATA/GTA3PSP.IMG'; Q='/home/claude/ps2w/GTA3PS2.IMG'; T={}
    for pl,f in(('psp',G),('ps2',Q)):
        D=open(f,'rb').read(); C=chunks(D); c=collections.Counter(x[0] for x in C); print(pl,dict(c),{k:sum(x[2] for x in C if x[0]==k)>>10 for k in c})
        T[pl]={}
        for i,s,z,de in C:
            if i==b'xet\0':
                t=tex(D,s,z,pl)
                if t: T[pl].setdefault(tuple(sorted(t))[0],(t,z))
    com=set(T['psp'])&set(T['ps2']); a=sum(T['psp'][k][1] for k in com); b=sum(T['ps2'][k][1] for k in com)
    print('woordenboeken gemeen',len(com),'KB',a>>10,b>>10,'x%.2f'%(b/a))
    P=[(T['psp'][k][0][n],T['ps2'][k][0][n]) for k in com for n in T['psp'][k][0] if n in T['ps2'][k][0]]
    print('texturen gemeen',len(P),'KB',sum(p[3] for p,q in P)>>10,sum(q[3] for p,q in P)>>10,'x%.2f'%(sum(q[3] for p,q in P)/sum(p[3] for p,q in P)),'groter',sum(q[3]>p[3] for p,q in P),'gelijk',sum(q[3]==p[3] for p,q in P))
    print(collections.Counter((p[:3],q[:3]) for p,q in P).most_common(8))
