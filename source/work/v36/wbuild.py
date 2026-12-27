"""V34 world files: PSP base + larger PS2 textures"""
import sys,zlib,struct,os; sys.path[:0]=['/home/claude/v33','/home/claude/hd']
from wtex import *
def grow(d,app):
    """insert app before the relocation table; returns new file (header updated) and the offset where app starts"""
    h=list(struct.unpack_from('<6I',d,0)); assert h[3]==h[4]; de=h[3]; at=(de+15)&~15; app=bytes(at-de)+app; app+=bytes(-len(app)%16)
    n=bytearray(d[:de]+app+d[de:]); struct.pack_into('<3I',n,8,h[2]+len(app),h[3]+len(app),h[4]+len(app)); return n,at
def textures(N,log=print):
    P,S=World(N,'psp'),World(N,'ps2'); d=bytearray(P.d); app=b''; new=[]; k=inp=0
    for a,b in sorted(pairs(N).items()):
        I=pinfo(P.d,P.res[a]); R=ps2raster(S.d,0,S.res[b])
        if R['w']*R['h']<=I['w']*I['h'] or R['dep'] not in(4,8): continue
        i,c=ps2pix(S.d,R); x,m=encode(i,c,R['dep']); x+=bytes(-len(x)%16)
        lw,lh=R['w'].bit_length()-1,R['h'].bit_length()-1; hd=(I['x']&0xffff0088)|{4:4,8:5}[R['dep']]|(min(m,8)-1)<<4|lw<<8|lh<<12
        old=pspsize(I['w'],I['h'],I['dep'],I['mips'])+(4<<I['dep'])
        if len(x)<=old: at=I['p']; d[at:at+len(x)]=x; inp+=1
        else: at=None; new.append((P.res[a],len(app))); app+=x
        struct.pack_into('<I',d,P.res[a],hd); k+=1
    n,at=grow(d,app)
    for r,o in new: struct.pack_into('<I',n,r+4,at+o)
    log(N,'texturen',k,'op dezelfde plek',inp,'bestand',len(P.d)>>10,'->',len(n)>>10,'KB'); return n
if __name__=='__main__':
    for N in('BEACH','MAINLA','MALL'):
        n=textures(N); z=zlib.compress(bytes(n),9); open('/home/claude/v36/%s.LVZ'%N,'wb').write(z); open('/home/claude/v36/%s.lvu'%N,'wb').write(n); print('  LVZ',len(z)>>10,'KB')
