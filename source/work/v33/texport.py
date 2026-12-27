"""better PS2 textures into GTA3PSP.IMG: rebuild texture chunks, append them, new directory entries"""
import sys,struct,collections,re,json; sys.path[:0]=['/home/claude/v33','/home/claude/hd']
from chunks import *; from ps2tex import *; import cv2
def texs(D,s,z,plat):
    o=[]; seen=set()
    for t in range(0x20,z-40,4):
        r,d,l1,l2=struct.unpack_from('<4I',D,s+t)
        if not(0x20<=r<z-16 and r%4==0 and 0x18<=l1<z and 0x18<=l2<z): continue
        m=re.match(rb'[A-Za-z0-9_\-\. ]{2,31}\0',D[s+t+16:s+t+48])
        if m and plat=='psp' and not(D[s+r+15]==0x45 and D[s+r+12] in(4,8) and struct.unpack_from('<I',D,s+r)[0]==0): continue
        if m and plat=='ps2' and struct.unpack_from('<I',D,s+r+4)[0]>>16 not in(0x45,0x25): continue
        if m and r not in seen: seen.add(r); o.append((m.group()[:-1].decode(),t,r))
    return o
def pspsize(w,h,dep,mips):
    n=0
    for k in range(mips): n+=max((w>>k)*dep//8,16)*max(h>>k,1)
    return n
def pspinfo(D,s,r):
    p,st,lw,lh,dep,mp=struct.unpack_from('<IHBBBB',D,s+r+4); return dict(w=1<<lw,h=1<<lh,dep=dep,mips=max(mp&63,1),p=p,st=st,flag=mp&0xc0)
def psppic(D,s,I):
    w,h,dep=I['w'],I['h'],I['dep']; st=max(w*dep//8,16); hh=max(h,8); a=np.frombuffer(D,np.uint8,st*hh,s+I['p']); q=s+I['p']+pspsize(w,h,dep,I['mips'])
    if I['flag']&0x40 or 1: a=a.reshape(hh//8,st//16,8,16).transpose(0,2,1,3).reshape(hh,st)
    i=(np.stack([a&15,a>>4],-1).reshape(hh,-1) if dep==4 else a)[:h,:w]; return i,np.frombuffer(D,np.uint8,4<<dep,q).reshape(-1,4)
def swiz(b,st,h):
    if h<8 : return b.tobytes()
    return b.reshape(h//8,8,st//16,16).transpose(0,2,1,3).tobytes()
FLAG={4:0x45,8:0x25}                                      # last byte of a raster: the game takes the pixel format from this one, not from the depth
def four(i,pal,dep):
    """8 bit picture that only uses the first 16 colours: the same picture in 4 bit"""
    return (pal[:16],4) if dep==8 and int(i.max())<16 else (pal,dep)
def encode(i,pal,dep):
    """index image + palette -> PSP data with mip levels for 4 bit. Whole numbers only: the release tool does the same and must get the same bytes"""
    h,w=i.shape; out=b''; mips=1; P=pal.astype(np.int64)
    import rec; rec.tex(i,pal,dep)
    if dep==4:
        while min(w>>mips,h>>mips)>=2: mips+=1
        c=P[i]; A=c[...,3]; S=np.concatenate([c[...,:3]*A[...,None],A[...,None]],-1)
    for k in range(mips):
        W,H=w>>k,h>>k
        if k==0: ix=i
        else:
            S=S.reshape(H,2,W,2,4).sum((1,3)); n=1<<2*k; a=S[...,3:]; q=np.where(a>0,(S[...,:3]*2+a)//np.maximum(2*a,1),0); al=(2*a+n)//(2*n)
            d=2*((q.reshape(-1,1,3)-P[None,:,:3])**2).sum(-1)+3*(al.reshape(-1,1)-P[None,:,3])**2; ix=d.argmin(1).reshape(H,W)
        ix=ix.astype(np.uint8); b=(ix[:,0::2]|ix[:,1::2]<<4) if dep==4 else ix; st=max(W*dep//8,16)
        if b.shape[1]<st: b=np.pad(b,((0,0),(0,st-b.shape[1])))
        out+=swiz(b.astype(np.uint8),st,H)
    assert len(out)==pspsize(w,h,dep,mips),(w,h,dep,len(out)); return out+pal.astype(np.uint8).tobytes(),mips
def rebuild(D,s,fe,new):
    """new: {raster offset: (w,h,dep,mips,bytes)}; returns the new chunk"""
    C=bytearray(D[s:s+fe]); ident,shr,f2,de,rt,nr=struct.unpack_from('<6I',C,0); T=texs(D,s,fe,'psp'); cut=[]
    for r,(w,h,dep,mp,b) in new.items():
        I=pspinfo(D,s,r); a=I['p']; e=a+pspsize(I['w'],I['h'],I['dep'],I['mips'])+(4<<I['dep']); b=b+b'\0'*(-len(b)%16); cut.append((a,e,b,r,(w,h,dep,mp)))
    cut.sort(); 
    for x,y in zip(cut,cut[1:]): 
        if y[0]<x[1]: return None
    rel=list(struct.unpack_from('<%dI'%nr,C,rt)) if nr else []
    pos={}; 
    def mv(o): 
        sh=0
        for a,e,b,_,_ in cut:
            if o>=e: sh+=len(b)-((e-a+15)&~15 if False else (e-a))
            elif o>a: raise ValueError('pointer inside data')
        return o+sh
    for r,(w,h,dep,mp,b) in new.items(): fl=C[r+11+0] ; struct.pack_into('<HBBBB',C,r+8,max(w*dep//8,16),w.bit_length()-1,h.bit_length()-1,dep,(C[r+13]&0xc0)|mp); C[r+15]=FLAG[dep]
    ptr=[(q,struct.unpack_from('<I',C,q)[0]) for q in rel]
    for q,v in ptr: struct.pack_into('<I',C,q,mv(v))
    if nr: 
        for k,q in enumerate(rel): struct.pack_into('<I',C,rt+4*k,mv(q))
    out=b''; o=0
    for a,e,b,_,_ in cut: out+=bytes(C[o:a])+b; o=e
    out+=bytes(C[o:]); out=bytearray(out); 
    struct.pack_into('<4I',out,8,mv(f2) if f2 not in(0,) else 0,mv(de),mv(rt),nr); return bytes(out)
