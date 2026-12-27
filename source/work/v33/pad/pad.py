"""Controller picture for the CONTROLS page: own drawing of a DualShock 3, measured from a photo of the front. 4 bit, 512x512.
Drawn in millimetres on a canvas of 1024x512 units. The page shows it as 164x94, so a millimetre is 5.1 units wide and 4.449 high.
ROW: the height of the text lines on the page (2, 20, 29, 38, 47, 56, 83, middle of the letters 4.75 lower), in units."""
import sys,math; sys.path[:0]=['/home/claude/v33','/home/claude/hd','/home/claude/app']
import numpy as np, cairocffi as C
from PIL import Image
SX,SY=5.1,4.449
TALL=2                                     # 1: 512x256, 2: 512x512
Q,RAW=2,False                              # drawn this many times larger
SOFT=(.34,.34,.39)
EDGE=(.86,.86,.88); BODY=(.07,.07,.09); KEY=(.22,.22,.26); RIM=(.55,.55,.6); LINE=(.95,.95,.97)
ROW=[(y+4.75)*512/94 for y in(2,20,29,38,47,56,83)]
DX,DY=48,ROW[3]/SY                              # middle of the D-pad and of the face buttons
QX,QY=24.9,ROW[5]/SY                            # sticks
def make():
    s=C.ImageSurface(C.FORMAT_ARGB32,1024*Q,512*Q); c=C.Context(s); c.scale(Q,Q); c.set_line_join(C.LINE_JOIN_ROUND)
    def circle(x,y,r): c.new_sub_path(); c.arc(x,y,r,0,2*math.pi); c.close_path()
    def poly(*p): [(c.line_to if i else c.move_to)(*q) for i,q in enumerate(p)]; c.close_path()
    def rounded(r,*p):                                          # polygon with round corners
        n=len(p); m=lambda a,b:((a[0]+b[0])/2,(a[1]+b[1])/2); c.move_to(*m(p[-1],p[0]))
        for i in range(n):
            u,v,w=p[i-1],p[i],p[(i+1)%n]; k=r[i] if isinstance(r,(list,tuple)) else r
            e=lambda a:(v[0]+(a[0]-v[0])*min(1,k/math.dist(a,v)),v[1]+(a[1]-v[1])*min(1,k/math.dist(a,v))); f,g=e(u),e(w)
            c.line_to(*f); c.curve_to(*((f[0]+2*v[0])/3,(f[1]+2*v[1])/3),*((g[0]+2*v[0])/3,(g[1]+2*v[1])/3),*g)
        c.close_path()
    def paint(fill,line=EDGE,w=1.):
        c.set_source_rgb(*fill); c.fill_preserve(); c.set_source_rgb(*line); c.set_line_width(w); c.stroke()
    def both(f):
        for m in(1,-1): c.save(); c.scale(m,1); f(m); c.restore()
    c.save(); c.translate(512,0); c.scale(SX,SY)
    def shoulder(m):                                            # from the front only a low, tapered part shows behind the disc
        rounded([4.5,4.5,.1,.1],(-DX-10.8,DY-34.9),(-DX+11,DY-34.9),(-DX+14.2,DY-17),(-DX-13.6,DY-17)); paint(KEY)
    both(shoulder)
    def grip():
        c.move_to(-73,DY); c.curve_to(-76.5,68,-79,82,-80,95); c.curve_to(-81,107,-74,113.6,-64.5,113.6); c.curve_to(-56,113.6,-51.5,110,-47.5,103)
        c.line_to(-36,85); c.line_to(-26,60); c.close_path()
    parts=[lambda:circle(-DX,DY,25.2),lambda:circle(-QX,QY,16.2),lambda:circle(-QX,QY+3.6,16),grip,lambda:poly((-DX,DY-19.9),(DX,DY-19.9),(QX,82.4),(-QX,82.4))]
    for w in(1,0):                                              # outline around everything, then the inside
        def fill(m):
            for f in parts:
                f(); c.set_source_rgb(*(EDGE if w else BODY)); c.fill_preserve(); c.set_line_width(2. if w else .01); c.stroke()
        both(fill)
    def details(m):
        c.set_source_rgb(*SOFT); c.set_line_width(.7); c.arc(-DX,DY,25.2,0,2*math.pi); c.stroke()                    # edge of the disc
        a,b=6.6,19.6; poly(*[(-DX+x,DY+y) for x,y in((-a,-b),(a,-b),(a,-a),(b,-a),(b,a),(a,a),(a,b),(-a,b),(-a,a),(-b,a),(-b,-a),(-a,-a))]); c.set_line_width(.6); c.stroke()
        circle(-QX,QY,16.2); c.set_source_rgb(*BODY); c.fill_preserve(); c.set_source_rgb(*RIM); c.set_line_width(.8); c.stroke()
        circle(-QX,QY,11.2); paint(KEY,EDGE,1)
    both(details)
    for k in range(4):                                          # D-pad: four keys that point to the middle
        c.save(); c.translate(-DX,DY); c.rotate(k*math.pi/2); rounded(.9,(0,-2.4),(4.8,-6.6),(4.8,-13.9),(-4.8,-13.9),(-4.8,-6.6)); paint(KEY,EDGE,1); c.restore()
    R,A=6.2,12.9
    for x,y in((0,-A),(A,0),(0,A),(-A,0)): circle(DX+x,DY+y,R); paint(KEY,RIM,.8)
    c.set_line_width(1.2)
    c.set_source_rgb(.30,.85,.66); poly((DX,DY-A-4),(DX+3.8,DY-A+2.5),(DX-3.8,DY-A+2.5)); c.stroke()
    c.set_source_rgb(.95,.36,.38); circle(DX+A,DY,3.5); c.stroke()
    c.set_source_rgb(.45,.58,1.); x,y=DX,DY+A; c.move_to(x-3,y-3); c.line_to(x+3,y+3); c.move_to(x+3,y-3); c.line_to(x-3,y+3); c.stroke()
    c.set_source_rgb(.93,.55,.86); c.rectangle(DX-A-3,DY-3,6,6); c.stroke()
    rounded(.8,(-18.6,48.9),(-10.8,48.9),(-10.8,54.3),(-18.6,54.3)); paint(KEY,EDGE,.9); rounded(.8,(10.8,48.7),(20,51.6),(10.8,54.5)); paint(KEY,EDGE,.9)          # SELECT, START
    circle(0,60.3,4.7); paint(KEY,EDGE,1)                       # PS button
    c.restore()
    c.set_line_width(5); c.set_source_rgb(*LINE)
    a,b,u,d,e,f,g=ROW; X=lambda mm:512-mm*SX; sy=51.6*SY; k=DX-A+3.4
    for m,L in((0,[[(0,a),(X(DX),a),(X(DX),DY*SY-138)],[(0,b),(X(DX-9.6),b),(X(DX-9.6),d-22)],[(0,u),(X(DX),u)],[(0,d),(X(DX+11.6),d)],[(0,e),(X(DX),e)],[(0,f),(X(QX+9.6),f)],[(0,g),(X(7.4),g),(X(7.4),sy),(X(10.8),sy)]]),
                (1,[[(0,a),(X(DX),a),(X(DX),DY*SY-138)],[(0,b),(X(DX-A),b),(X(DX-A),d-R*SY)],[(0,u),(X(DX+5.4),u)],[(0,d),(X(DX+A+R),d)],[(0,e),(X(DX+5.4),e)],[(0,f),(X(QX+9.6),f)],[(0,g),(X(7.4),g),(X(7.4),sy),(X(10.8),sy)]])):
        c.save()
        if m: c.translate(1024,0); c.scale(-1,1)
        for p in L: [(c.line_to if i else c.move_to)(*q) for i,q in enumerate(p)]; c.stroke()
        c.restore()
    if RAW: return s
    s.flush(); H=512*Q; a=np.frombuffer(bytes(s.get_data()),np.uint8).reshape(H,s.get_stride()//4,4)[:,:1024*Q].astype(np.float32)[...,[2,1,0,3]]
    h=256*TALL; a=a.reshape(h,H//h,512,2*Q,4).mean((1,3)); al=a[...,3:]/255; return Image.fromarray(np.concatenate([np.where(al>0,a[...,:3]/np.maximum(al,1e-3),0),a[...,3:]],-1).clip(0,255).astype(np.uint8),'RGBA')
def data():
    from vcsbuild import hudpack                                # the same outcome on every computer
    return hudpack.encode(make(),(512,256*TALL))
if __name__=='__main__':
    im=make(); W=Image.new('RGBA',(1020,600),(30,5,40,255)); b=im.resize((1020,596),Image.LANCZOS); W.paste(b,(0,0),b); W.convert('RGB').save('/tmp/ctl.png')
