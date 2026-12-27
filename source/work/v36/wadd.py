"""wadd.py : put PS2 objects into the PSP world files. Uses the platform pairs from /tmp/match.pkl"""
import sys,os,zlib,pickle; sys.path[:0]=['/home/claude/v36','/home/claude/v33','/home/claude/hd']
from wdiff import *
import rec
from wbuild import textures,grow
from wtex import pinfo,ps2raster,ps2pix,encode
S_=pickle.load(open('/home/claude/v36/tools/match.pkl','rb'))
def texmap(n,A,B):
    """PS2 texture number -> PSP number, from equal objects"""
    R,G,kp,kq,pair,near,onl,po=S_[n]; m=collections.defaultdict(collections.Counter); seen=set()
    for i,j in pair:
        a=G['psp'][kp[i]]; b=G['ps2'][kq[j]]
        if len(a)!=len(b): continue
        for x,y in zip(a,b):
            if (x['r'],y['r']) in seen or len(x['tex'])!=len(y['tex']) or x['nt']!=y['nt']: continue
            seen.add((x['r'],y['r']))
            for u,v in zip(x['tex'],y['tex']): m[v][u]+=1
    return {v:c.most_common(1)[0][0] for v,c in m.items()}
def tomesh(B,r,tm,only=None):
    """PS2 mesh -> PSP mesh bytes; batches joined to one strip with empty triangles"""
    b,p=blob(B,r); n,h=struct.unpack_from('<2H',b,p); rec.on[0]=1; P=ps2(b,p); rec.on[0]=0; hd=b'';vx=b''
    if only is not None: n=sum(x[0] in only for x in P)
    for k,x in enumerate(P):
        if only is not None and x[0] not in only: continue
        raw=b[p+4+24*k:p+28+24*k]; fl=raw[0]&1; idx=[]
        for a,e in zip(x[4],x[4][1:]):
            s=list(range(a,e))
            if idx:
                if len(s)>2 and (x[1][idx[-2:]]==x[1][s[:2]]).all(): s=s[2:] if (len(idx)&1)==0 or True else s
                else: idx+=[idx[-1],s[0]]
            idx+=s
        us,vs=struct.unpack_from('<2e',raw,6); uv=np.round(x[2]*128/[us,vs]).astype('u1') if x[2] is not None else np.zeros((len(x[1]),2),'u1'); c=x[3] if x[3] is not None else np.full(len(x[1]),0xffff,'<u2')
        v=np.zeros(len(idx),np.dtype([('uv','u1',2),('c','<u2'),('p','<i2',3)])); v['uv']=uv[idx]; v['c']=c[idx]; v['p']=x[1][idx]; vx+=v.tobytes()
        assert len(idx)<0x8000; hd+=struct.pack('<2H',tm(x[0]),len(idx)|fl<<15)+raw[6:10]+bytes(4)+raw[12:24]
    return struct.pack('<2I',n,0)+hd+vx
