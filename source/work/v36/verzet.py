"""verzet.py : collisions that stand on another spot on PS2. Words for GAME.DTZ (matrix of the building, map cells)"""
from cellen import *
PAAR={1762:1420,1791:1449,1792:1450,1793:1451,1794:1452,1795:1453,1796:1454,1797:1455,1808:1466,1809:1467,1810:1468,1811:1469,1812:1470,1813:1471,1814:1472,1821:1479,1856:1514,1857:1515,1887:1543,1645:1309,2378:1930,2377:1929,2376:1928,2348:1901,2347:1902,4900:3834,6031:4767,6029:4765,6035:4770,6028:4764,6025:4761,6030:4766,6027:4763,6032:4768,6034:4769,5113:4203,3719:2999,3896:3123,3897:3124,3898:3125,3899:3126,3894:3121,3907:3134,3917:3144,3918:3145,3919:3146,3545:2918,3558:2927}
WEG=[2337,2349,6033]                                 # heaps and planter the PS2 does not have
REPL={5675:(5482,4411),3458:(4452,2859)}             # funfair fence with gap and ramp, roof ramp: PSP building: (PS2 model, PS2 building)
f32=lambda v:struct.unpack('<I',struct.pack('<f',v))[0]
def words(node0):
    """([(address,value)] , [new list nodes (cell address, node address, building)])"""
    W=[]; L=lists(z); cur=collections.defaultdict(set); NN=[]
    for c,v in L.items():
        for l in v:
            for nd,k in l: cur[int(k)].add(c)
    M={a:list(E2[b][4]) for a,b in PAAR.items()}; M.update({a:list(E2[b][4]) for a,(m,b) in REPL.items()})
    for a in WEG: M[a]=list(E1[a][4]); M[a][14]-=150.
    for a,m in sorted(M.items()):
        for k,v in enumerate(m):
            if k%4!=3 and f32(v)!=f32(E1[a][4][k]): W.append((X_E+0x60*a+4*k,f32(v)))
        if a in WEG: continue
        w=want(a,m); need={w[0]}|w[1] if w else {(int(np.floor(m[12]/80)),int(np.floor(m[13]/80)))}
        if a in REPL:
            f=B[hz(q,REPL[a][0])][3]; mm=np.array(m).reshape(4,4)[:,:3]; Q=np.array([[(f[4+i*4]),(f[5+j*4]),(f[6+l*4])] for i in(0,1) for j in(0,1) for l in(0,1)])@mm[:3]+mm[3]; fl=lambda v:int(np.floor(v/80)); need={(x,y) for x in range(fl(Q[:,0].min()),fl(Q[:,0].max())+1) for y in range(fl(Q[:,1].min()),fl(Q[:,1].max())+1)}
        h=hz(z,E1[a][2]); n_=A[h][4] if h in A else (0,0,0)
        if not(n_[0]+n_[1]+n_[2]): continue                       # nothing to bump into
        for c in sorted(need-cur[a]): NN.append((c,a))
    return W,NN
if __name__=='__main__':
    W,NN=words(0); print(len(W),'woorden; nieuwe vakregels',NN)
    NF=0xb0074; fr=[n for n in range(34900,35200) if z[NF+n]&0x80]; print('vrije knopen',len(fr),fr[:5],fr[-5:],sum(1 for n in range(0,36000) if z[NF+n]&0x80))
    p=(155.6,641.); 
    for k,e in E1.items():
        r=rect(k)
        if r is None or not(r[1][0]<p[0]<r[2][0] and r[1][1]<p[1]<r[2][1]): continue
        m=np.array(e[4]).reshape(4,4)[:3,:3]; print('onder schans',k,e[2],A[hz(z,e[2])][4],np.round(r[1]).tolist(),np.round(r[2]).tolist(),'recht' if abs(m-np.eye(3)).max()<1e-3 else 'gedraaid')
    for a,(m,b) in REPL.items(): print(a,b,np.abs(np.array(E2[b][4]).reshape(4,4)[:3,:3]-np.array(E1[a][4]).reshape(4,4)[:3,:3]).max())
