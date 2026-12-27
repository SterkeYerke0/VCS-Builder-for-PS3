import sys
from build import *
# routines.txt: the routines that are worth translating, in order. They were chosen with counts of how often every instruction
# runs in a frame (driving, walking, cutscenes): at most 12 bytes of growth per VFPU instruction removed (sel.py, est.py)
def nops(o):
    # the routine at 0x688ce0 still copied a meaningless fourth lane with a VFPU store
    w=o.c.P.w(0x688d64); assert w>>26==0x3a,hex(w)
    o.words[0x688d64]=0
    # 0x657ec clears twenty lists one halfword at a time
    W=o.c.P.w; assert W(0x65a4c)==0x34040000 and W(0x65a50)==0x97b20044 and W(0x65a54)==0x8fb00048 and W(0x65a74)==0x14a0fff8
    for a,w in zip(range(0x65a4c,0x65a7c,4),(0x97b20044,0x8fb00048,0x02112021,(3<<26)|(o.hand['clr128']>>2),0x24840026,0x10000005,0)): o.words[a]=w
    for a in range(0x65a68,0x65a7c,4): o.words[a]=0
    o.newrel.append((None,0x65a58,4,0))
    # the search through the display list for the trails
    assert W(0x686e5c)==0x2508fffc and W(0x686eac)==0x170dffeb,(hex(W(0x686eac)))
    for a in range(0x686e5c,0x686eb4,4): o.words[a]=0
    o.words[0x686e5c]=(3<<26)|(o.hand['dl_scan']>>2); o.newrel.append((None,0x686e5c,4,0)); o.words[0x686e64]=0x10000013
    # trails: the sprites of a pass in one draw (V31B)
    for l in open('/home/claude/v32/trails_sprites.lst'):
        l=l.split(';')[0].split()
        if l[0]=='text': a=int(l[1],16)
        else: assert a not in o.words; o.words[a]=int(l[0],16); a+=4
def counts():
    import numpy as np
    f=np.zeros(TEXT_END//4+1); q=[l.split() for l in open('/home/claude/v32/counts.txt') if l[0]!='#']
    for (a,v),(b,_) in zip(q,q[1:]+[['%x'%TEXT_END,0]]): f[int(a,16)//4:int(b,16)//4]=float(v)
    return f
def main(out):
    c=Ctx('/home/claude/v29/PSP_GAME/SYSDIR/EBOOT.BIN'); es=[int(x,16) for x in open('/home/claude/v32/routines.txt').read().split()]
    c.freq=counts()
    ems,bad=translate(c,es)
    print(len(ems),'translated',len(bad),'failed',{hex(k):v for k,v in bad.items()})
    op=[(hex(e),x) for e,x in closure(c,ems)]; print('open',op)
    o=Out(c,ems,test=False,extra=nops); X=o.write(out); print('ext',X,'free left',sum(b-a for a,b in o.free),'relocs',o.nrel)
    old=sum(len(c.P.F[e].ins) for e in ems)*4; new=sum(m.size() for m in ems.values()); print('orig bytes',old,'new',new)
    with open(out+'.map','w') as f:
        for e,m in sorted(ems.items(),key=lambda x:o.at[x[0]]): [f.write('%x %x %x\n'%(b0,4*(j-i),e)) for b0,i,j in o.pos.get(e,())]
        for n,a in sorted(o.hand.items(),key=lambda x:x[1]): f.write('%x %x %x\n'%(a,(o.obj[3][n]+3)&~3,{v:k for k,v in HAND.items() if v}.get(n,{'vert_line':0xb026c,'proc_line':0xafcec,'near_tris':0xac8ac,'one_tri':0xac8b0,'closest':0xacbd0}.get(n,0x657ec))))
    open(out+'.sym','w').write(''.join('%x %x %s\n'%(a,(o.obj[3][n]+3)&~3,n) for n,a in sorted(o.hand.items(),key=lambda x:x[1]))+'%x %x clipdrv\n'%(o.newclip,4096))
    return c,o,ems
if __name__=='__main__': main(sys.argv[1])
