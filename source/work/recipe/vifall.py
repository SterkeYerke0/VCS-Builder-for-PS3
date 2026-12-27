"""every VIF batch of GTA3PS2.IMG woven together the way the PSP wants it"""
import struct,sys,numpy as np
S=open('/home/claude/ps2w/GTA3PS2.IMG','rb').read()
def walk(S,a,e):
    """yields (offset,p,u,k,x) : k 'c' colours or 'n' normals; w weights"""
    q=a; cur=None
    while q+4<=e:
        w=struct.unpack_from('<I',S,q)[0]; c=w>>24&0x7f; num=w>>16&0xff
        if c&0x60==0x60 and num:
            vl,vn=c&3,c>>2&3; z=(num*2 if vl==3 else num*(vn+1)*[4,2,1][vl]); d=q+4
            if d+z>e: q+=4; continue
            if c==0x79 and num<=80: cur=dict(at=q,n=num,p=S[d:d+z])
            elif cur and num==cur['n'] and c==0x76 and 'u' not in cur: cur['u']=S[d:d+z]
            elif cur and num==cur['n'] and c==0x6f and 'u' in cur: cur['c']=S[d:d+z]; yield cur; cur=None
            elif cur and num==cur['n'] and c==0x6a and 'u' in cur: cur['a']=S[d:d+z]; yield cur
            elif cur and num==cur['n'] and c==0x6c and 'a' in cur: cur['w']=S[d:d+z]; yield cur; cur=None
            else: q+=4; continue
            q=d+(z+3&~3)
        else: q+=4
def weave(b,kind):
    n=b['n']; f=lambda k,m:np.frombuffer(b[k],'u1',n*m).reshape(n,m)
    if kind==10: v=np.zeros((n,10),'u1'); v[:,:2]=f('u',2); v[:,2:4]=f('c',2); v[:,4:]=f('p',6)
    elif kind==12: v=np.zeros((n,12),'u1'); v[:,:2]=f('u',2); v[:,2:5]=f('a',3); v[:,6:]=f('p',6)
    else: v=np.zeros((n,20),'u1'); v[:,8:10]=f('u',2); v[:,10:13]=f('a',3); v[:,14:]=f('p',6)
    return v.tobytes()
if __name__=='__main__':
    o=bytearray(); I=[]
    for b in walk(S,0,len(S)):
        for k in((10,) if 'c' in b else (20,) if 'w' in b else (12,)): I.append((len(o),b['at'],k)); o+=weave(b,k)
    open('/tmp/vif.bin','wb').write(o); print(len(I),len(o))
