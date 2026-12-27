import sys; sys.path.insert(0,'/home/claude/v33')
from texport import *
D=bytearray(open('/home/claude/game/USRDIR/RUNDATA/GTA3PSP.IMG','rb').read()); S=open('/home/claude/ps2w/GTA3PS2.IMG','rb').read(); Z=np.frombuffer(open('/home/claude/dtz/psp.dat','rb').read(),'<u4')
B={}
for i,s,fe,de in chunks(S):
    if i==b'xet\0':
        T=texs(S,s,fe,'ps2'); B.setdefault(tuple(sorted(n for n,_,_ in T)),[]).append((s,fe,T))
BN={}
for v in B.values():
    for s_,f_,T_ in v:
        for x in T_: BN.setdefault(x[0],[]).append((s_,f_,[x]))
base=len(D); dirp=[]; st=collections.Counter(); show=[]; grow=[]; orig=bytes(D); rej=[]
for i,s,fe,de in chunks(orig):
    if i!=b'xet\0': continue
    T=texs(orig,s,fe,'psp'); c=B.get(tuple(sorted(n for n,_,_ in T))); 
    if not c: st['losse koppeling']+=1; c=[y for n,_,_ in T for y in BN.get(n,())[:12]]
    if not c: continue
    N={}
    for n,t,r in T:
        I=pspinfo(orig,s,r); best=None
        for s2,f2,T2 in c:
            for n2,t2,r2 in T2:
                if n2!=n: continue
                q=ps2raster(S,s2,r2)
                if (q['w']*q['h'],q['dep'])<=(I['w']*I['h'],I['dep']) or q['w']*q['h']<I['w']*I['h'] or q['w']>256 or q['h']>256: continue
                j,p2=ps2pix(S,q); i1,p1=psppic(orig,s,I); a=p1[i1].astype(np.float32); b=cv2.resize(p2[j].astype(np.float32),(I['w'],I['h']),interpolation=cv2.INTER_AREA); d=float(np.abs(a[...,:3]*a[...,3:]/255-b[...,:3]*b[...,3:]/255).mean())
                if best is None or d<best[0]: best=(d,j,p2,q)
        if best:
            if best[0]>(22 if len(c[0][2])>1 or len(T)==1 else 14): st['ander plaatje']+=1; rej.append((n,round(best[0]))); continue
            d,j,p2,q=best; p2,dp=four(j,p2,q['dep']); b,m=encode(j,p2,dp); N[r]=(q['w'],q['h'],dp,m,b); st['%d bit'%dp]+=1; st['texturen']+=1; show.append((n,p1[i1] if False else None))
    if not N: continue
    ch=rebuild(orig,s,fe,N); k=[int(x) for x in np.where(Z==s//2048)[0] if int(Z[x+1])==(fe+2047)//2048]
    if s==0: k=[x for x in k if Z[x-1]==0xe0000]
    if ch is None or len(k)!=1: st['overgeslagen']+=1; continue
    ch2=ch+b'\0'*(-len(ch)%2048); dirp.append((k[0]*4,len(D)//2048,len(ch2)//2048)); D+=ch2; st['bestanden']+=1; grow.append((len(ch)-fe,T[0][0],fe))
open('/home/claude/v33/GTA3PSP.IMG','wb').write(D); json.dump(dirp,open('/home/claude/v33/texdir.json','w'))
print(st,'archief +%d KB'%((len(D)-base)>>10)); grow.sort(reverse=True); print('grootste groei',[(g>>10,n,f>>10) for g,n,f in grow[:8]],'gemiddeld %.1f KB'%(np.mean([g for g,_,_ in grow])/1024)); print('afgewezen',rej[:12]); print('grootste bestand voor/na',max(c[2] for c in chunks(orig))>>10,max(f+g for g,_,f in grow)>>10)
