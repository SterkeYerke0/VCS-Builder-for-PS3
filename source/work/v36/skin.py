"""skin.py : skinned people of both versions"""
from props import *
def psp_skin(a):
    k,vt,ns,nv=[x for x in vt_scan(a) if x[1]==0x1c321][0]; s=np.array(struct.unpack_from('<3f',a,k+0x20)); po=np.array(struct.unpack_from('<3f',a,k+0x30)); of=struct.unpack_from('<I',a,k+0x40)[0]
    r=np.frombuffer(a[k+of:k+of+20*nv],np.uint8).reshape(-1,20); p=np.frombuffer(r[:,14:20].tobytes(),'<i2').reshape(-1,3)/32768.*s+po; L=[]
    for j in range(ns):
        h=k+0x48+0x30*j; f,nt,mt=struct.unpack_from('<IHH',a,h); q0=f//20; e=slice(q0,q0+nt+2); L.append(dict(mt=mt,nt=nt,p=p[e],u=r[e,8:10],n=r[e,10:13].astype('i1'),w=r[e,0:8],pal=list(a[h+0x28:h+0x30]),us=struct.unpack_from('<2f',a,h+0xc),dens=struct.unpack_from('<f',a,h+8)[0],sph=struct.unpack_from('<4f',a,h+0x14)))
    return dict(k=k,s=s,po=po,of=of,M=L,nv=nv)
def ps2_skin(b):
    k,g=[x for x in g2(b) if x[1]['fl']==0x17][0]; L=[]
    for j in range(g['ns']):
        B=[];cur={}
        for cc,hi,n,x in batches(b,k,g,j):
            if cc==0x79 and hi>>12==8: cur={'p':np.frombuffer(x,'<i2').reshape(-1,3)}
            elif cc==0x76 and 'p' in cur and n==len(cur['p']): cur['u']=np.frombuffer(x,np.uint8).reshape(-1,2)
            elif cc==0x6a and 'u' in cur and n==len(cur['p']): cur['n']=np.frombuffer(x,'i1').reshape(-1,3)
            elif cc==0x6c and 'n' in cur and n==len(cur['p']): cur['w']=np.frombuffer(x,'<u4').reshape(-1,4); B.append(cur); cur={}
        o={}
        for t in 'punw':
            X=[B[0][t]]
            for c,d in zip(B,B[1:]): X.append(d[t][2:] if np.array_equal(c['p'][-2:],d['p'][:2]) else d[t])
            o[t]=np.vstack(X)
        o['q']=o['p']/32768.*np.array(g['sc'])+np.array(g['po']); w=o['w']; o['wf']=np.frombuffer((w&0xffffff00).astype('<u4').tobytes(),'<f4').reshape(-1,4); o['bi']=(w&0xff)//4
        o.update(mt=g['M'][j]['mt'],nt=g['M'][j]['nt'],us=struct.unpack_from('<2f',b,k+0x40+0x30*j+0x10)); L.append(o)
    return dict(k=k,g=g,M=L)
if __name__=='__main__':
    for i in(19,11):
        a,b=ch(P,e1(i)),ch(S,e2(i)); x,y=psp_skin(a),ps2_skin(b); print(i,[(m['nt'],m['mt'],m['pal']) for m in x['M']][:14]); print([(m['nt'],len(m['p'])) for m in y['M']])
        m,o=x['M'][0],y['M'][0]
        for t in range(6): print(m['p'][t].round(3),m['w'][t],m['u'][t],'|',o['q'][t].round(3),[hex(v) for v in o['w'][t]],o['wf'][t].round(3),o['bi'][t],o['u'][t])
