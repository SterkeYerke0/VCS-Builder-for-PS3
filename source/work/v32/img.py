"""ELF image, relocations, decoder, function discovery."""
import struct,sys,bisect,collections
OFF=0x80; TEXT_END=0x36ef1c; SEG1=0x3a5d70; CAVE=0x686b30; CAVE_END=0x68b000
class Image:
    def __init__(s,fn):
        s.d=bytearray(open(fn,'rb').read()); d=s.d
        s.shoff,=struct.unpack_from('<I',d,0x20); s.shnum,=struct.unpack_from('<H',d,0x30)
        s.rel=[]           # [fileoff, va, type, ofsseg, addrseg]
        for i in range(s.shnum):
            nm,typ,fl,addr,off,sz,lk,inf,al,es=struct.unpack_from('<10I',d,s.shoff+40*i)
            if typ==0x700000a0:
                for j in range(off,off+sz,8):
                    o,info=struct.unpack_from('<II',d,j); os_=(info>>8)&0xff; as_=(info>>16)&0xff
                    s.rel.append([j,o+(SEG1 if os_==1 else 0),info&0xff,os_,as_])
        s.relat=collections.defaultdict(list)
        for k,r in enumerate(s.rel): s.relat[r[1]].append(k)
    def w(s,va): return struct.unpack_from('<I',s.d,OFF+va)[0]
    def p(s,va,v): struct.pack_into('<I',s.d,OFF+va,v&0xffffffff)
def sx(v): return v-0x10000 if v&0x8000 else v
# ---------- VFPU register naming -> scalar index m*4+c+r*32
def vregs(v,n):
    m=(v>>2)&7; c=v&3; t=(v>>5)&1
    if n==1: return [m*4+c+((v>>5)&3)*32]
    row=((v>>6)&1) if n==3 else ((v>>5)&2)
    return [m*4+(((row+i)&3)+c*32 if t else c+((row+i)&3)*32) for i in range(n)]
def mregs(v,n):     # list indexed [j*4+i] like PPSSPP ReadMatrix, returns dict (j,i)->reg
    m=(v>>2)&7; c=v&3; t=(v>>5)&1; row=((v>>6)&1) if n==3 else ((v>>5)&2)
    r={}
    for i in range(n):
        for j in range(n):
            r[j,i]=m*4+(((row+i)&3)+((c+j)&3)*32 if t else ((c+j)&3)+((row+i)&3)*32)
    return r
def rn(r): return 'S%d%d%d'%((r>>2)&7,r&3,r>>5) if isinstance(r,int) else str(r)
def isv(w):
    o=w>>26
    return o in (0x12,0x18,0x19,0x1b,0x32,0x34,0x35,0x36,0x37,0x3a,0x3c,0x3d,0x3e,0x3f)
