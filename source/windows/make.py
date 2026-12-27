#!/usr/bin/env python3
"""Makes the Windows package: make.py WORKDIR  ->  WORKDIR/VCS_Builder_for_PS3_<version>.zip

Takes the program from ../../app and puts Python for Windows, NumPy, Pillow, certifi and Tcl/Tk next to it. Those are
downloaded from conda-forge and PyPI and checked. Needs: pip, zstandard, and the mingw-w64 compiler for "VCS Builder for PS3.exe"."""
import glob,hashlib,io,os,re,shutil,subprocess,sys,tarfile,urllib.request,zipfile
import zstandard
HERE=os.path.dirname(os.path.abspath(__file__)); TOP=os.path.abspath(HERE+'/../..'); W=os.path.abspath(sys.argv[1] if len(sys.argv)>1 else sys.exit(__doc__))
VERSION=re.search(r"VERSION = '([\w.]+)'",open(TOP+'/app/vcsbuild/__init__.py').read()).group(1)
CONDA='https://conda.anaconda.org/conda-forge/win-64/%s.conda'
PKG=dict([('python-3.12.16-hb12b558_0_cpython','c51326f96259254d1f977d131b3bd9a366021f4c96cd3724e9c74ec56fc4983e'),('openssl-3.6.5-hf411b9b_0','bc44625e0c6d83f3e02b5f6adc01e0e3ca7001d3d94e24959591a57f5a011b9a'),
 ('bzip2-1.0.8-h0ad9c76_10','04767466ee9227c9c57ab2c6503e0149177d34111c7418d2f420297acb1eb229'),('libexpat-2.11.0-h5461014_0','3821f2020adeeb3f9f43d25a160f97f062b75406cc66e651af62620eaeccd53b'),
 ('libffi-3.7.0-h3d046cb_1','613e8077c5cca5df7fe84ade7d5050301bee3c6c4c450ffe61d34a349ab4f11c'),('liblzma-5.8.5-h6590445_0','c8704a72b5f515d1d952fcc0b9ded8c1b525b67443dd3968c7b382aecede0345'),
 ('libzlib-1.3.2-h6590445_4','49fabae8c6e54e79121eebd0e627f564c6680ae7b7c8bf8c49a604f3002a8a42'),('tk-8.6.13-h967ab96_4','f19618a3a82cc483dacf1c70a30367ee7b0c7e71b90f1f80e14feff44fbd3688'),
 ('vc14_runtime-14.44.35211-hb23f87c_46','b30991eb5d5142bb97f062f9d56b737f4b0d024b0623c5ae117ca985943ba0ef')])
WHEEL={'numpy==2.5.5':'919eb420662b0b4ba34889df503f3d5329775b0c1d5f7e5f5af4fba8315b1e30','pillow==13.0.0':'ff3fe9eb621fbb9db4c4be33ab946f6bac5f98ab50ca8d3260503653656c961b','certifi==2026.11.20':'7422df25243767b9877031a2248cb14d09ddac9beee846f4cef3d5c9191d488f'}
NAME={'python':'Python','openssl':'OpenSSL','libexpat':'expat','libzlib':'zlib','tk':'tcl-tk','vc14_runtime':'Microsoft-Visual-C-runtime'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def fetch():
    py,lic,site,c=[W+'/'+x for x in('py','lic','site','download')]
    for d in(py,lic,site,c): os.makedirs(d,exist_ok=True)
    for n,h in PKG.items():
        f=c+'/'+n+'.conda'
        if not os.path.exists(f): open(f,'wb').write(urllib.request.urlopen(CONDA%n,timeout=300).read())
        b=open(f,'rb').read(); assert sha(b)==h,n; z=zipfile.ZipFile(io.BytesIO(b)); print(n)
        for m in z.namelist():
            if m.startswith(('pkg-','info-')):
                t=tarfile.open(fileobj=io.BytesIO(zstandard.ZstdDecompressor().stream_reader(z.open(m)).read()))
                if m[0]=='p': t.extractall(py,filter='data')
                else:
                    k=n.rsplit('-',2)[0]; l=b'\n\n'.join(t.extractfile(x).read() for x in t.getmembers() if x.isfile() and x.name.startswith('info/licenses/'))
                    if l: open(lic+'/%s.txt'%NAME.get(k,k),'wb').write(l)
    for n,h in WHEEL.items():
        subprocess.run([sys.executable,'-m','pip','download','-q','--no-deps','--only-binary=:all:','--platform','win_amd64','--python-version','3.12','-d',c,n],check=True)
        f=glob.glob(c+'/'+n.replace('==','-')+'-*.whl')[0]; assert sha(open(f,'rb').read())==h,n; z=zipfile.ZipFile(f); z.extractall(site); print(n)
        l=[x for x in z.namelist() if 'dist-info/' in x and 'LICEN' in os.path.basename(x).upper() and x.split('dist-info/')[1].count('/')<2]; open(lic+'/%s.txt'%n.split('==')[0],'wb').write(b'\n\n'.join(z.read(x) for x in l))
def starter():
    subprocess.run(['x86_64-w64-mingw32-windres','start.rc',W+'/start.o'],cwd=HERE,check=True)
    subprocess.run(['x86_64-w64-mingw32-gcc','-O2','-s','-municode','-mwindows','-o',W+'/start.exe','start.c',W+'/start.o'],cwd=HERE,check=True)
def cp(a,b): os.makedirs(os.path.dirname(b),exist_ok=True); shutil.copy2(a,b)
def assemble():
    D=W+'/dist/VCS Builder for PS3'; R=D+'/runtime'; P=W+'/py/'
    if os.path.isdir(W+'/dist'): shutil.rmtree(W+'/dist')
    for f in('python.exe','pythonw.exe','python3.dll','python312.dll','vcruntime140.dll','vcruntime140_1.dll','msvcp140.dll'): cp(P+f,R+'/'+f)
    for f in sorted(os.listdir(P+'Library/bin')):
        if f.endswith('.dll') and f.lower().startswith(('tcl86t','tk86t','libssl','libcrypto','ffi','libbz2','liblzma','libexpat','zlib')): cp(P+'Library/bin/'+f,R+'/'+f)
    for m in '_asyncio _bz2 _ctypes _decimal _elementtree _hashlib _lzma _multiprocessing _overlapped _queue _socket _ssl _tkinter _uuid _wmi _zoneinfo pyexpat select unicodedata'.split(): cp(P+'DLLs/%s.pyd'%m,R+'/DLLs/%s.pyd'%m)
    skip={'test','tests','idlelib','lib2to3','ensurepip','venv','turtledemo','turtle.py','site-packages','__pycache__','pydoc_data','sqlite3','curses','dbm','wsgiref','msilib'}
    shutil.copytree(P+'Lib',R+'/Lib',ignore=lambda d,n:[x for x in n if x in skip or x.endswith('.pyc')])
    for t in('tcl8.6','tk8.6','tcl8'):
        if os.path.isdir(P+'Library/lib/'+t): shutil.copytree(P+'Library/lib/'+t,R+'/tcl/'+t,ignore=shutil.ignore_patterns('demos'))
    for m in('numpy','numpy.libs','PIL','pillow.libs','certifi'):
        if os.path.isdir(W+'/site/'+m): shutil.copytree(W+'/site/'+m,R+'/site/'+m,ignore=lambda d,n:[x for x in n if x in('tests','f2py','__pycache__','_pyinstaller') or x.endswith(('.pyi','.lib','.h','.a'))])
    open(R+'/python312._pth','w').write('Lib\nDLLs\nsite\n..\\app\n')
    shutil.copytree(TOP+'/app',D+'/app',ignore=shutil.ignore_patterns('__pycache__')); shutil.copytree(TOP+'/source',D+'/source',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(W+'/lic',D+'/licenses'); cp(HERE+'/LiberationSans.txt',D+'/licenses/LiberationSans.txt'); cp(W+'/start.exe',D+'/VCS Builder for PS3.exe')
    for n in('README.txt','LICENSE.txt'): cp(TOP+'/'+n,D+'/'+n)
    out=W+'/VCS_Builder_for_PS3_%s.zip'%VERSION
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for p,ds,fs in os.walk(D):
            ds.sort(); [z.write(os.path.join(p,f),os.path.relpath(os.path.join(p,f),W+'/dist')) for f in sorted(fs)]
    print(out,os.path.getsize(out))
fetch(); starter(); assemble()
