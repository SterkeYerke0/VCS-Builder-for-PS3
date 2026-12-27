"""V33 = V32 EBOOT + patches + compiled v33.c appended to the image"""
import sys,struct; sys.path[:0]=['/home/claude/v32']
from img import *
import cc
BASE='/home/claude/v32/EBOOT_f5.BIN'
class Post:
    def __init__(o,fn=BASE):
        o.im=Image(fn); d=o.im.d; ph=struct.unpack_from('<I',d,0x1c)[0]+32
        off,va,pa,fs,ms=struct.unpack_from('<5I',d,ph+4); assert fs==ms; o.end=o.used=(off+fs-OFF); o.ph=ph
        o.words={}; o.newrel=[]; o.drop=set()
    def w(o,a): return o.words.get(a,o.im.w(a))
    def set(o,a,new,old=None,rel=None):
        """replace an instruction; the old value must match; relocations on it go"""
        if old is not None: assert o.w(a)==old,(hex(a),hex(o.w(a)),hex(old))
        o.words[a]=new&0xffffffff
        for k in o.im.relat.get(a,()): o.drop.add(k)
        if rel: o.newrel.append((a,rel))
    def jal(o,a,t,old=None,j=False):
        if old is not None: assert o.w(a)==(3<<26|old>>2),(hex(a),hex(o.w(a)))
        o.set(a,(2 if j else 3)<<26|t>>2,rel=4)
    def data(o,b,al=16):
        o.used=(o.used+al-1)&-al; a=o.used; b=bytes(b)+b'\0'*(-len(b)%4)
        for i in range(0,len(b),4): o.words[a+i]=struct.unpack_from('<I',b,i)[0]
        o.used+=len(b); return a
    def compile(o,src):
        cc.seen.clear(); ob=cc.comp(src,'/tmp/v33'); o.sym={}; o.used=(o.used+15)&~15
        for n,a in sorted(ob[2].items(),key=lambda x:x[1]):
            o.used=(o.used+15)&~15 if n[:2]=='ro' or n in('y_rcol','y_rmi','y_rg') else o.used
            o.sym[n]=o.used; o.used+=(ob[3][n]+3)&~3
        W,R=cc.linkf(ob,o.sym)
        o.words.update(W); o.newrel+=R; return o.sym
    def write(o,fn):
        im=o.im; d=bytearray(im.d); E_=o.end; X=((o.used+15)&~15)-E_; ext=bytearray(X)
        for a,w in o.words.items():
            if a<E_: struct.pack_into('<I',d,OFF+a,w)
            else: struct.pack_into('<I',ext,a-E_,w)
        cut=OFF+E_; sh=[list(struct.unpack_from('<10I',d,im.shoff+40*i)) for i in range(im.shnum)]
        rt=[i for i in range(im.shnum) if sh[i][1]==0x700000a0 and sh[i][4]==cut][0]
        out=bytearray()
        inrt=[k for k,r in enumerate(im.rel) if cut<=r[0]<cut+sh[rt][5]]
        for k in o.drop:            # relocations outside this section become harmless (type 0)
            if not cut<=im.rel[k][0]<cut+sh[rt][5]: raise Exception('reloc elsewhere')
        for k in inrt:
            if k not in o.drop: out+=d[im.rel[k][0]:im.rel[k][0]+8]
        for va,ty in o.newrel:
            s=1 if va>=SEG1 else 0; out+=struct.pack('<II',va-(SEG1 if s else 0),ty|s<<8)
        oldn=sh[rt][5]; dl=X+len(out)-oldn; nd=d[:cut]+ext+out+d[cut+oldn:]
        so=im.shoff+(dl if im.shoff>=cut else 0); struct.pack_into('<I',nd,0x20,so)
        for i in range(im.shnum):
            if i==rt: sh[i][4]+=X; sh[i][5]=len(out)
            elif sh[i][4]>=cut+oldn and sh[i][1]!=8: sh[i][4]+=dl
            struct.pack_into('<10I',nd,so+40*i,*sh[i])
        fs,ms=struct.unpack_from('<II',nd,o.ph+16); struct.pack_into('<II',nd,o.ph+16,fs+X,ms+X)
        open(fn,'wb').write(nd); return X
