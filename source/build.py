#!/usr/bin/env python3
"""Builds the data of VCS Builder for PS3 from the discs: build.py PSP.iso PS2.iso WORKDIR [--eu=EU.iso] [--de=DE.iso] [--from=STEP] [--install]

PSP.iso is the American version (ULUS10160), PS2.iso the American version (SLUS-21590).
WORKDIR gets a copy of the scripts and everything they make, about 4 GB. Needs Linux (or WSL) with clang 18, g++ and the
Python packages of requirements.txt. Takes about 15 minutes. At the end recipe.bin is compared with the one of the release;
--install puts it into ../app/data."""
import glob,hashlib,json,os,shutil,struct,subprocess,sys,time,zlib
HERE=os.path.dirname(os.path.abspath(__file__)); APP=os.path.join(HERE,'..','app'); sys.path.insert(0,APP)
from vcsbuild import convert
from vcsbuild.iso import Iso
opt={x[2:].split('=')[0]:x.split('=',1)[-1] for x in sys.argv[1:] if x[:2]=='--'}; a=[x for x in sys.argv[1:] if x[:2]!='--']
if len(a)!=3: sys.exit(__doc__)
PSP,PS2,W=map(os.path.abspath,a); T=W+'/tmp'; t0=time.time(); LOG=W+'/log'
sha=lambda p:hashlib.sha1(open(p,'rb').read()).hexdigest()
def say(*x): print('%6.0f'%(time.time()-t0),*x,flush=True)
def copy():
    """the scripts use the fixed paths /home/claude and /tmp: here they become the work folder"""
    for base,dst in((HERE+'/work',W),(APP,W+'/app')):
        for p,ds,fs in os.walk(base):
            ds[:]=[d for d in ds if d!='__pycache__']
            for f in fs:
                q=os.path.join(dst,os.path.relpath(p,base),f); os.makedirs(os.path.dirname(q),exist_ok=True); d=open(os.path.join(p,f),'rb').read()
                if base!=APP and f.endswith(('.py','.c','.h','.cpp')): d=d.replace(b'/home/claude',W.encode()).replace(b'/tmp/',T.encode()+b'/')
                open(q,'wb').write(d)
def put(p,d): p=W+'/'+p; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(d)
def run(cwd,*cmd,**env):
    n='%02d_%s'%(len(glob.glob(LOG+'/*'))+1,os.path.basename(cmd[0] if cmd[0]!='python3' else cmd[1])); f=open(LOG+'/'+n+'.txt','wb')
    for x in glob.glob(env['REC']+'_*') if 'REC' in env else (): os.remove(x)          # of an earlier run
    e=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=T,PYTHONHASHSEED='0',**env); say(' ',' '.join(cmd).replace(W+'/',''))
    if subprocess.run([sys.executable if x=='python3' else x for x in cmd],cwd=W+'/'+cwd,env=e,stdout=f,stderr=subprocess.STDOUT).returncode: sys.exit('failed, see '+f.name)
def unz(b): return zlib.decompressobj(15 if b[0]==0x78 else 31).decompress(b)
# ---- steps
def discs():
    """what the scripts read from the discs"""
    p,q=Iso(PSP),Iso(PS2); R='PSP_GAME/USRDIR/RUNDATA/'
    e=p.file('PSP_GAME/SYSDIR/EBOOT.BIN')[0x150:]; e=convert.aes_cbc_decrypt(bytes.fromhex('d34084fc6bada7437139aec0fc1ad52d'),e[:len(e)//16*16])[:4611996]
    if hashlib.sha1(e).hexdigest()!=json.load(open(HERE+'/expected.json'))['original']: sys.exit('the PSP image is not the original American version')
    put('v33/orig.bin',e); put('dtz/psp.dat',unz(p.file(R+'PSP/GAME.DTZ'))); d=unz(q.file('GAME.DTZ')); put('dtz/ps2.dat',d)
    d=d[0x593460:0x595020]+d[0x5951a0:0x595e60]; put('v33/timecyc.txt',' '.join('%08x'%x for x in struct.unpack('<%dI'%(len(d)//4),d)).encode())        # PS2 lighting table, without the colours of the trails in between
    put('game/USRDIR/RUNDATA/GTA3PSP.IMG',p.file(R+'GTA3PSP.IMG')); put('ps2w/GTA3PS2.IMG',q.file('GTA3PS2.IMG')); put('ps2w/scm_PS2.bin',q.file('MAIN.SCM'))
    for n in('BEACH','MAINLA','MALL'):
        for x in('.IMG','.LVZ'): a,b=p.file(R+n+x),q.file(n+x); put('game/USRDIR/RUNDATA/'+n+x,a); put('ps2w/'+n+x,b)
        put('ps2w/%s_psp.lvu'%n,unz(a)); put('ps2w/%s_ps2.lvu'%n,unz(b))
    for n in('CONTROLSPAGE','DISPLAYPAGE'):
        d=p.file(R+'FRONTEND/%s.PSP'%n); put('game/USRDIR/RUNDATA/FRONTEND/%s.PSP'%n,d); l=d.decode('latin-1').split('\n'); o=[]
        for x in json.load(open(HERE+'/work/menu/%s.json'%n)): o+=l[x[1]:x[2]] if x[0]=='keep' else x[1:]
        put('out/%s.PSP'%n,'\n'.join(o).encode('latin-1'))
        if n=='DISPLAYPAGE':                           # without the PS2 disc: no lighting option
            k=next(i for i,x in enumerate(o) if '>Lighting_MI<' in x)-2; e=next(i for i in range(k,len(o)) if o[i][:2]=='</' and o[i][2:-1]==o[k][1:-1]+o[k][-1:] or o[i]==o[k].replace('<','</',1))
            q_=o[:k]+o[e+1:]; f=[i for i,x in enumerate(q_) if 'P1="Lighting_MI"' in x]; assert len(f)==2
            q_[f[0]]=q_[f[0]].replace('Lighting_MI','Trails_MI'); q_[f[1]]=q_[f[1]].replace('Lighting_MI','Brightness_MI'); put('out/%s_PSP.PSP'%n,'\n'.join(q_).encode('latin-1'))
def base():
    """V24-V29 on the original executable"""
    os.makedirs(W+'/v29/PSP_GAME/SYSDIR',exist_ok=True); run('base','python3','apply.py',W+'/v33/orig.bin','base.lst',W+'/v29/PSP_GAME/SYSDIR/EBOOT.BIN')
def vector(): 
    """vector code -> FPU, own clipping and list code"""
    run('v32','python3','final.py',W+'/v32/EBOOT_f5.BIN')
def textures():
    """PS2 textures for vehicles, people and objects; tables for GAME.DTZ"""
    run('v33','python3','port_tex.py',REC=T+'/recp'); run('v33','python3','gen.py')
def world():
    """PS2 world: which objects belong together, then the three areas"""
    for n in('BEACH','MAINLA','MALL'): run('v33','python3','wdiff.py',n)
    run('v36/tools','python3','l9.py'); shutil.copy(T+'/match.pkl',W+'/v36/tools/match.pkl'); run('v36','python3','wpack.py',REC=T+'/recw')
def models():
    """collisions, vehicles, objects"""
    run('v36','python3','colpack.py',REC=T+'/recc')
def exe():
    run('v33','python3','build33.py',W+'/out/EBOOT_PS2.BIN','world'); run('v33','python3','build33.py',W+'/out/EBOOT_PSP.BIN','world','psponly')
def recipe():
    run('recipe','g++','-O2','-march=native','-o','mkdelta','mkdelta.cpp')
    run('recipe','python3','mkrecipe.py',PSP_ISO=PSP,**({'ULES00502':os.path.abspath(opt['eu'])} if 'eu' in opt else {}),**({'ULES00503':os.path.abspath(opt['de'])} if 'de' in opt else {}))
STEPS=[discs,base,vector,textures,world,models,exe,recipe]
CHECK=dict(base=['v29/PSP_GAME/SYSDIR/EBOOT.BIN'],vector=['v32/EBOOT_f5.BIN'],textures=['v33/GTA3PSP.IMG'],world=['v36/BEACH.IMG','v36/BEACH.lvu','v36/MAINLA.IMG','v36/MAINLA.lvu','v36/MALL.IMG','v36/MALL.lvu'],
    models=['v36/GTA3PSP.IMG'],exe=['out/EBOOT_PS2.BIN','out/EBOOT_PSP.BIN'],recipe=['app/data/recipe.bin'])
names=[s.__name__ for s in STEPS]; start=names.index(opt['from']) if 'from' in opt else 0; want=json.load(open(HERE+'/expected.json')); got={}; bad=0
for d in(T,LOG,W+'/out'): os.makedirs(d,exist_ok=True)
copy()
for s in STEPS[start:]:
    say(s.__name__+(': '+s.__doc__.split('\n')[0] if s.__doc__ else '')); s()
    for f in CHECK.get(s.__name__,()):
        got[f]=sha(W+'/'+f); ok=want.get(f)==got[f]; bad+=not ok; say('    %-32s %s'%(f,'as in the release' if ok else 'DIFFERENT from the release'))
json.dump(got,open(W+'/built.json','w'),indent=1)
if 'install' in opt: [shutil.copy(f,APP+'/data/') for f in [W+'/app/data/recipe.bin']+glob.glob(W+'/app/data/*.bsdiff')]; say('installed into app/data')
say('everything is identical to the release' if not bad else '%d files differ: normal after a change, otherwise check the versions of clang and numpy'%bad)
