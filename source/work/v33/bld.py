import struct,collections,sys
z=open('/home/claude/dtz/psp.dat','rb').read(); q=open('/home/claude/dtz/ps2.dat','rb').read()
def pool(D,hdr):
    p=struct.unpack_from('<I',D,4*hdr)[0]; return struct.unpack_from('<6I',D,p)
if __name__=='__main__':
    for nm,h in(('buildings',9),('treadables',10),('dummies',11),('ptr12',12),('ptr13',13)):
        print(nm,[hex(x) for x in pool(z,h)],[hex(x) for x in pool(q,h)])
    for D,n in((z,'psp'),(q,'ps2')):
        e,f,mx,fr,*_=pool(D,9)
        for s in(0x50,0x60,0x70):
            print(n,hex(s),D[e:e+2*s].hex(' ',4)) if s==0x60 else None
def ents(D):
    o=[]
    for h,k in((9,'B'),(11,'D')):
        e,f,mx,fr,*_=pool(D,h); n=0
        for i in range(mx):
            fl=D[f+i]
            if fl&0x80: continue
            x=e+0x60*i; m=struct.unpack_from('<16f',D,x); rid,mi=struct.unpack_from('<2H',D,x+0x54); o.append((k,i,mi,rid,m,struct.unpack_from('<2I',D,x+0x44),D[x+0x58:x+0x60]))
    return o
ARR={id(z):0x310470,id(q):0x3b64c8}
def minfo(D,i):
    p=struct.unpack_from('<I',D,ARR[id(D)]+4*i)[0]
    if not 0<p<len(D)-0x50: return None
    v=struct.unpack_from('<20I',D,p); return dict(p=p,h=v[2],col=v[5],dist=struct.unpack_from('<f',D,p+0x2c)[0],fl=v[14],v=v)
