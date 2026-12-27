from vorm38 import *
from scipy.spatial import cKDTree
import pickle
from surf import samp
def strips(bs,nb=2):
    """join batches: arrays p,u,c"""
    B=[];cur={}
    for cc,hi,n,x in bs:
        if cc==0x79 and hi>>12==8: cur={'p':np.frombuffer(x,'<i2').reshape(-1,3).astype(float)}
        elif cc==0x76 and 'p' in cur and n==len(cur['p']): cur['u']=np.frombuffer(x,np.uint8).reshape(-1,2); B.append(cur)
        elif cc in(0x6f,0x6e) and B and n==len(B[-1]['p']): B[-1]['c']=x
    if not B: return None
    P=[B[0]['p']];U=[B[0]['u']]
    for a,b in zip(B,B[1:]):
        s=2 if np.array_equal(a['p'][-2:],b['p'][:2]) else 0; P.append(b['p'][s:]);U.append(b['u'][s:])
    return np.vstack(P),np.vstack(U)
def ps2parts(b):
    o=[]
    for k,g in g2(b):
        M=[]
        for j in range(g['ns']):
            r=strips(batches(b,k,g,j)); 
            if r is None: continue
            M.append((g['M'][j]['mt'],r[0]/32768.*np.array(g['sc'])+np.array(g['po']),r[1]))
        o.append((k,g,M))
    return o
ST={0x115:(10,4,None),0x121:(12,6,None),0x120:(10,4,None),0x101:(8,2,None),0x1c321:(20,14,None)}
def psp_parts(a):
    o=[]
    for k,vt,ns,nv in vt_scan(a):
        s=np.array(struct.unpack_from('<3f',a,k+0x20)); po=np.array(struct.unpack_from('<3f',a,k+0x30)); of=struct.unpack_from('<I',a,k+0x40)[0]; sz=struct.unpack_from('<I',a,k)[0]
        M=[struct.unpack_from('<IHH',a,k+0x48+0x30*j) for j in range(ns)]; tot=sum(m[1]+2 for m in M)
        st=(M[-1][0]+0)//1 if 0 else {0x115:10,0x121:12,0x120:10,0x101:8,0x1c321:20}.get(vt)
        if st is None: continue
        uo=8 if vt==0x1c321 else 0; q_=st-6; r=np.frombuffer(a[k+of:k+of+st*nv],np.uint8); r=r[:len(r)//st*st].reshape(-1,st); uv=r[:,uo:uo+2]; p=np.frombuffer(r[:,q_:q_+6].tobytes(),'<i2').reshape(-1,3)/32768.*s+po; L=[];x=0
        for m in M: st0=m[0]//st; L.append((m[2],p[st0:st0+m[1]+2],uv[st0:st0+m[1]+2]))
        o.append((k,dict(vt=vt,nv=nv,sph=struct.unpack_from('<4f',a,k+0x10)),L))
    return o
def tri(M):
    V=[]
    for mt,p,u in M:
        if len(p)>2: V.append(np.stack([p[:-2],p[1:-1],p[2:]],1))
    if not V: return np.zeros((0,3,3))
    V=np.vstack(V); ar=np.linalg.norm(np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]),axis=1); return V[ar>1e-7]
area=lambda V:np.linalg.norm(np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]),axis=1)/2
if __name__=='__main__':
    A={};B={}
    for i in range(1,7400):
        if 171<=i<=281: continue
        for D,I,e,f in((A,P,e1,psp_parts),(B,S,e2,ps2parts)):
            try: b=ch(I,e(i))
            except Exception: continue
            if b and b[:4]==b'ldm\0':
                try: D[i]=f(b)
                except Exception as x: print('fout',i,x)
    pickle.dump((A,B),open('/tmp/m38.pkl','wb')); print(len(A),len(B),'psp zonder delen',[i for i in A if not A[i]][:30],'ps2 zonder',[i for i in B if not B[i]][:30])
    # does the vertex reading fit the spheres?
    for i in(7394,7390,19,335): print(i,[(np.vstack([m[1] for m in x[2]]).min(0).round(2).tolist(),np.vstack([m[1] for m in x[2]]).max(0).round(2).tolist()) for D in(A,B) for x in D.get(i,[])[:1]])
