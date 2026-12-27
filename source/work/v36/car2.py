"""car2.py : PS2 vehicle meshes, strip by strip, comparable with the PSP ones"""
from car import *
def geoms_ps2(c):
    o=[]; n=len(c)
    for k in range(0x20,n-0x80,4):
        s=struct.unpack_from('<3f',c,k+0x28)
        if not all(x in(.25,.5,1.,2.,4.,8.,16.,32.) for x in s): continue
        f=struct.unpack_from('<4f',c,k); w,fl,nd=struct.unpack_from('<3I',c,k+0x10); sz=w&0xfffff; ns=w>>20
        if fl not in(7,3,5,1) or not 0<ns<40 or not 0x40<sz<=n-k or not 0<f[3]<40: continue
        M=[]
        for j in range(ns):
            q_=k+0x40+0x30*j; a=struct.unpack_from('<6f',c,q_); r,dm,nt,mt=struct.unpack_from('<iIHH',c,q_+24); M.append(dict(sph=a[:4],uv=a[4:6],r=r,dm=dm,nt=nt,mt=mt))
        o.append((k,dict(sz=sz,ns=ns,nv=nd&0xffff,dma=nd>>16,sph=f,sc=s,po=struct.unpack_from('<3f',c,k+0x34),M=M)))
    return o
def strip_ps2(c,k,g,j):
    """(uv n2 uint8, normals n3 int8, positions n3 int16) of mesh j as one strip"""
    b=k+g['dma']; e=k+g['sz'] if j+1==g['ns'] else b+g['M'][j+1]['dm']; p=b+g['M'][j]['dm']; B=[]; cur={}
    while p<=e-4:
        w=struct.unpack_from('<I',c,p)[0]; cc=w>>24; n=w>>16&255; hi=w&0xffff
        if cc==0x79 and hi==0x8001: cur={'p':np.frombuffer(c[p+4:p+4+6*n],'<i2').reshape(-1,3)}; p+=4+(6*n+3&~3); continue
        if cc==0x76 and hi>>12==0xc and 'p' in cur and n==len(cur['p']): cur['u']=np.frombuffer(c[p+4:p+4+2*n],np.uint8).reshape(-1,2); p+=4+(2*n+3&~3); continue
        if cc==0x6a and hi>>12==8 and 'u' in cur and n==len(cur['p']): cur['n']=np.frombuffer(c[p+4:p+4+3*n],'i1').reshape(-1,3); p+=4+(3*n+3&~3); B.append(cur); cur={}; continue
        p+=4
    if not B: return None
    o=[]
    for t in 'unp':
        L=[B[0][t]]
        for q1,q2 in zip(B,B[1:]):
            L.append(q2[t][2:] if np.array_equal(q1['p'][-2:],q2['p'][:2]) else q2[t])
        o.append(np.vstack(L))
    return o,len(B)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        a,c=ch(P,e1(i)),ch(S,e2(i)); G,H=geoms_psp(a),geoms_ps2(c); print(i,VN.get(i-1),len(G),len(H),'nv',[g['nv'] for _,g in G],[g['nv'] for _,g in H])
        for (k,g),(k2,h) in zip(G,H):
            uv,no,po=verts_psp(a,k,g); r=[]
            for j in range(h['ns']):
                x=strip_ps2(c,k2,h,j); nt=h['M'][j]['nt']; m=g['M'][j] if j<g['ns'] else None
                r.append((h['M'][j]['mt'],nt,None if x is None else len(x[0][2]),m and (m[2],m[1])))
            print('   ',hex(k),hex(k2),g['sc']==h['sc'],np.allclose(g['po'],h['po']),r)
