"""rec.py : remembers which PS2 pieces went through a conversion (for the release tool)"""
import atexit,pickle,os
T={}; B={}; on=[0]; last=[]; OUT=os.environ.get('REC')
def pix(D,R,q,i,c,sw):
    if OUT:
        last.append((i,c,bytes(D[R['p']:q+(4<<R['dep'])]),R['w'],R['h'],R['dep'],q-R['p'],bool(sw)))
        if len(last)>400: del last[:200]
def tex(i,pal,dep):
    if not OUT: return
    for l in reversed(last):
        if l[0] is i and l[1] is pal: T[l[2]]=l[3:]+(0,); return
    for l in reversed(last):
        if l[0].shape==i.shape and (l[0]==i).all():
            if l[5]==8 and len(pal)==16:
                if (l[1][:16]==pal).all(): T[l[2]+b'4']=l[3:]+(2,); return          # 8 bit with 16 colours -> 4 bit
                continue
            if len(l[1])!=len(pal): continue
            if (l[1]==pal).all(): T[l[2]]=l[3:]+(0,); return
            c=l[1].copy(); c[0,3],c[1,3]=253,251
            if (c==pal).all(): T[l[2]+b'M']=l[3:]+(1,); return
    T[b'?%d'%len(T)]=(i.shape,dep)
def verts(kind,*a):
    if OUT and on[0]: B[(kind,)+tuple(bytes(x) for x in a)]=1
def scale(kind,raw,s2,p2,mv,sc,po):
    import numpy as np
    if OUT: B[('s%d'%kind,np.asarray(raw).astype('<i2').tobytes(),np.array(list(s2)+list(p2)+list(np.zeros(3)+mv)+list(sc)+list(po),'<f8').tobytes())]=1
if OUT: atexit.register(lambda:pickle.dump((T,B),open(OUT+'_%d.pkl'%os.getpid(),'wb')))
