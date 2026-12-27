"""decode PS2 and PSP rasters of a chunk"""
import numpy as np,struct
from PIL import Image
def unswz8(a,w,h):
    y,x=np.mgrid[0:h,0:w]; bl=(y&~0xf)*w+(x&~0xf)*2; sw=(((y+2)>>2)&1)*4; py=(((y&~3)>>1)+(y&1))&7
    cl=py*w*2+((x+sw)&7)*4; bn=((y>>1)&1)+((x>>2)&2); return a[(bl+cl+bn).clip(0,w*h-1)].reshape(h,w)
def swz4_index(w,h):
    """4bpp written as 32bpp: PSMT4 <- PSMCT32 block order"""
    B4=[0,2,8,10,1,3,9,11,4,6,12,14,5,7,13,15,16,18,24,26,17,19,25,27,20,22,28,30,21,23,29,31]
    return B4
def ps2raster(D,s,r):
    z,f,p,w=struct.unpack_from('<4I',D,s+r); lw,lh,dep,mp=w&63,w>>6&63,w>>12&63,w>>20&15; return dict(w=1<<lw,h=1<<lh,dep=dep,mips=max(mp,1),flags=f,p=s+p,fl2=w>>24)
def ps2pix(D,R,sw=None):
    w,h,dep=R['w'],R['h'],R['dep']; n=w*h*dep//8; q=R['p']; 
    for k in range(R['mips']): q+=max(w>>k,1)*max(h>>k,1)*dep//8 if k<R['mips'] else 0
    if dep==8:
        a=np.frombuffer(D,np.uint8,w*h,R['p']); sw=(R['flags']>>16&0xff,) if sw is None else sw
        i=unswz8(a,w,h) if sw is True else a.reshape(h,w)
        c=np.frombuffer(D,np.uint8,1024,q).reshape(256,4); k=np.arange(256); c=c[(k&~0x18)|((k&8)<<1)|((k&16)>>1)]
    else:
        a=np.frombuffer(D,np.uint8,w*h//2,R['p']); i=np.stack([a&15,a>>4],-1).reshape(h,w); c=np.frombuffer(D,np.uint8,64,q).reshape(16,4)
    c=c.copy(); c[:,3]=np.minimum(255,c[:,3].astype(int)*255//128); import rec; rec.pix(D,R,q,i,c,sw); return i,c
def psppix(D,s,r):
    p,st,lw,lh,dep,mp=struct.unpack_from('<IHBBBB',D,s+r+4); mp=max(mp&63,1); w,h=1<<lw,1<<lh; hh=max(h,8); st=max(st,16)
    a=np.frombuffer(D,np.uint8,st*hh,s+p).reshape(hh//8,st//16,8,16).transpose(0,2,1,3).reshape(hh,st)
    i=(np.stack([a&15,a>>4],-1).reshape(hh,-1) if dep==4 else a)[:h,:w]
    q=s+p; x=st; y=h
    for _ in range(mp): q+=max(x,16)*max(y,8); x//=2; y//=2
    return i,np.frombuffer(D,np.uint8,4<<dep,q).reshape(-1,4),dict(w=w,h=h,dep=dep,mips=mp,st=st,data=s+p,pal=q)
