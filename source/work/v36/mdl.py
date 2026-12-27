import sys,pickle; sys.path.insert(0,'/home/claude/v33')
from scol import *
veh={int(k):v for k,v in __import__('json').load(open('/home/claude/v33/veh.json')).items()}; VN={k:v for k,v in veh.items()} if not isinstance(list(veh)[0],str) else {v:k for k,v in veh.items()}
def table(D,I):
    C=[c for c in chunks(I) if c[0]==b'2loc'][0]; p=struct.pack('<2I',C[1]//2048,(C[2]+2047)//2048); at=D.find(p); assert at>0 and D.find(p,at+1)<0
    b=at
    def ok(x):
        o,n,f=struct.unpack_from('<III',D,x); return (o==0xffffffff and n==0 or o*2048<len(I) and n<3000) and f<4
    while ok(b-20): b-=20
    return at,b
if __name__=='__main__':
    for D,I,n in((z,P,'psp'),(q,S,'ps2')):
        at,b=table(D,I); print(n,hex(at),hex(b),(at-b)//20)
        E=[struct.unpack_from('<IIIhhI',D,b+20*k) for k in range((at-b)//20)]
        U=[(k,e[0],e[1],I[e[0]*2048:e[0]*2048+4]) for k,e in enumerate(E) if e[0]!=0xffffffff and e[1]]
        print(len(U),U[:3],collections.Counter(u[3] for u in U).most_common(4))
        print(collections.Counter(u[3] for u in U)); print([(u[0],u[3]) for u in U if u[3]==b'xet\0'][:3])
        for i in(170,175,207,212): print(i,VN[i],E[i])
