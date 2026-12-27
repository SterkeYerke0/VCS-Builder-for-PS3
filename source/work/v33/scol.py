"""streamed collisions: hash -> (zone, model, offset, sphere/box floats, counts, raw)"""
import sys,struct,collections,pickle; sys.path.insert(0,'/home/claude/v33')
from bld import *
from chunks import chunks
P=open('/home/claude/game/USRDIR/RUNDATA/GTA3PSP.IMG','rb').read(); S=open('/home/claude/ps2w/GTA3PS2.IMG','rb').read()
def cols(I,D):
    o={}
    for z_,c in enumerate([c for c in chunks(I) if c[0]==b'2loc']):
        s=c[1]; n=struct.unpack_from('<I',I,s+0x14)[0]; E=[]
        for k in range(n):
            e=struct.unpack_from('<2I',I,s+0x20+8*k)
            if e[0]>7940 or not 0x20<=e[1]<c[2]: break
            E.append(e)
        srt=sorted({e[1] for e in E}|{struct.unpack_from('<I',I,s+0xc)[0]})
        for m,of in E:
            if m>7940: continue
            mi=minfo(D,m); 
            if not mi: continue
            k=srt.index(of); end=srt[k+1] if k+1<len(srt) else c[2]
            o[mi['h']]=(z_,m,s+of,struct.unpack_from('<12f',I,s+of),struct.unpack_from('<4H',I,s+of+0x30),end-of,s)
    return o
if __name__=='__main__':
    A,B=cols(P,z),cols(S,q); print(len(A),len(B),len(set(A)&set(B)))
    h=next(iter(set(A)&set(B)))
    for I,X in((P,A),(S,B)): x=X[h]; print(x[:6]); print(I[x[2]:x[2]+0xa0].hex(' ',4))
    E=ents(q); pos={}
    for x in E:
        m=minfo(q,x[2]); 
        if m: pos.setdefault(m['h'],x[4][12:15])
    d=[(B[h][4][2]-A[h][4][2],h) for h in set(A)&set(B) if A[h][4]!=B[h][4]]; print('anders',len(d),'meer',sum(x[0]>0 for x in d),'minder',sum(x[0]<0 for x in d))
    for n,h in sorted(d,key=lambda x:-abs(x[0]))[:45]: print(hex(h),A[h][1],A[h][4],B[h][4],[round(v) for v in pos.get(h,())])
    print('alleen ps2',[(hex(h),B[h][1],B[h][4],[round(v) for v in pos.get(h,())]) for h in set(B)-set(A)][:40]); print('alleen psp',len(set(A)-set(B)))
