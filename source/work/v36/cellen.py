"""cellen.py : map cells of GAME.DTZ (lists of buildings), and which cells an entity belongs to"""
import sys; sys.path.insert(0,'/home/claude/v36')
from colpack import *
CB=0x2ee190; W4=lambda d,a:struct.unpack_from('<I',d,a)[0]; X_E=0x120740
def lists(d):
    """{(cx,cy): ([(node,entity index)] own, [...] overlapping)}"""
    o={}
    for cy in range(50):
        for cx in range(50):
            c=CB+0x38*(cy*50+cx); r=[]
            for l in(0,4):
                n=W4(d,c+l); L=[]
                while n and len(L)<4000: L.append((n,(W4(d,n)-X_E)/0x60)); n=W4(d,n+8)
                r.append(L)
            o[cx-30,cy-25]=r
    return o
if __name__=='__main__':
    o=lists(z); n=sum(len(v[0]) for v in o.values()); print('eigen',n,'overlap',sum(len(v[1]) for v in o.values()))
    A_=[(c,k,E1[int(k)][4][12:14]) for c,v in o.items() for nd,k in v[0] if k==int(k) and int(k) in E1]; print(len(A_)); a=np.array([(c[0],c[1],p[0],p[1]) for c,k,p in A_]); 
    for S_ in(50,80,100): print(S_,[(round(float(np.quantile(a[:,2+i]-a[:,i]*S_,t)),1)) for i in(0,1) for t in(0,.02,.5,.98,1)])
def rect(k,M=None):
    """bounding square of the collision sphere of building k, as the game uses it: centre and x/y range"""
    e=E1[k]; h=hz(z,e[2]); f=A[h][3] if h in A else None
    if f is None: return None
    m=np.array(e[4] if M is None else M).reshape(4,4)[:,:3]; c=np.array(f[:3])@m[:3]+m[3]
    lo,hi=np.array(f[4:7]),np.array(f[8:11]); P_=np.array([[(lo,hi)[i][0],(lo,hi)[j][1],(lo,hi)[l][2]] for i in(0,1) for j in(0,1) for l in(0,1)])@m[:3]+m[3]
    return c,P_.min(0),P_.max(0)
def want(k,M=None):
    r=rect(k,M)
    if r is None: return None
    c,lo,hi=r; fl=lambda v:int(np.floor(v/80)); own=(fl((lo[0]+hi[0])/2),fl((lo[1]+hi[1])/2)); al={(x,y) for x in range(fl(lo[0]),fl(hi[0])+1) for y in range(fl(lo[1]),fl(hi[1])+1)}; return own,al-{own}
if __name__=='__main__':
    ow={};ov=collections.defaultdict(set)
    for c,v in o.items():
        for nd,k in v[0]: ow[int(k)]=c
        for nd,k in v[1]: ov[int(k)].add(c)
    t=collections.Counter(); ex=[]
    for k in ow:
        if k not in E1: t['geen']+=1; continue
        w=want(k)
        if w is None: t['geen botsing']+=1; continue
        t['eigen goed' if w[0]==ow[k] else 'eigen fout']+=1; t['over goed' if w[1]==ov[k] else 'over fout']+=1
        if (w[0]!=ow[k] or w[1]!=ov[k]) and len(ex)<5: ex.append((k,E1[k][2],w,ow[k],ov[k]))
    print(t,ex)
