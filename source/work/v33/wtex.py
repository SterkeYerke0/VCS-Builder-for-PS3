"""V34: larger PS2 world textures into the PSP world files"""
import sys,struct,collections,pickle; sys.path[:0]=['/home/claude/v33','/home/claude/hd']
from world import *
import numpy as np
from ps2tex import ps2raster,ps2pix
from texport import encode,pspsize
def pinfo(d,p):
    x,q=struct.unpack_from('<2I',d,p); dep={4:4,5:8}.get(x&7); return dict(w=1<<(x>>8&15),h=1<<(x>>12&15),dep=dep,mips=(x>>4&7)+1,p=q,x=x)
def ppix(d,I):
    w,h,dep=I['w'],I['h'],I['dep']; st=max(w*dep//8,16); hh=max(h,8); a=np.frombuffer(d,np.uint8,st*hh,I['p'])
    a=a.reshape(hh//8,st//16,8,16).transpose(0,2,1,3).reshape(hh,st); i=(np.stack([a&15,a>>4],-1).reshape(hh,-1) if dep==4 else a)[:h,:w]
    q=I['p']+pspsize(w,h,dep,I['mips']); return i,np.frombuffer(d,np.uint8,4<<dep,q).reshape(-1,4)
def pairs(N):
    m=pickle.load(open('/tmp/m_%s.pkl'%N,'rb')); pr={}
    for u,v in m.values():
        if len(u[2])==len(v[2]):
            for a,b in zip(u[2],v[2]): pr.setdefault(a,collections.Counter())[b]+=1
    return {a:c.most_common(1)[0][0] for a,c in pr.items()}
if __name__=='__main__':
    from PIL import Image
    N='MAINLA'; P,S=World(N,'psp'),World(N,'ps2'); T=[]
    for a,b in pairs(N).items():
        I=pinfo(P.d,P.res[a]); R=ps2raster(S.d,0,S.res[b])
        if R['w']*R['h']>I['w']*I['h']:
            i,c=ppix(P.d,I); j,e=ps2pix(S.d,R); T.append((I,c[i],R,e[j]))
    print(len(T)); T.sort(key=lambda t:-t[2]['w']*t[2]['h']); C=Image.new('RGB',(1600,1040)); k=0
    for I,x,R,y in T[::max(1,len(T)//40)][:40]:
        for q,g in enumerate((x,y)): C.paste(Image.fromarray(g[...,:3].astype('u1')).resize((96,96),Image.BICUBIC),(k%8*200+q*98,k//8*104))
        k+=1
    C.save('/tmp/ww.png')
