"""krimp.py : makes GTA3PSP.IMG smaller. A changed chunk was put behind the original archive and the original stayed behind unused:
the changed chunks move into the places that became free. Content does not change, only the position (words for GAME.DTZ)."""
import re,struct,collections
z=open('/home/claude/dtz/psp.dat','rb').read()
def run(img,W,SEC=2048):
    O=len(open('/home/claude/game/USRDIR/RUNDATA/GTA3PSP.IMG','rb').read()); assert O%SEC==0; O//=SEC; img=bytearray(img); img+=bytes(-len(img)%SEC); N=len(img)//SEC
    y=[int(x,0) for x in re.search(r'y_words\[\][^=]*=\{([^}]*)\}',open('/home/claude/v33/gen.h').read()).group(1).split(',') if x.strip()]
    D={a:v for a,v in zip(y[::2],y[1::2]) if a}; D.update(W)
    at={a:(v,D[a+4]) for a,v in D.items() if a+4 in D and O<=v<N and 0<D[a+4] and v+D[a+4]<=N and struct.unpack_from('<I',z,a)[0]<O}      # directory entries that point behind the original
    was={a:struct.unpack_from('<2I',z,a) for a in at}
    cover=bytearray(N)
    for o,s in at.values(): assert not any(cover[o:o+s]); cover[o:o+s]=b'\1'*s
    # everything behind the original that has no entry must be an older version of a chunk that was changed twice
    print('  achteraan',(N-O)*2,'KB, in gebruik',sum(cover)*2,'KB')
    # the table in front of 0x4e29bc is of MOCAPPSP.IMG
    lo,hi=0x4e29bc,max(at)+20000; keep=[struct.unpack_from('<2I',z,a) for a in range(lo,hi,4) if a not in at]; used=bytearray(O); H=[]
    busy=lambda o,s:[k for k in keep if 0<k[1]<4000 and k[0]<o+s and o<k[0]+k[1] and k[0]>64]
    for o,s in sorted(set(was.values())):
        if o==0 or busy(o,s): print('  blijft staan',o,s,busy(o,s)[:3]); continue
        if H and H[-1][0]+H[-1][1]==o: H[-1][1]+=s
        else: H.append([o,s])
    move={}; tail=[]; new=bytearray(img[:O*SEC])
    for h in H: new[h[0]*SEC:(h[0]+h[1])*SEC]=bytes(h[1]*SEC)
    for a,(o,s) in sorted(at.items(),key=lambda t:(-t[1][1],t[0])):
        c=[h for h in H if h[1]>=s]
        if c: h=min(c,key=lambda h:(h[1],h[0])); move[a]=h[0]; h[0]+=s; h[1]-=s
        else: tail.append(a)
    end=O
    for a in tail: move[a]=end; end+=at[a][1]
    new+=bytes((end-O)*SEC)
    for a,n in move.items(): o,s=at[a]; new[n*SEC:(n+s)*SEC]=img[o*SEC:(o+s)*SEC]
    for a,n in move.items():
        k=[i for i,(x,v) in enumerate(W) if x==a]
        if k: W[k[-1]]=(a,n)
        else: W.append((a,n))
    for a,n in move.items(): o,s=at[a]; assert new[n*SEC:(n+s)*SEC]==img[o*SEC:(o+s)*SEC]
    print('  archief',len(img)>>10,'->',len(new)>>10,'KB,',len(tail),'blokken achteraan'); return new
