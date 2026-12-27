"""PS2 values for GAME.DTZ (as word patches) and the PS2 time cycle table -> gen.h"""
import sys,struct,json; sys.path.insert(0,'/home/claude/dtz')
from m import *
W=[]
for a,x,y in json.load(open('/home/claude/v33/lod.json')): W.append((a,struct.unpack('<I',struct.pack('<f',y))[0],'lod'))
veh={int(k):v for k,v in json.load(open('/home/claude/v33/veh.json')).items()}; inv={v:k for k,v in veh.items()} if isinstance(list(veh.values())[0],str) else veh
r=lambda D,p:struct.unpack_from('<I',D,p)[0]; f=lambda v:struct.unpack('<f',struct.pack('<I',v))[0]
def field(name,o,hand=False):
    i=inv[name]; p,q=wa[i],wb[i]
    if hand: p,q=r(A,p+0x38),r(B,q+0x38)
    print(name,i,hex(p+o),hex(r(A,p+o)),'->',hex(r(B,q+o)),f(r(A,p+o)),f(r(B,q+o))); W.append((p+o,r(B,q+o),name))
field('AUTOGYR',0x88,1); field('6WEELAT',0xcc,1); field('BULLDOZ',0x60); field('BOBO',0xa4); field('BOBO',0xa8)
# weather list (256 half words)
for k in range(0,512,4):
    x,y=r(A,ha[43]+k),r(B,hb[43]+k)
    if x!=y: W.append((ha[43]+k,y,'weather'))
for k,o,n in json.load(open('/home/claude/v33/texdir.json')): W+=[(k,o,'img'),(k+4,n,'img')]
R_=json.load(open('/home/claude/v33/engine_rates.json')); W+=[(a,b,'rate') for a,b in R_['rate']]; QS=R_['qs']      # recordings that the PS2 made at a lower rate: the game sees the PS2 rate, the queue corrects for ours
if __name__=='__main__':
    T=[int(x,16) for x in open('/home/claude/v33/timecyc.txt').read().split()]
    open('/home/claude/v33/gen.h','w').write('static const u32 y_words[]={%s,0,0};\nstatic const u32 y_tc[]={%s};\nstatic const u16 y_q[]={%s};\n'%(','.join('0x%x,0x%x'%w[:2] for w in W),','.join('0x%x'%x for x in T),','.join(map(str,QS))))
    open('/home/claude/v33/genp.h','w').write(open('/home/claude/v33/gen.h').read().replace(','.join('0x%x,0x%x'%w[:2] for w in W),','.join('0x%x,0x%x'%w[:2] for w in W if w[2]!='img')))
    g=open('/home/claude/v33/genp.h').read(); a=g.index('static const u32 y_tc'); g=g[:a]+g[g.index('static const u16 y_q'):]; open('/home/claude/v33/genp.h','w').write(g)     # nor the lighting table
    print(len(W),'words')
