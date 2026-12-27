"""car3.py : per vehicle, parts of the PS2 model that are really different"""
from car2 import *
def parts(i):
    a,c=ch(P,e1(i)),ch(S,e2(i))
    if not a or not c: return None
    A=[]; 
    for k,g in geoms_psp(a):
        uv,no,po=verts_psp(a,k,g); A.append((k,g,[(m[2],m[1]) for m in g['M']],uv,no,po))
    B=[]
    for k,h in geoms_ps2(c):
        X=[strip_ps2(c,k,h,j) for j in range(h['ns'])]
        if any(x is None for x in X): B.append((k,h,None)); continue
        U,N,Q=[np.vstack([x[0][t] for x in X]) for t in range(3)]; B.append((k,h,[(m['mt'],m['nt']) for m in h['M']],U,N,Q/32768.*np.array(h['sc'])+np.array(h['po'])))
    return a,c,A,B
def pair(A,B):
    """parts that belong together: same strips first, then the nearest sphere"""
    R=[];ub=set();ua=set(); C=[]
    for x,p in enumerate(A):
        for y,q_ in enumerate(B):
            if q_[2] is None: continue
            d=np.abs(np.array(p[1]['sph'])-np.array(q_[1]['sph'])).max(); C.append((0 if p[2]==q_[2] else 1,round(float(d),4)+(0 if p[2]==q_[2] else abs(p[1]['nv']-q_[1]['nv'])/200.),x,y))
    for s,d,x,y in sorted(C):
        if x in ua or y in ub: continue
        ua.add(x);ub.add(y);R.append((x,y,s,d))
    return R
if __name__=='__main__':
    tot=0
    for i in (map(int,sys.argv[1:]) if len(sys.argv)>1 else range(171,282)):
        r=parts(i)
        if not r: continue
        a,c,A,B=r; o=[]
        if len(A)!=len(B) or any(x[2] is None for x in B): print(i,VN.get(i-1),'aantal delen',len(A),len(B),sum(x[2] is None for x in B))
        for x,y,s,d in pair(A,B):
            p,q_=A[x],B[y]
            if s==0:
                if len(p[5])!=len(q_[5]): o.append((hex(p[0]),'lengte',len(p[5]),len(q_[5]))); continue
                e=np.linalg.norm(p[5]-q_[5],axis=1); m=int((e>.002).sum()); u=int((np.abs(p[3].astype(int)-q_[3].astype(int)).max(1)>0).sum())
                if m or u>0: o.append((hex(p[0]),'verplaatst',m,'max %.3f'%e.max(),'uv',u))
            else: o.append((hex(p[0]),'anders',p[2],'->',q_[2],'d',d))
        if o: tot+=1; print(i,VN.get(i-1),*o,sep='\n     ')
    print('voertuigen met verschil:',tot)
