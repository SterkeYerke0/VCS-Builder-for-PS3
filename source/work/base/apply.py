"""Applies base.lst to the original executable: apply.py ORIGINAL.elf base.lst OUT.elf

base.lst holds the layer that V24 up to V29 built up: controls, menu lines, trails, 60 fps, clipping on the FPU, and a pass
over all code that threads jumps and fills delay slots. The scripts of that pass and of a few in-between steps were not kept,
so the result is written down here, one instruction a line: address, word, and what it says.

  text ADDRESS         words from there on replace the original ones
  new ADDRESS          words in the new part behind the variables of the game
  drop / add TYPE      relocations of the text that go or come"""
import struct,sys
def sections(d):
    o,=struct.unpack_from('<I',d,0x20); n,x=struct.unpack_from('<HH',d,0x30); return o,[list(struct.unpack_from('<10I',d,o+40*i)) for i in range(n)]
def main(src,lst,out):
    d=open(src,'rb').read(); so,S=sections(d); ph=struct.unpack_from('<I',d,0x1c)[0]+32
    off,va,_,fs,ms=struct.unpack_from('<5I',d,ph+4)
    words={}; drop=set(); add=[]; size=0; mode=None
    for l in open(lst):
        l=l.split(';')[0].split()
        if not l or l[0][0]=='#': continue
        if l[0]=='size': size=int(l[1],16)
        elif l[0] in('text','new'): mode='w'; a=int(l[1],16)
        elif l[0] in('drop','add'): mode=l[0]; t=int(l[1])
        elif mode=='w': words[a]=int(l[0],16); a+=4
        elif mode=='drop': drop.update((int(x,16),t) for x in l)
        else: add+=[(x,t) for x in l]                     # ADDRESS@PLACE in the table
    seg1=bytearray(d[0x80:off]); seg2=bytearray(d[off:off+fs]).ljust(size,b'\0')
    for a,w in words.items(): struct.pack_into('<I',*((seg2,a-va) if a>=va else (seg1,a)),w)
    head=bytearray(d[:0x80]); struct.pack_into('<2I',head,ph+16,size,size)
    k=next(i for i,s in enumerate(S) if s[1]==0x700000a0); r=S[k]; R=[struct.unpack_from('<2I',d,r[4]+8*i) for i in range(r[5]//8)]
    n0=len(R); R=[x for x in R if x not in drop]; assert n0-len(R)==len(drop),(n0-len(R),len(drop)); R=place(R,add)
    rel=b''.join(struct.pack('<2I',*x) for x in R); n0=len(rel); rel=rel.ljust(r[5],b'\0'); end=max(s[4]+s[5] for s in S if s[1]!=8); at=off+fs; new=bytes(head+seg1+seg2)
    delta=len(new)-at; tail=d[r[4]+r[5]:]; new+=rel; shift=len(new)-(r[4]+r[5]); new+=tail; new=bytearray(new)
    r4=r[4]; r5=r[5]
    for s in S[1:]:
        if s[4]>=r4+r5: s[4]+=shift
        elif s[4]>=at or s[1]==8: s[4]+=delta
    S[k][4]=r4+delta; S[k][5]=n0
    for i,s in enumerate(S): struct.pack_into('<10I',new,so+shift+40*i,*s)
    struct.pack_into('<I',new,0x20,so+shift); open(out,'wb').write(new)
def place(R,add):
    for x,t in add:
        a,i=x.split('@'); R.insert(int(i),(int(a,16),t))
    return R
if __name__=='__main__': main(*sys.argv[1:4])
