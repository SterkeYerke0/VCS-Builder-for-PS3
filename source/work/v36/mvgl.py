import sys; sys.path[:0]=['/home/claude/v36','/home/claude/v33']
from mdl import *
B1=0x4e29bc; B2=0x539820-24
e1=lambda i:struct.unpack_from('<II',z,B1+20*i); e2=lambda i:struct.unpack_from('<II',q,B2+24*i)
def ch(I,e):
    if e[0]==0xffffffff or not e[1]: return None
    s=e[0]*2048; i,sh,fe,de,rt,nr=struct.unpack_from('<6I',I,s); return I[s:s+fe]
def ntri(b): return None
if __name__=='__main__':
    for i in sorted(VN): 
        a,b=ch(P,e1(i)),ch(S,e2(i)); print(i,VN[i],a and (a[:4],len(a)),b and (b[:4],len(b)),end=' | ')
    print(); m=0
    for i in range(0,8000):
        a,b=e1(i),e2(i)
        if (a[1]>0)!=(b[1]>0): m+=1; print('alleen',('PSP' if a[1] else 'PS2'),i,a,b) if m<40 else 0
