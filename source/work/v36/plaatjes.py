"""plaatjes.py : pictures of loose models and people that differ on PS2, same size and layout: written over the PSP one"""
import sys; sys.path[:0]=['/home/claude/v36','/home/claude/v33','/home/claude/hd']
from texport import *
from mvgl import B1,B2,z,q
L={7616:('wfysk_boot',),7749:('barracks_slats',),7776:('logobit',),7848:('minigun',)}     # the others are in since V33
import re
_w=[int(x,16) for x in re.search(r'y_words\[\]=\{([^}]*)\}',open('/home/claude/v33/gen.h').read()).group(1).split(',') if x[:2]=='0x']; DIR=dict(zip(_w[::2],_w[1::2]))
S=open('/home/claude/ps2w/GTA3PS2.IMG','rb').read()
def run(img):
    n=0
    for i,N in L.items():
        s1=DIR.get(B1+20*i,struct.unpack_from('<I',z,B1+20*i)[0])*2048; s2=struct.unpack_from('<I',q,B2+24*i)[0]*2048; f1=struct.unpack_from('<I',img,s1+8)[0]; f2=struct.unpack_from('<I',S,s2+8)[0]
        T1={n_:r for n_,t,r in texs(img,s1,f1,'psp')}; T2={n_:r for n_,t,r in texs(S,s2,f2,'ps2')}
        for m in N:
            I=pspinfo(img,s1,T1[m]); r=ps2raster(S,s2,T2[m]); ix,p=ps2pix(S,r); a=(I['w'],I['h'],I['dep']); b=(ix.shape[1],ix.shape[0],4 if len(p)==16 else 8)
            if a!=b: print('  andere maat',i,m,a,b); continue
            x,mp=encode(ix,p[:1<<I['dep']],I['dep']); old=pspsize(*a,I['mips'])+(4<<I['dep'])
            if mp!=I['mips']:
                cut=pspsize(*a,I['mips']); full=pspsize(*a,mp); assert I['mips']<mp,(m,mp,I['mips']); x=x[:cut]+x[full:]
            assert len(x)==old,(m,len(x),old); at=s1+I['p']; img[at:at+old]=x; n+=1
    print('plaatjes vervangen',n)
if __name__=='__main__': run(bytearray(open('/home/claude/v36/GTA3PSP.IMG','rb').read()))
