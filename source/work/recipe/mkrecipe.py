"""mkrecipe.py : from the built files -> data/recipe.bin for the release tool"""
import sys,os,struct,pickle,glob,hashlib,zlib,lzma,subprocess,json
sys.path[:0]=['/home/claude/app','/home/claude/recipe']
import numpy as np
from vcsbuild import convert as C, delta as X
from vcsbuild.iso import Iso
G='/home/claude/game/USRDIR/RUNDATA/'; S='/home/claude/ps2w/'; N='/home/claude/out/'; T='/tmp/rc/'; os.makedirs(T,exist_ok=True)
rd=lambda p:open(p,'rb').read(); unz=lambda b:zlib.decompressobj(15 if b[0]==0x78 else 31).decompress(b)
sha=lambda b:hashlib.sha1(b).hexdigest()
def dump(n,b): open(T+n,'wb').write(b); return T+n
# ---- everything that may be read: name -> (disc, path, how)
SRC={'eboot':('psp','PSP_GAME/SYSDIR/EBOOT.BIN','prx'),'dtz1':('psp','PSP_GAME/USRDIR/RUNDATA/PSP/GAME.DTZ','z'),'gta1':('psp','PSP_GAME/USRDIR/RUNDATA/GTA3PSP.IMG',''),
 'dtz2':('ps2','GAME.DTZ','z'),'gta2':('ps2','GTA3PS2.IMG',''),'scm2':('ps2','MAIN.SCM','')}
FI={'eboot':'/home/claude/v33/orig.bin','dtz1':'/home/claude/dtz/psp.dat','gta1':G+'GTA3PSP.IMG','dtz2':'/home/claude/dtz/ps2.dat','gta2':S+'GTA3PS2.IMG','scm2':S+'scm_PS2.bin'}
FI['eboot']=dump('eboot',rd(FI['eboot'])[:4611996])
for n in('BEACH','MAINLA','MALL'):
    SRC['lvz1'+n]=('psp','PSP_GAME/USRDIR/RUNDATA/%s.LVZ'%n,'z'); SRC['img1'+n]=('psp','PSP_GAME/USRDIR/RUNDATA/%s.IMG'%n,''); SRC['lvz2'+n]=('ps2',n+'.LVZ','z'); SRC['img2'+n]=('ps2',n+'.IMG','')
    FI['lvz1'+n]=dump(n+'1.lvu',unz(rd(G+n+'.LVZ'))); FI['img1'+n]=G+n+'.IMG'; FI['lvz2'+n]=dump(n+'2.lvu',unz(rd(S+n+'.LVZ'))); FI['img2'+n]=S+n+'.IMG'
for l in('CONTROLSPAGE','DISPLAYPAGE'): SRC['fe'+l]=('psp','PSP_GAME/USRDIR/RUNDATA/FRONTEND/%s.PSP'%l,''); FI['fe'+l]=G+'FRONTEND/'+l+'.PSP'
if __name__=='__main__':
    # ---- 1. where are the recorded pieces
    TX={};W={};SC=[]
    for f in sorted(glob.glob('/tmp/rec[pwc]_*.pkl')):
        a,b=pickle.load(open(f,'rb')); TX.update(a)
        for k in b:
            if k[0]=='w': W[k[1:]]=1
            else: SC.append(k)
    assert not [k for k in TX if k[:1]==b'?' and len(k)<9]
    from vifall import walk
    order=['gta2','lvz2BEACH','lvz2MAINLA','lvz2MALL','img2BEACH','img2MAINLA','img2MALL','dtz2']
    want={}
    for raw,v in TX.items():
        r=raw[:-1] if v[-1] else raw; k=max(range(0,min(len(r)-8,4096),8),key=lambda i:len(set(r[i:i+8]))); want.setdefault(r[k:k+8],[]).append(('t',raw,r,k))
    for k in W: want.setdefault(k[0][:8] if len(set(k[0][:8]))>3 else k[0][6:14],[]).append(('w',k,k[0],0 if len(set(k[0][:8]))>3 else 6))
    keys=np.array([struct.unpack('<Q',k)[0] for k in want],'<u8'); found={}
    for s in order:
        d=rd(FI[s])
        for sh in range(0,8,2):                      # places at every even address
            a=np.frombuffer(d,'<u8',(len(d)-sh)//8,sh); hit=np.nonzero(np.isin(a,keys))[0]
            for h in hit.tolist():
                at=h*8+sh
                for kind,k,r,o in want[d[at:at+8]]:
                    if (kind,k) not in found and d[at-o:at-o+len(r)]==r:
                        if kind=='w':
                            try: ok=C.weave(d,at-o-4)
                            except Exception: continue
                            n=len(r)//6; v=np.zeros((n,10),'u1'); v[:,:2]=np.frombuffer(k[1],'u1').reshape(n,2); v[:,2:4]=np.frombuffer(k[2],'u1').reshape(n,2); v[:,4:]=np.frombuffer(r,'u1').reshape(n,6)
                            if ok!=v.tobytes(): continue
                        found[kind,k]=(s,at-o)
        print(s,len(found),'van',len(TX)+len(W),flush=True)
    miss=[k for k in TX if ('t',k) not in found]+[k for k in W if ('w',k) not in found]; assert not miss,len(miss)
    gta2=rd(FI['gta2']); D=bytearray(); R=dict(tex=[],vif=[],scaled=[]); cache={}
    big=lambda s: cache.setdefault(s,rd(FI[s]))
    for raw,(w,h,dep,q,sw,mk) in TX.items():
        s,at=found['t',raw]; d=big(s); i,c=C.ps2_texture(d[at:at+w*h*dep//8],d[at+q:at+q+(4<<dep)],w,h,dep,sw,mk); x=C.psp_texture(i,c,4 if mk==2 else dep); D+=x+bytes(-len(x)%16); R['tex'].append([s,at,w,h,dep,q,int(sw),int(mk)])
    for k in W: s,at=found['w',k]; R['vif'].append([s,at-4]); D+=C.weave(big(s),at-4)
    B=list(walk(gta2,0,len(gta2))); o=bytearray(); I=[]
    for b in B: I.append((len(o),b['at'])); o+=C.weave(gta2,b['at'])
    base=len(D); n=0
    for kind,raw,pa in SC:                            # rescaled shapes
        kd=int(kind[1:]); use=[]; seen=set()
        for b in B:
            p=b['p']
            if ('c' in b)==(kd==10) and 'w' not in b and p not in seen and (p[12:36] in raw and p in raw if len(p)>=36 else len(p)>=18 and p in raw): seen.add(p); use.append(b['at'])
        R['scaled'].append([list(np.frombuffer(pa,'<f8')),use]); D+=b''.join(C.weave(gta2,a,pa) for a in use)
    dump('d0',bytes(D)); dump('vif',bytes(o))
    ops=lambda tgt,srcs:(subprocess.run(['/home/claude/recipe/mkdelta',tgt,T+'o']+srcs,check=True,capture_output=True),list(struct.iter_unpack('<BII',rd(T+'o'))),rd(T+'o.lit'))[1:]
    # which other shapes of the archive are used
    O,_=ops('/home/claude/v36/GTA3PSP.IMG',[FI['gta1'],T+'d0',FI['gta2'],T+'vif']); lo=sum(os.path.getsize(x) for x in(FI['gta1'],T+'d0',FI['gta2'])); st=[x[0] for x in I]; import bisect; used=set()
    for k,l,a in O:
        if k==0 and a+l>lo:
            i=bisect.bisect_right(st,max(a-lo,0))-1
            while i<len(st) and st[i]<a-lo+l: used.add(i); i+=1
    R['vif2']=[I[i][1] for i in sorted(used)]; D+=b''.join(C.weave(gta2,a) for a in R['vif2']); d=dump('derived',bytes(D)); print('afgeleid',len(D),'stuks',len(R['tex']),len(R['vif']),len(R['scaled']),len(R['vif2']))
    # ---- 2. the scripts
    R_='PSP_GAME/USRDIR/RUNDATA/'; EB='PSP_GAME/SYSDIR/EBOOT.BIN'; V6='/home/claude/v36/'           # last field: 'ps2' = only with the PS2 disc, 'psp' = only without it, '' = always
    TG=[(EB,N+'EBOOT_PS2.BIN','',['eboot','dtz2','dtz1','gta2'],'ps2'),(EB,N+'EBOOT_PSP.BIN','',['eboot'],'psp'),(R_+'MAIN.SCM',S+'scm_PS2.bin','',['scm2'],'ps2'),(R_+'GTA3PSP.IMG',V6+'GTA3PSP.IMG','',['gta1','*','gta2'],'ps2')]
    for l,f,w in(('CONTROLSPAGE','',''),('DISPLAYPAGE','','ps2'),('DISPLAYPAGE','_PSP','psp')): TG.append((R_+'FRONTEND/%s.PSP'%l,N+l+f+'.PSP','',['fe'+l],w))
    for n in('MALL','BEACH','MAINLA'):
        O_=[x for x in('BEACH','MAINLA','MALL') if x!=n]
        TG.append((R_+n+'.LVZ',dump(n+'.new',unz(rd(V6+n+'.LVZ'))),'z',['lvz1'+n,'img1'+n,'*','lvz2'+n],'ps2')); TG.append((R_+n+'.IMG',V6+n+'.IMG','',['img1'+n,'*','lvz2'+n,'img2'+n]+['img1'+x for x in O_]+['img2'+x for x in O_],'ps2'))
    files=[]; own=b''; scr=b''
    for path,f,how,srcs,when in TG:
        O,l=ops(f,[d if s=='*' else FI[s] for s in srcs]); p=X.pack_ops(O); files.append(dict(path=path,when=when,how=how,src=srcs,size=os.path.getsize(f),sha1=sha(rd(f)))); scr+=p; own+=l; print('%-45s %3s %6d stappen, eigen %7.1f KB'%(path,when,len(O),len(l)/1024))
    disc=Iso(os.environ['PSP_ISO']); crc=b''; at=0
    for k,v in SRC.items():                                   # name -> disc, path, how, size, sha1, block size, first block check
        d=rd(FI[k]); bs=4096 if len(d)<8<<20 else 65536; c=np.array([zlib.crc32(d[i:i+bs]) for i in range(0,len(d),bs)],'<u4').tobytes(); SRC[k]=list(v)+[len(d),sha(d),bs,at]; crc+=c; at+=len(c)//4
        if v[0]=='psp' and not v[2]: assert disc.file(v[1])==d,k
    # other releases: executable -> the American one. Without those discs the files that are in app/data already stay in use
    us=rd(FI['eboot']); rel=[]
    for n,ti,key,sz,h in(('European','ULES00502','efd68b8604a3fe17a73b48fa159efc2f',4613220,'38bb95bc2af9c3f54e162fb66a523a17f30f4d91'),('German','ULES00503','b70509c6b70610f6b7721bb038e67247',4612756,'819d4fc1672f5a545996ae899855ec1b2800796c')):
        f='/home/claude/app/data/%s.bsdiff'%ti; iso=os.environ.get(ti)
        if iso:
            import bsdiff4; raw=Iso(iso).file('PSP_GAME/SYSDIR/EBOOT.BIN')[0x150:]; x=C.aes_cbc_decrypt(bytes.fromhex(key),raw[:len(raw)//16*16])[:sz]; assert sha(x)==h,ti
            p=bsdiff4.diff(x,us); assert bsdiff4.patch(x,p)==us; open(f,'wb').write(p)
        assert os.path.exists(f),f; rel.append(dict(name=n,id=ti,key=key,size=sz,sha1=h))
    rel.insert(0,dict(name='American',id='ULUS10160',key='d34084fc6bada7437139aec0fc1ad52d',size=len(us),sha1=sha(us)))
    meta=json.dumps(dict(sources=SRC,files=files,derive=R,derived=[len(D),sha(bytes(D))],releases=rel),separators=(',',':')).encode()
    out=b'VCSR0002'+lzma.compress(struct.pack('<4I',len(meta),len(scr),len(own),len(crc))+meta+scr+own+crc,preset=9|lzma.PRESET_EXTREME); open('/home/claude/app/data/recipe.bin','wb').write(out); print('recept',len(out)/1024,'KB; eigen',len(own)/1024,'KB')
