"""Clip driver with per-chunk bounds (replaces the per-vertex scan of 0x689530).

Same decisions as V29 for every triangle that is looked at; a run of 16 triangles is skipped only when its
box is (with a margin) completely inside all four planes or completely outside one of them."""
import sys; sys.path.insert(0,'/home/claude/bloom')
from asm2 import A
import struct
FLUSH=0x2054d8; LEGACY=0x689530; CLIP=0x204f00; HOME=0x68b000; PT=0x68b400; WPL=0x45c7b0
K=8; LK=3; ARENA=48*1024; NENT=64; WAYS=8; NT=NENT+WAYS-1; DATA=16+NT*16+ARENA      # state, table, arena
FR=0xE0; TAB=0x70; MA=0xB0
class B(A):
    def __init__(s,base): super().__init__(base); s.rel={}
    def la(s,r,a): s.rel[len(s.w)]=5; s.lui(r,(a+0x8000)>>16); s.rel[len(s.w)]=6; s.I(9,r,r,a&0xffff)
    def jal(s,a): s.rel[len(s.w)]=4; s.w.append((3<<26)|(a>>2))
    def j(s,a): s.rel[len(s.w)]=4; s.w.append((2<<26)|(a>>2))
    def ball(s,l): s._br(0x04110000,l)
    def mult(s,rs,rt): s.Rr(rs,rt,'zero',0,0x18)
    def lwr(s,rt,off,rs): s.I(0x26,rs,rt,off)
    def lwl(s,rt,off,rs): s.I(0x22,rs,rt,off)
    def mflo(s,rd): s.Rr('zero','zero',rd,0,0x12)
    def bgez(s,rs,l): 
        from asm2 import R
        s._br((1<<26)|(R[rs]<<21)|(1<<16),l)
def make(base,data,clip,legacy=LEGACY,flush=FLUSH,end=None,st=0x68b240):
    a=B(base); ST=data; TB=data+16; AR=data+16+NT*16
    S=['s0','s1','s2','s3','s4','s5','s6','s7','fp']
    # ---- can this call use the short cut?
    a.la('t8',HOME)
    a.lw('t0',124,'t8'); a.lw('t1',252,'t8'); a.lw('t2',380,'t8'); a.lw('t3',508,'t8')
    a.or_('t0','t0','t1'); a.or_('t2','t2','t3'); a.or_('t0','t0','t2'); a.sll('t0','t0',1)
    a.andi('t1','a0',1); a.or_('t0','t0','t1')
    a.addiu('t2','a1',-3); a.sltiu('t2','t2',ARENA//28*K-3); a.xori('t2','t2',1); a.or_('t0','t0','t2')
    a.bnez('t0','legacy'); a.nop()
    a.addiu('sp','sp',-FR); a.sw('ra',0,'sp')
    for i,r in enumerate(S): a.sw(r,4+4*i,'sp')
    a.sw('a0',0x28,'sp'); a.sw('a1',0x2c,'sp'); a.sw('zero',0xd4,'sp')
    if end: a.la('t0',st); a.addiu('t1','zero',-1); a.sw('t1',0,'t0'); a.sw('t1',4,'t0'); a.sw('zero',8,'t0')
    for i in range(12): a.swc1(20+i,0x40+4*i,'sp')
    # ---- planes: table of scaled (x,y,z,-w); m, a, b and the margin
    a.lui('t0',0x3800); a.mtc1('t0',0)                      # 2^-15
    for p in range(4):
        o=64+128*p
        for k in range(4): a.lwc1(1+k,o+4*k,'t8')
        for k in range(3): a.muls(5+k,1+k,0); a.swc1(5+k,TAB+16*p+4*k,'sp')
        a.negs(8,4); a.swc1(8,TAB+16*p+12,'sp')
        for k in range(4): a.swc1(1+k,0xd0+4*k,'sp') if False else None
        # keep unscaled copies in f12.. (p0:12-15 p1:16-19 p2:20-23 p3:24-27)
        for k in range(4): a.movs(12+4*p+k,1+k)
    a.lui('t0',0x3e80); a.mtc1('t0',1)                      # 0.25
    a.lui('t0',0x3f00); a.mtc1('t0',2)                      # 0.5
    a.lui('t0',0x3880); a.mtc1('t0',3)                      # 2^-14
    a.mtc1('zero',30); a.mtc1('zero',31)
    for k in range(4):
        a.adds(4,12+k,16+k); a.adds(5,20+k,24+k)            # p0+p1 , p2+p3
        a.subs(6,4,5); a.abss(6,6); a.adds(30,30,6)
        a.adds(4,4,5); a.muls(4,4,1)                        # m
        a.abss(7,4); a.muls(7,7,3); a.adds(30,30,7)
        a.subs(8,12+k,16+k); a.muls(8,8,2)                  # a
        a.subs(9,20+k,24+k); a.muls(9,9,2)                  # b
        if k<3: a.muls(4,4,0); a.muls(8,8,0); a.muls(9,9,0)
        a.movs(12+k,4); a.movs(16+k,8); a.movs(20+k,9)
    for k in range(4): a.swc1(12+k,MA+4*k,'sp'); a.swc1(16+k,MA+16+4*k,'sp')
    a.swc1(20,MA+32,'sp')
    for k in range(3):
        a.abss(4,12+k); a.abss(5,16+k); a.abss(6,20+k); a.adds(24+k,4,5); a.adds(27+k,4,6)
    # ---- bounds: cached?
    a.srl('t0','a0',4); a.srl('t1','a0',11); a.xor_('t0','t0','t1'); a.andi('t0','t0',NENT-1); a.sll('t0','t0',4)
    a.la('t1',TB); a.addu('t0','t0','t1'); a.sw('t0',0xd8,'sp'); a.addiu('t3','t0',16*WAYS)
    a.lab('look'); a.lw('t1',0,'t0'); a.lw('t2',4,'t0')
    a.bne('t1','a0','look2'); a.nop()
    a.beq('t2','a1','have'); a.lw('v0',8,'t0')
    a.lab('look2'); a.addiu('t0','t0',16); a.bne('t0','t3','look'); a.nop()
    a.ball('build'); a.nop(); a.b('have2'); a.nop()
    a.lab('have'); a.sw('t0',0x38,'sp')
    a.lab('have2')
    a.move('s1','v0'); a.lw('s4',0x28,'sp'); a.lw('s2',0x2c,'sp'); a.addiu('s2','s2',-2)
    a.move('s0','s4'); a.move('s3','zero'); a.move('s5','zero'); a.move('s6','zero'); a.move('s7','zero')
    # ---- one chunk of 16 triangles
    a.lab('chunk')
    a.lw('t0',24,'s1'); a.lwr('t1',4,'s0'); a.lwl('t1',7,'s0')
    a.bne('t0','t1','stale'); a.lwc1(0,0,'s1')
    for k in range(1,6): a.lwc1(k,4*k,'s1')
    a.muls(6,0,12); a.muls(7,0,16); a.muls(8,0,20)
    a.muls(11,1,13); a.adds(6,6,11); a.muls(11,1,17); a.adds(7,7,11); a.muls(11,1,21); a.adds(8,8,11)
    a.muls(11,2,14); a.adds(6,6,11); a.muls(11,2,18); a.adds(7,7,11); a.muls(11,2,22); a.adds(8,8,11)
    a.adds(6,6,15); a.adds(7,7,19); a.adds(8,8,23)
    a.muls(9,3,24); a.muls(10,3,27); a.muls(11,4,25); a.adds(9,9,11); a.muls(11,4,28); a.adds(10,10,11)
    a.muls(11,5,26); a.adds(9,9,11); a.muls(11,5,29); a.adds(10,10,11); a.adds(9,9,30); a.adds(10,10,30)
    a.abss(0,7); a.abss(1,8); a.adds(2,6,0); a.adds(3,6,1)
    a.clts(9,2); a.adds(4,2,9); a.bc1t('skip'); a.adds(5,3,10)
    a.clts(10,3); a.nop(); a.bc1t('skip'); a.nop()
    a.clts(4,31); a.subs(4,6,0); a.bc1f('partA'); a.adds(4,4,9)
    a.clts(5,31); a.subs(5,6,1); a.bc1f('partB'); a.adds(5,5,10)
    a.lab('skip'); a.move('s6','zero')
    a.lab('next')
    a.addiu('s2','s2',-K); a.addiu('s0','s0',10*K); a.addiu('s1','s1',28)
    a.bgtz('s2','chunk'); a.addiu('s3','s3',K)
    # ---- the rest of the strip
    a.lw('t0',0x2c,'sp'); a.addiu('t0','t0',-2); a.subu('a1','t0','s5'); a.blez('a1','exit')
    a.sll('a0','s5',3); a.addu('a0','a0','s5'); a.addu('a0','a0','s5'); a.addu('a0','a0','s4')
    a.jal(flush); a.andi('a2','s5',1)
    a.lab('exit')
    if end:
        a.lw('t0',0xd4,'sp'); a.beqz('t0','exit2'); a.nop(); a.jal(end); a.nop()
        a.lab('exit2')
    a.lw('ra',0,'sp')
    for i,r in enumerate(S): a.lw(r,4+4*i,'sp')
    for i in range(12): a.lwc1(20+i,0x40+4*i,'sp')
    a.jr('ra'); a.addiu('sp','sp',FR)
    a.lab('legacy'); a.addiu('sp','sp',-16); a.sw('ra',0,'sp'); a.ball('mkpt'); a.nop(); a.lw('ra',0,'sp'); a.j(legacy); a.addiu('sp','sp',16)
    # ---- which planes cut the box?
    a.lab('partA')              # planes 0/1 ; f4 = (m-|a|)+ra
    a.clts(5,31); a.nop(); a.bc1f('full'); a.nop()
    a.clts(4,31); a.nop(); a.bc1f('full'); a.nop()
    a.clts(31,7); a.addiu('t9','zero',1); a.bc1t('single'); a.nop()
    a.b('single'); a.addiu('t9','zero',2)
    a.lab('partB')              # planes 2/3 ; f5 = (m-|b|)+rb
    a.clts(5,31); a.nop(); a.bc1f('full'); a.nop()
    a.clts(31,8); a.addiu('t9','zero',3); a.bc1t('single'); a.nop()
    a.addiu('t9','zero',4)
    # ---- one plane
    a.lab('single')
    a.sltiu('t0','s2',K+1); a.sll('t1','s2',3); a.addu('t1','t1','s2'); a.addu('t1','t1','s2'); a.addiu('t7','zero',10*K); a.movn('t7','t1','t0')
    a.addiu('t6','s0',20); a.addu('t7','t7','t6')
    a.sll('t8','t9',4); a.addu('t8','t8','sp')
    for k in range(4): a.lwc1(3+k,TAB-16+4*k,'t8')
    a.beq('s6','t9','s_in'); a.nop()
    a.move('t6','s0'); a.move('s6','t9'); a.move('s7','zero')
    a.lab('s_in'); a.lh('t0',4,'t6')
    a.lab('s_l')
    a.lh('t1',6,'t6'); a.lh('t2',8,'t6'); a.mtc1('t0',0); a.mtc1('t1',1); a.mtc1('t2',2)
    a.cvt_s_w(0,0); a.cvt_s_w(1,1); a.cvt_s_w(2,2)
    a.muls(0,0,3); a.muls(1,1,4); a.muls(2,2,5); a.adds(0,0,1); a.sll('s7','s7',1); a.adds(0,0,2); a.andi('s7','s7',7)
    a.clts(6,0); a.addiu('t6','t6',10); a.bc1f('s_0'); a.addiu('t0','s7',1)
    a.ori('s7','s7',1); a.addiu('t0','s7',1)
    a.lab('s_0'); a.andi('t0','t0',6); a.bnez('t0','s_x'); a.nop()
    a.lab('s_n'); a.bne('t6','t7','s_l'); a.lh('t0',4,'t6')
    a.b('next'); a.nop()
    a.lab('s_x'); a.ball('cross'); a.nop()
    a.beqz('v0','s_n'); a.nop()
    a.sll('t8','s6',4); a.addu('t8','t8','sp')
    for k in range(4): a.lwc1(3+k,TAB-16+4*k,'t8')
    for k in range(8): a.lwc1(12+k,MA+4*k,'sp')
    a.b('s_n'); a.nop()
    # ---- all four planes
    a.lab('full')
    a.sltiu('t0','s2',K+1); a.sll('t1','s2',3); a.addu('t1','t1','s2'); a.addu('t1','t1','s2'); a.addiu('t7','zero',10*K); a.movn('t7','t1','t0')
    a.addiu('t6','s0',20); a.addu('t7','t7','t6'); a.addiu('t9','zero',5)
    for k in range(16): a.lwc1(5+k,TAB+4*k,'sp')
    a.beq('s6','t9','f_in'); a.nop()
    a.move('t6','s0'); a.move('s6','t9'); a.move('s7','zero')
    a.lab('f_in'); a.lh('t0',4,'t6')
    a.lab('f_l')
    a.lh('t1',6,'t6'); a.lh('t2',8,'t6'); a.mtc1('t0',0); a.mtc1('t1',1); a.mtc1('t2',2)
    a.cvt_s_w(0,0); a.cvt_s_w(1,1); a.cvt_s_w(2,2)
    a.muls(3,0,5); a.muls(4,1,6); a.adds(3,3,4); a.muls(4,2,7); a.adds(3,3,4)
    a.clts(8,3); a.muls(3,0,9); a.bc1f('f_0'); a.sll('s7','s7',8)
    a.ori('s7','s7',1)
    a.lab('f_0'); a.muls(4,1,10); a.adds(3,3,4); a.muls(4,2,11); a.adds(3,3,4)
    a.clts(12,3); a.muls(3,0,13); a.bc1f('f_1'); a.muls(4,1,14)
    a.ori('s7','s7',2)
    a.lab('f_1'); a.adds(3,3,4); a.muls(4,2,15); a.adds(3,3,4)
    a.clts(16,3); a.muls(3,0,17); a.bc1f('f_2'); a.muls(4,1,18)
    a.ori('s7','s7',4)
    a.lab('f_2'); a.adds(3,3,4); a.muls(4,2,19); a.adds(3,3,4)
    a.clts(20,3); a.addiu('t6','t6',10); a.bc1f('f_3'); a.sll('t0','s7',8)
    a.ori('s7','s7',8); a.sll('t0','s7',8)
    a.lab('f_3'); a.beqz('t0','f_n'); a.srl('t1','t0',8)
    a.and_('t1','t1','t0'); a.srl('t1','t1',8); a.and_('t1','t1','t0'); a.beqz('t1','f_x'); a.nop()
    a.lab('f_n'); a.bne('t6','t7','f_l'); a.lh('t0',4,'t6')
    for k in range(9): a.lwc1(12+k,MA+4*k,'sp')
    a.b('next'); a.nop()
    a.lab('f_x'); a.ball('cross'); a.nop()
    a.beqz('v0','f_n'); a.nop()
    for k in range(16): a.lwc1(5+k,TAB+4*k,'sp')
    a.b('f_n'); a.nop()
    # ---- a triangle that crosses a plane: t6 = end of its last vertex.  v0=0: nothing was drawn
    a.lab('cross')
    a.addiu('t0','t6',-30); a.subu('t9','t0','s0'); a.bltz('t9','x_no'); a.nop()      # only priming the history
    a.lhu('t1',4,'t0'); a.lhu('t2',6,'t0'); a.lhu('t3',8,'t0')
    a.lhu('t4',14,'t0'); a.lhu('t5',16,'t0'); a.lhu('v1',18,'t0')
    a.lhu('a0',24,'t0'); a.lhu('a1',26,'t0'); a.lhu('a2',28,'t0')
    def same(p,q):
        a.xor_('v0',p[0],q[0]); a.xor_('a3',p[1],q[1]); a.or_('v0','v0','a3'); a.xor_('a3',p[2],q[2]); a.or_('v0','v0','a3'); a.beqz('v0','x_no'); a.nop()
    P=('t1','t2','t3'); Q=('t4','t5','v1'); R_=('a0','a1','a2')
    same(P,Q); same(Q,R_); same(P,R_)
    a.sw('ra',0x3c,'sp'); a.sw('t7',0x34,'sp'); a.move('fp','t6')
    a.addiu('t0','zero',205); a.mult('t9','t0'); a.mflo('t0'); a.srl('t0','t0',11); a.addu('t0','t0','s3')     # triangle number
    a.sw('t0',0x30,'sp'); a.subu('a1','t0','s5'); a.blez('a1','x_c'); a.nop()
    a.sll('a0','s5',3); a.addu('a0','a0','s5'); a.addu('a0','a0','s5'); a.addu('a0','a0','s4')
    a.jal(flush); a.andi('a2','s5',1)
    a.lab('x_c')
    a.lw('t0',0xd4,'sp'); a.bnez('t0','x_p'); a.addiu('t0','zero',1)
    a.ball('mkpt'); a.sw('t0',0xd4,'sp')
    a.lab('x_p')
    a.lw('t0',0x30,'sp'); a.addiu('s5','t0',1); a.addiu('a0','fp',-30)
    a.jal(clip); a.andi('a1','t0',1)
    a.lw('ra',0x3c,'sp'); a.lw('t7',0x34,'sp'); a.move('t6','fp')
    a.jr('ra'); a.addiu('v0','zero',1)
    a.lab('x_no'); a.jr('ra'); a.move('v0','zero')
    # ---- mesh memory was reused for something else
    a.lab('stale'); a.lw('t0',0x38,'sp'); a.ball('build'); a.sw('zero',0,'t0')
    a.sll('t0','s3',3); a.subu('t0','t0','s3'); a.srl('t0','t0',LK-2); a.addu('s1','v0','t0'); a.b('chunk'); a.nop()
    # ---- clip planes in mesh space for 0x204f00 (uses t8, t9, v1, f0-f11)
    a.lab('mkpt')
    a.la('t8',HOME); a.la('t9',WPL); a.la('v1',PT); a.addiu('t0','v1',64)
    a.lab('p_l')
    for k in range(4): a.lwc1(k,4*k,'t9')
    for i in range(4):
        for k in range(4):
            a.lwc1(4+(k>0),4*(24+i+32*k),'t8'); a.muls(4+(k>0),4+(k>0),k)
            if k: a.adds(4,4,5)
        a.swc1(4,4*i,'v1')
    a.addiu('v1','v1',16); a.bne('v1','t0','p_l'); a.addiu('t9','t9',16)
    a.jr('ra'); a.nop()
    # ---- compute the boxes (leaf; keeps f12-f31, s0-s7)
    a.lab('build')
    a.lw('a0',0x28,'sp'); a.lw('a1',0x2c,'sp')
    a.addiu('a2','a1',-2); a.addiu('t0','a2',K-1); a.srl('t0','t0',LK); a.sll('t1','t0',5); a.sll('t0','t0',2); a.subu('t0','t1','t0')      # bytes
    a.la('t8',ST); a.lw('t1',0,'t8'); a.addu('t2','t1','t0'); a.li('t3',ARENA); a.slt('t3','t3','t2')
    a.beqz('t3','b_ok'); a.nop()
    a.move('t1','zero'); a.move('t2','t0')                      # wrap around
    a.lab('b_ok'); a.sw('t2',0,'t8'); a.addiu('v0','t8',16+NT*16); a.addu('t2','t2','v0'); a.addu('v0','v0','t1')
    # forget the meshes whose boxes are about to be overwritten: [v0,t2)
    a.addiu('t4','t8',16); a.addiu('t5','t4',NT*16)
    a.lab('b_ev'); a.lw('t6',8,'t4'); a.lw('t7',12,'t4')
    a.sltu('t6','t6','t2'); a.sltu('t7','v0','t7'); a.and_('t6','t6','t7'); a.beqz('t6','b_ek'); a.addiu('t4','t4',16)
    a.sw('zero',-16,'t4'); a.sw('zero',-8,'t4'); a.sw('zero',-4,'t4')
    a.lab('b_ek'); a.bne('t4','t5','b_ev'); a.nop()
    # a free place near the hash position, else that one
    a.lw('t9',0xd8,'sp'); a.move('t4','t9'); a.addiu('t5','t9',16*WAYS)
    a.lab('b_pr'); a.lw('t6',0,'t4'); a.beqz('t6','b_fr'); a.addiu('t4','t4',16)
    a.bne('t4','t5','b_pr'); a.nop(); a.b('b_us'); a.nop()
    a.lab('b_fr'); a.addiu('t9','t4',-16)
    a.lab('b_us'); a.sw('t9',0x38,'sp')
    a.sw('a0',0,'t9'); a.sw('a1',4,'t9'); a.sw('v0',8,'t9'); a.sw('t2',12,'t9')
    a.move('a3','v0'); a.lui('t0',0x3f00); a.mtc1('t0',2)
    a.lab('b_ch')
    a.sltiu('t0','a2',K+1); a.sll('t1','a2',3); a.addu('t1','t1','a2'); a.addu('t1','t1','a2'); a.addiu('v1','zero',10*K); a.movn('v1','t1','t0')
    a.addiu('v1','v1',20); a.addu('v1','v1','a0')              # end of the vertices
    a.lh('t0',4,'a0'); a.lh('t2',6,'a0'); a.lh('t4',8,'a0'); a.move('t1','t0'); a.move('t3','t2'); a.move('t5','t4')
    a.lwr('t9',4,'a0'); a.lwl('t9',7,'a0'); a.sw('t9',24,'a3'); a.addiu('t9','a0',10)
    a.lab('b_v')
    for mn,mx,o in(('t0','t1',4),('t2','t3',6),('t4','t5',8)):
        a.lh('t6',o,'t9'); a.slt('t7','t6',mn); a.movn(mn,'t6','t7'); a.slt('t7',mx,'t6'); a.movn(mx,'t6','t7')
    a.addiu('t9','t9',10); a.bne('t9','v1','b_v'); a.nop()
    for i,(mn,mx) in enumerate((('t0','t1'),('t2','t3'),('t4','t5'))):
        a.addu('t6',mn,mx); a.subu('t7',mx,mn); a.mtc1('t6',0); a.mtc1('t7',1); a.cvt_s_w(0,0); a.cvt_s_w(1,1)
        a.muls(0,0,2); a.muls(1,1,2); a.swc1(0,4*i,'a3'); a.swc1(1,12+4*i,'a3')
    a.addiu('a2','a2',-K); a.addiu('a0','a0',10*K); a.bgtz('a2','b_ch'); a.addiu('a3','a3',28)
    a.jr('ra'); a.nop()
    a.resolve()
    return a.w,a.rel
if __name__=='__main__':
    w,r=make(0x700000,0x710000,CLIP); print(len(w)*4,'bytes',len(r))
