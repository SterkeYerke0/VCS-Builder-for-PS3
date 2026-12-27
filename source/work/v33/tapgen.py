"""tapgen.py : makes taps.h, the points of the blur layers of the trails, from taps.txt (u,v,x,y,z; four layers of 8 points; first one covers x 0..119).
Half a step instead of a whole one: the work picture has half the points of the PS2's 256x256, so the glow is as narrow as on PS2. Every layer covers
the whole picture; the outer points repeat, as on PS2. Point: u,v as floats, x,y,z as 16 bits"""
import os,struct
H=os.path.dirname(os.path.abspath(__file__)); o=[]
for l in open(H+'/taps.txt'):
    n=[int(x) for x in l.split(',')]; w=[]
    for i in range(32):
        u,v,x,y,_=n[5*i:5*i+5]; l_,m=u-x,v-y; a,b=.5*l_,.5*m
        if l_<0 and x==1: x=0
        elif l_>0 and x==119: x,a=120,0.
        if m<0 and y==1: y=0
        elif m>0 and y==135: y,b=136,0.
        w+=struct.unpack('<4I',struct.pack('<2f4h',x+a,y+b,x,y,0,0))
    o.append('{'+','.join('0x%x'%x for x in w)+'}')
# the picture is 120 columns wide in a block of 128. At a higher resolution the filter reads just past column 120, where other pictures leave their remains:
# a light line at the right edge of the screen. So the last column goes on for two more, and no layer reads past 119.75
# four rounds of two layers: steps of .316 and .632 on both diagonals, 1.1 times as wide; the first 8 lines go from no step to a whole one
def two(d,e):
    w=[]; fu=lambda x:119.75 if x>120 else min(119.75,x+(0 if x==0 and d<0 else d)); fv=lambda y:y+(0 if (y==0 and e<0) or (y==136 and e>0) else e); X=(0,32,64,96,120,122); Y=(0,8,136)
    for a,b in zip(X,X[1:]):
        for p,q in zip(Y,Y[1:]):
            for x,y in((a,p),(b,q)): w+=struct.unpack('<4I',struct.pack('<2f4h',fu(x),fv(y),x,y,0,0))
    return w
D=[.316/2**.5*1.1,.632/2**.5*1.1]; R=[(D[0],D[0]),(D[0],-D[0]),(D[1],D[1]),(D[1],-D[1])]; T=['{'+','.join('0x%x'%x for x in two(d,e)+two(-d,-e))+'}' for d,e in R]
open(H+'/taps.h','w').write('/* made by tapgen.py */\nstatic const u32 y_tapf[2][128]={'+','.join(o)+'};\nstatic const u32 y_tap2[4][160]={'+','.join(T)+'};\n')
