"""vbgen.py : makes vbtab.h: the filter 32 -> 44.1 kHz (8 points, 441 places) as floats, and the mixing loops in assembly.
The loops keep the last 8 samples of each channel in registers (8 copies of the loop, one for every place of the oldest sample). Samples are stored as
the bits of 12582912.0 + sample, so that no move between the integer and the float registers is needed: that is slow on the PS3."""
import re,struct,os
H=os.path.dirname(os.path.abspath(__file__)); src=H+'/vbfir.txt'
F=[[int(x) for x in l.split()] for l in open(src)]; assert len(F)==221 and all(len(r)==8 for r in F)
T=F+[F[441-k][::-1] for k in range(221,441)]
o=['/* made by vbgen.py */','static const u32 y_firf[441][8]={'+','.join('{'+','.join('0x%08x'%struct.unpack('<I',struct.pack('<f',v/16384.))[0] for v in r)+'}' for r in T)+'};']
def mix(ch):
    A=[]; e=A.append; n='vb_mix%d'%ch
    e('.globl %s\n.type %s,@function\n%s: addiu $29,$29,-48'%(n,n,n))
    for i in range(12): e('swc1 $f%d,%d($29)'%(20+i,4*i))
    for i,r in enumerate((8,9,10,11,12,13,14,15)): e('lw $%d,%d($4)'%(r,4*i))              # t0 place in the filter, t1 end, t2 step, t3 length, t4 left, t5 right, t6 out, t7 count
    e('lui $24,0x4b40'); e('mtc1 $24,$f31')
    for c in range(ch):
        for i in range(8): e('lwc1 $f%d,%d($%d)'%(8*c+i,4*i,12+c))
        e('addiu $%d,$%d,32'%(12+c,12+c))
    for c in range(ch):
        for i in range(8): e('sub.s $f%d,$f%d,$f31'%(8*c+i,8*c+i))
    acc=((24,28),(26,29)); tmp=(25,27)
    for k in range(8):
        e('%s_b%d:'%(n,k)); w=lambda c,i:8*c+(k+i)%8
        for i in range(8): e('lwc1 $f%d,%d($8)'%(16+i,4*i))
        for i in range(2):
            for c in range(ch): e('mul.s $f%d,$f%d,$f%d'%(acc[c][i],16+i,w(c,i)))
        for i in range(2,8):
            for c in range(ch): e('mul.s $f%d,$f%d,$f%d'%(tmp[c],16+i,w(c,i)))
            for c in range(ch): e('add.s $f%d,$f%d,$f%d'%(acc[c][i&1],acc[c][i&1],tmp[c]))
        e('addu $8,$8,$10')
        for c in range(ch): e('add.s $f%d,$f%d,$f%d'%(acc[c][0],*acc[c]))
        e('sltu $25,$8,$9'); e('addiu $15,$15,-1')
        for c in range(ch): e('add.s $f%d,$f%d,$f31'%(acc[c][0],acc[c][0]))
        for c in range(ch): e('swc1 $f%d,%d($14)'%(acc[c][0],4*c))
        e('bnez $25,%s_c%d'%(n,k)); e('addiu $14,$14,%d'%(4*ch))
        e('subu $8,$8,$11')
        for c in range(ch): e('lwc1 $f%d,0($%d)'%(w(c,0),12+c))
        for c in range(ch): e('addiu $%d,$%d,4'%(12+c,12+c))
        for c in range(ch-1): e('sub.s $f%d,$f%d,$f31'%(w(c,0),w(c,0)))
        e('bgtz $15,%s_b%d'%(n,(k+1)%8)); e('sub.s $f%d,$f%d,$f31'%(w(ch-1,0),w(ch-1,0))); e('b %s_e'%n); e('nop')
        e('%s_c%d: bgtz $15,%s_b%d'%(n,k,n,k)); e('nop'); e('b %s_e'%n); e('nop')
    e('%s_e: sw $8,0($4)'%n); e('addiu $12,$12,-32'); e('addiu $13,$13,-32'); e('sw $12,16($4)'); e('sw $13,20($4)' if ch==2 else 'nop')
    for i in range(12): e('lwc1 $f%d,%d($29)'%(20+i,4*i))
    e('jr $31'); e('addiu $29,$29,48'); e('.size %s,.-%s'%(n,n)); return A
def adpcm():
    """vb_adN(bytes, out, shift, h, a, b): 28 samples; N = number of products of the filter. h: last sample, the one before"""
    A=[]; e=A.append
    for n in(0,1,2):
        f='vb_ad%d'%n; e('.globl %s\n.type %s,@function\n%s: lw $10,0($7)'%(f,f,f)); e('lw $11,4($7)'); e('addiu $12,$4,14'); e('ori $13,$0,32768'); e('lui $14,0x4b3f'); e('ori $14,$14,0x8000'); e('lui $15,0xf000')
        if n: e('move $2,$8'); 
        if n==2: e('move $3,$9')
        e('%s_l: lbu $24,0($4)'%f); e('addiu $4,$4,1')
        for k,(h,g) in enumerate(((10,11),(11,10))):                       # h last, g the one before: becomes the new one
            if n: e('mult $%d,$2'%h)
            e('sll $25,$24,%d'%(28-4*k))
            if k: e('and $25,$25,$15')
            e('srav $25,$25,$6')
            if n:
                e('mflo $8')
                if n==2: e('mult $%d,$3'%g)
                e('addiu $8,$8,32')
                if n==2: e('mflo $9'); e('addu $8,$8,$9')
                e('sra $8,$8,6'); e('addu $%d,$25,$8'%g)
            else: e('move $%d,$25'%g)
            e('addu $25,$%d,$13'%g)
            if n: e('srl $8,$25,16'); e('bnez $8,%s_x%d'%(f,k))
            e('addu $25,$25,$14')
            if n: e('%s_y%d:'%(f,k))
            if k: e('addiu $5,$5,8'); e('bne $4,$12,%s_l'%f); e('sw $25,-4($5)')
            else: e('sw $25,0($5)')
        e('sw $10,0($7)'); e('jr $31'); e('sw $11,4($7)')
        if n:
            for k,g in enumerate((11,10)): e('%s_x%d: sra $8,$%d,31'%(f,k,g)); e('xori $%d,$8,0x7fff'%g); e('addu $25,$%d,$13'%g); e('b %s_y%d'%(f,k)); e('addu $25,$25,$14')
        e('.size %s,.-%s'%(f,f))
    return A
def out():
    """vb_outN(in, out, count): bits of the floats to 16 bit samples, limited; count = pairs, a multiple of 4"""
    A=[]; e=A.append
    for n in(2,1):
        f='vb_out%d'%n; e('.globl %s\n.type %s,@function\n%s: lui $13,0xb4c0'%(f,f,f)); e('ori $13,$13,0x8000'); e('lui $14,0x8000'); e('ori $14,$14,0x8000')
        e('%s_l: addiu $6,$6,-4'%f)
        for k in range(4):
            e('lw $8,%d($4)'%(4*n*k))
            if n==2: e('lw $9,%d($4)'%(8*k+4))
            e('addu $8,$8,$13')
            if n==2: e('addu $9,$9,$13'); e('or $10,$8,$9'); e('srl $10,$10,16')
            else: e('srl $10,$8,16')
            e('bnez $10,%s_x%d'%(f,k)); e('sll $11,$%d,16'%(9 if n==2 else 8)); e('%s_y%d: or $11,$11,$8'%(f,k)); e('xor $11,$11,$14')
            if k<3: e('sw $11,%d($5)'%(4*k))
        e('addiu $4,$4,%d'%(16*n)); e('addiu $5,$5,16'); e('bgtz $6,%s_l'%f); e('sw $11,-4($5)'); e('jr $31'); e('nop')
        for k in range(4):
            e('%s_x%d:'%(f,k))
            for r in((8,9) if n==2 else (8,)):                              # x<0 -> 0, x>65535 -> 65535
                e('srl $10,$%d,16'%r); e('beqz $10,1f'); e('sra $10,$%d,31'%r); e('nor $%d,$10,$0'%r); e('andi $%d,$%d,65535'%(r,r)); e('1:')
            e('b %s_y%d'%(f,k)); e('sll $11,$%d,16'%(9 if n==2 else 8))
        e('.size %s,.-%s'%(f,f))
    return A
L=['.text','.set push','.set noreorder','.set noat']+mix(2)+mix(1)+adpcm()+out()+['.set pop']
o.append('__asm__(\n'+'\n'.join('"%s\\n"'%x.replace('\n','\\n') for x in L)+');')
open(H+'/vbtab.h','w').write('\n'.join(o)+'\n')
