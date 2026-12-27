import struct
A=open('/home/claude/dtz/psp.dat','rb').read(); B=open('/home/claude/dtz/ps2.dat','rb').read()
ha=struct.unpack_from('<68I',A,0); hb=struct.unpack_from('<68I',B,0)
def nxt(h,p,end):
    c=[x for x in h if p<x<end]; return (min(c) if c else end)-p
if __name__=='__main__':
    for i in range(6,68):
        a,b=ha[i],hb[i]
        isp=a>0x1000 and a<len(A) and b>0x1000 and b<len(B)
        if isp:
            na,nb=nxt(ha,a,ha[3]),nxt(hb,b,hb[3]); n=min(na,nb); 
            eq=sum(1 for k in range(0,min(n,4096),4) if A[a+k:a+k+4]==B[b+k:b+k+4])*4
            print(i,hex(a),hex(b),'gap',hex(na),hex(nb),'eq %d/%d'%(eq,min(n,4096)),A[a:a+16].hex(' ',4),'|',B[b:b+16].hex(' ',4))
        else: print(i,hex(a),hex(b))
