from car3 import *
from scipy.spatial import cKDTree
def tris_of(meshes,po):
    T=[];o=0
    for mt,nt in meshes:
        for k in range(nt):
            a,b,c=o+k,o+k+1,o+k+2; T.append((a,b,c))
        o+=nt+2
    T=np.array(T); V=po[T]; ar=np.linalg.norm(np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]),axis=1); return V[ar>1e-7]
def samp(V):
    """points spread over the surface, 3 cm apart at most for the big ones"""
    P=[V.reshape(-1,3),V.mean(1)]; L=np.linalg.norm(np.stack([V[:,1]-V[:,0],V[:,2]-V[:,1],V[:,0]-V[:,2]],1),axis=2).max(1)
    for n in(4,10,24):
        S=V[(L>.06*n/4) ] if n>4 else V[L>.06]
        if not len(S): continue
        for i in range(n+1):
            for j in range(n+1-i): u,v=i/n,j/n; P.append(S[:,0]*(1-u-v)+S[:,1]*u+S[:,2]*v)
    return np.vstack(P)
if __name__=='__main__':
    R=[]
    for i in range(171,282):
        r=parts(i)
        if not r: continue
        a,c,A,B=r; B=[x for x in B if x[2] is not None]
        X=np.vstack([tris_of(p[2],p[5]) for p in A]); Y=np.vstack([tris_of(p[2],p[5]) for p in B]); PX,PY=samp(X),samp(Y)
        d,_=cKDTree(PX).query(Y.mean(1)); e,_=cKDTree(PY).query(X.mean(1)); ay=np.linalg.norm(np.cross(Y[:,1]-Y[:,0],Y[:,2]-Y[:,0]),axis=1)/2; ax=np.linalg.norm(np.cross(X[:,1]-X[:,0],X[:,2]-X[:,0]),axis=1)/2
        t=.06; R.append((round(float(ay[d>t].sum()),3),round(float(ax[e>t].sum()),3),i,VN.get(i-1),'nieuw vlak m2 / verdwenen',int((d>t).sum()),int((e>t).sum()),'max %.2f %.2f'%(d.max(),e.max()),'waar',np.round(Y.mean(1)[d>t].mean(0),2).tolist() if (d>t).any() else ''))
    R.sort(key=lambda x:-(x[0]+x[1])); print(*[x for x in R if x[0]+x[1]>.004],sep='\n')
