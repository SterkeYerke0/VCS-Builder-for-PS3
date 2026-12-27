"""props.py : loose objects whose PS2 shape is different, into the PSP archive"""
from verg38 import *
from trans import Out,dens
def gmat(b,rel,m):
    p=struct.unpack_from('<I',b,m)[0]; return (b[p:b.index(0,p)].decode('latin1') if m in rel else '','%08x'%struct.unpack_from('<I',b,m+4)[0])
def rels(b): h=struct.unpack_from('<8I',b,0); return set(struct.unpack_from('<%dI'%h[5],b,h[4]))
def glist(b,g):
    n,l=struct.unpack_from('<I',b,g+0x10)[0],struct.unpack_from('<I',b,g+0xc)[0]; return [struct.unpack_from('<I',b,l+4*i)[0] for i in range(n)]
def raw(b,k,g,j):
    """one mesh of the PS2 as a strip: positions int16, uv, third stream"""
    B=[];cur={}
    for cc,hi,n,x in batches(b,k,g,j):
        if cc==0x79 and hi>>12==8: cur={'p':np.frombuffer(x,'<i2').reshape(-1,3)}
        elif cc==0x76 and 'p' in cur and n==len(cur['p']): cur['u']=np.frombuffer(x,np.uint8).reshape(-1,2)
        elif cc==0x6f and 'u' in cur and n==len(cur['p']): cur['c']=np.frombuffer(x,'<u2').reshape(-1,1); B.append(cur); cur={}
        elif cc==0x6a and 'u' in cur and n==len(cur['p']): cur['c']=np.frombuffer(x,'i1').reshape(-1,3); B.append(cur); cur={}
    o=[]
    for t in 'puc':
        L=[B[0][t]]
        for a,c in zip(B,B[1:]): L.append(c[t][2:] if np.array_equal(a['p'][-2:],c['p'][:2]) else c[t])
        o.append(np.vstack(L))
    assert len(o[0])==g['M'][j]['nt']+2,(len(o[0]),g['M'][j]['nt']); return o
def info(i):
    a,b=ch(P,e1(i)),ch(S,e2(i)); A,B=vt_scan(a),g2(b); ra,rb=rels(a),rels(b); print(i,'PSP',[(hex(k),hex(v),n) for k,v,s,n in A],[gmat(a,ra,m) for m in glist(a,A[0][0]-0x20)],'PS2',[(hex(k),hex(g['fl']),g['ns'],g['nv'],[(m['mt'],m['nt']) for m in g['M']]) for k,g in B],[gmat(b,rb,m) for m in glist(b,B[0][0]-0x20)])
if __name__=='__main__':
    for i in(517,3150,7346,7390,7391,7392,357,467,528,529):
        try: info(i)
        except Exception as e: print(i,'fout',repr(e))
