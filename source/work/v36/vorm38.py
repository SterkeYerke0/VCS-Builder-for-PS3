"""vorm38.py : shape comparison of people, weapons and loose objects"""
from lijst38 import *
P2=set(2.**k for k in range(-12,9))
def g2(c):
    o=[];n=len(c)
    for k in range(0x20,n-0x80,4):
        s=struct.unpack_from('<3f',c,k+0x28)
        if not all(x in P2 for x in s): continue
        f=struct.unpack_from('<4f',c,k); w,fl,nd=struct.unpack_from('<3I',c,k+0x10); sz=w&0xfffff; ns=w>>20
        if fl>0x7f or not 0<ns<80 or not 0x40<sz<=n-k or not 1e-4<f[3]<300: continue
        M=[]
        for j in range(ns):
            q_=k+0x40+0x30*j
            if q_+0x30>n: break
            r,dm,nt,mt=struct.unpack_from('<iIHH',c,q_+24); M.append(dict(r=r,dm=dm,nt=nt,mt=mt))
        if len(M)==ns: o.append((k,dict(sz=sz,ns=ns,fl=fl,nv=nd&0xffff,dma=nd>>16,sph=f,sc=s,po=struct.unpack_from('<3f',c,k+0x34),M=M)))
    return o
def batches(c,k,g,j):
    """vif unpacks of mesh j: list of dicts {(vn,vl):array}"""
    b=k+g['dma']; e=k+g['sz'] if j+1==g['ns'] else b+g['M'][j+1]['dm']; p=b+g['M'][j]['dm']; B=[]
    while p<=e-4:
        w=struct.unpack_from('<I',c,p)[0]; cc=w>>24; n=w>>16&255; hi=w&0xffff
        if cc&0x60==0x60 and n and hi>>12 in(8,0xc) :
            vn=(cc>>2&3)+1; vl=cc&3; sz=2 if (vn==4 and vl==3) else {0:4,1:2,2:1}.get(vl,0)*vn; by=sz*n
            if by and p+4+by<=len(c) and (vn>=2):
                B.append((cc,hi,n,c[p+4:p+4+by])); p+=4+(by+3&~3); continue
        p+=4
    return B
if __name__=='__main__':
    import collections
    for i in(7394,7390,19,9,335):
        b=ch(S,e2(i)); a=ch(P,e1(i))
        if not b: print(i,'geen'); continue
        G=g2(b); print(i,'psp',vt_scan(a)[:3] if a else None,'ps2',[(hex(k),g['ns'],hex(g['fl']),g['nv'],[round(x,3) for x in g['sph']],g['sc']) for k,g in G][:4])
        for k,g in G[:1]:
            print('   delen',[(m['mt'],m['nt']) for m in g['M']][:14]); print('   ',[(hex(x[0]),hex(x[1]),x[2]) for x in batches(b,k,g,0)][:12])
