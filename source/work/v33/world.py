"""world files: resident part (LVZ) and streamed sectors (IMG), resources by number"""
import struct,collections,sys
G='/home/claude/game/USRDIR/RUNDATA/'; Q='/home/claude/ps2w/'
class World:
    def __init__(o,n,plat):
        o.n,o.pl=n,plat; v4=plat=='psp' and __import__('os').environ.get('W34'); o.d=open(v4+n+'.lvu' if v4 else Q+'%s_%s.lvu'%(n,plat),'rb').read(); o.img=open((v4 or (G if plat=='psp' else Q))+n+'.IMG','rb').read()
        d=o.d; r=struct.unpack_from('<I',d,0x20)[0]; o.res={}; a=r; i=0
        while True:
            p,z,k=struct.unpack_from('<III',d,a)
            if z>0xffff or (k!=0xffffffff and k!=i): break
            if p: o.res[i]=p
            a+=12; i+=1
        o.nres=i; o.tab=r
def texinfo(b,p,plat):
    """(w,h,bpp) if this resource is a texture"""
    a=struct.unpack_from('<4I',b,p)
    if plat=='psp':
        w=a[0]; bpp=w&15; lh,lw=w>>8&15,w>>12&15
        if a[2]==0 and a[3]==0 and bpp in(4,8) and (w&0xff0f0000)==0 or False: pass
        return a
    w=a[3]
    if a[1]&0xff00ffff in(0xc0450020,): pass
    return a
if __name__=='__main__':
    for n in('BEACH','MAINLA','MALL'):
        P,S=World(n,'psp'),World(n,'ps2'); com=set(P.res)&set(S.res); print(n,len(com))
        A=collections.Counter();B=collections.Counter()
        for i in com:
            a=struct.unpack_from('<4I',P.d,P.res[i]); b=struct.unpack_from('<4I',S.d,S.res[i])
            ka='tex' if a[2]==0 and a[3]==0 and a[1]>0x1000 else 'mesh' if a[0]>>16==0 and a[1]==0 else 'other'
            kb='tex' if b[3]>>20&15 and (b[1]&0xff000000)==0xc0000000 and b[2]>0x1000 else 'mesh' if b[0]&0xffff<200 and b[0]>>16<64 else 'other'
            A[ka,kb]+=1
            if ka=='tex' and len([1 for _ in ()])==0 and A[ka,kb]<=6: print('  ',i,[hex(x) for x in a[:2]],[hex(x) for x in b])
        print(A)
        # chunk directory of the img: scan WRLD headers
        for W in(P,S):
            h=[]; x=W.img.find(b'DLRW')
            while x>=0: h.append(x); x=W.img.find(b'DLRW',x+4)
            z=[struct.unpack_from('<I',W.img,y+8)[0] for y in h]; print(W.pl,'sectors',len(h),'KB',sum(z)>>10,'max',max(z)>>10,'median',sorted(z)[len(z)//2]>>10)
            if n=='BEACH': y=h[5]; print([hex(v) for v in struct.unpack_from('<20I',W.img,y)])
