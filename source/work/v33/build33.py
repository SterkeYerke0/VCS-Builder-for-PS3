"""EBOOT V33"""
import sys; sys.path.insert(0,'/home/claude/v33')
from post import *
def build(out,hd=True,data=True,ps2scm=True,meter=False,mip=False,rsx=3):
    ps2='psponly' not in sys.argv; ps2scm=ps2scm and ps2      # psponly: nothing that needs a file of the PS2 disc
    open('/home/claude/v33/flags.h','w').write(('#define V34 1\n' if 'world' in sys.argv else '')+('#define PS2DATA 1\n' if ps2 else '')+('#define HOG 53248\n' if 'hog' in sys.argv else ''))
    p=Post(); s=p.compile('/home/claude/v33/v33.c')
    if data:
        p.jal(0x24f7ac,s['dtz_load'],0x22d37c)
        for a in (0xda18c,0x2180e8): p.jal(a,s['tc_update'],0xda338)
    for n,(a,t) in dict(parse=(0x2c295c,0xadb74),get=(0x2c2284,0x689e80),set=(0x2c221c,0x689f28),save=(0x2b2874,0x689f8c),load=(0x2b2bf0,0x205b70)).items(): p.jal(a,s['m_'+n],t)
    p.jal(0x131e44,s['find_save'],0x2b1fcc)              # the newest save, also on the PS3
    p.jal(0x2b11b0,s['load_vars'],0x5f6c8)               # saves of the other script
    if meter: p.jal(0x2bbeac,s['mem_probe'],0x36f564)
    if ps2scm:                                            # opcode table with the ten PS2 instructions
        T=[]; 
        for i in range(1371): T+=[p.im.w(0x3806e0+8*i),p.im.w(0x3806e4+8*i)]
        T+=[x for f in ('op_rush',)+('op_skip1',)*7+('op_skip2','op_skip1') for x in (0,s[f])]
        t=p.data(struct.pack('<%dI'%len(T),*T))
        for i in range(1381):
            k=p.im.relat.get(0x3806e4+8*i,()) if i<1371 else ()
            if i<1371: assert all(p.im.rel[x][2:]==[2,0,0] for x in k),i
            if i>=1371 or k: p.newrel.append((t+8*i+4,2))
        p.set(0x12c870,(p.im.w(0x12c870)&0xffff0000)|((t+0x8000)>>16),rel=5); lo=p.im.w(0x12c874); p.set(0x12c874,(lo&0xffff0000)|(t&0xffff),rel=6)
    import importlib.util as iu; sp=iu.spec_from_file_location('gen33','/home/claude/v33/gen.py'); gen=iu.module_from_spec(sp); sp.loader.exec_module(gen); sp=iu.spec_from_file_location('pad33','/home/claude/v33/pad/pad.py'); pad=iu.module_from_spec(sp); sp.loader.exec_module(pad)
    # A04/A05: engine pitch of the PS2, per recording (queue entry a0, frequency a1)
    if data:
        g=[p.words[s['ch_addr']+4*i] for i in range(4)]; hh=[w for w in g if w>>26==15][0]&0xffff; ll=[w for w in g if w>>26==9][0]&0xffff
        q=p.data(struct.pack('<7I',0x3c020000|hh,0x00051880,0x00431021,0xac460000|ll,2<<26|0x621c>>2,0x310700ff,0)); p.newrel+=[(q,5),(q+12,6),(q+16,4)]
        p.set(0x6214,2<<26|q>>2,0x30e400ff,rel=4); p.set(0x6218,0x30e400ff,0x310700ff)
        p.set(0x65b4,2<<26|s['set_freq']>>2,0x3404abe0,rel=4); p.set(0x65b8,0)
    # B10: controller picture (own drawing)
        a=p.data(pad.data(),64); g=[p.words[s['pad_addr']+4*i] for i in range(4)]; hh=[w for w in g if w>>26==15][0]&0xffff; ll=[w for w in g if w>>26==9][0]&0xffff; at=(hh<<16)+ll-((ll&0x8000)<<1); assert p.words[at]==1; p.words[at]=a; p.newrel.append((at,2)); p.jal(0x29f94,s['pad_reloc'],0x2ab460)
    # ST07: records of the new missions on the statistics page
    if ps2scm:
        for k,(site,ret) in enumerate(((0x1918d0,0x1918d8),(0x191ca4,0x191cac),(0x191d6c,0x191d74),(0x191dd0,0x191dd8),(0x192458,0x192460))):
            assert not p.im.relat.get(site) and not p.im.relat.get(site+4),hex(site)
            w=[0x02002021,0x02202821,3<<26|s['stat_lines']>>2,0x34060000|k,0x04400005,0,0x00408821,p.im.w(site),2<<26|ret>>2,p.im.w(site+4),2<<26|0x192d58>>2,0x00001021]
            a=p.data(struct.pack('<12I',*w)); p.newrel+=[(a+8,4),(a+32,4),(a+40,4)]; p.set(site,2<<26|a>>2,rel=4); p.set(site+4,0)
    # forklift: fork on D-pad up/down
    for x in (0x44cf4,0x44d40,0x44d78,0x44db4): p.jal(x,s['fork_ud'],0x1882b4)
    # D-pad functions follow the PLAYER MOVEMENT option
    for a,n in ((0x188e74,'horn_held'),(0x188f00,'horn_hit'),(0x188e14,'look_foot'),(0x189050,'handbrake')): p.jal(a,s[n],j=True); p.set(a+4,0)
    for a,r in ((0x188810,0),(0x188a64,1)):
        assert p.im.w(a+0x1c)>>16==0x1000 and not p.im.w(a+0x20),hex(p.im.w(a+0x1c))
        p.set(a,0x02002021); p.jal(a+4,s['look_side']); p.set(a+8,0x34050000|r)
        for x in (12,16,20,24): p.set(a+x,0)
    p.set(0x688e10,2<<26|s['l1_upd']>>2,0x8608000a,rel=4); p.set(0x688e14,0x02002021); p.jal(0x189410,s['radio_tap'],j=True); p.set(0x189414,0)
    p.set(0x188c18,0x02002021,0x8605000e); p.jal(0x188c1c,s['look_back']); p.set(0x188c20,0); p.set(0x188c24,0)
    # reflection picture 128x128, 32 bit, at 0x1dc000; address bits, limits (128x136), region and viewport as in the trails
    p.jal(0x132150,s['env_pic'],0x277b14)
    p.jal(0x2c03f4,s['cs_update'],0x48998)
    for at,n,o in((0x2a7d0c,'vb_close',0x36f28c),(0x2a7e70,'vb_open',0x36f274),(0x2a7e8c,'vb_bitrate',0x36f2c4),(0x2a7ecc,'vb_length',0x36f2bc),(0x2a7ef0,'vb_seekinfo',0x36f27c),(0x2a7f84,'vb_added',0x36f2a4),(0x2a7fec,'vb_remain',0x36f2b4),(0x2a8050,'vb_room',0x36f284),(0x2a80e8,'vb_seek',0x36f294),(0x2a80f4,'vb_loop',0x36f2ac),(0x2a8118,'vb_remain',0x36f2b4),(0x2a81f4,'vb_decode',0x36f29c),(0x2a820c,'vb_err',0x36f2cc)): p.jal(at,s[n],o)
    for x,n,o in ((0x277c10,0x26240004,0x8e040000),(0x277c18,0x34e70003,0x24840004),(0x277c20,0x00803021,0x8f84baf0),(0x277c24,0x3c04041d,0x8e060000),(0x277c2c,0x3484c000,0x8e060000),(0x277c5c,0x00002021,0x00942024),
        (0x277c60,0x24a50080,0x24a50040),(0x277b4c,0x3c054300,0x3c054280),(0x277c74,0x3c054370,0x3c054200),(0x277c9c,0x3c05c308,0x3c05c200),(0x277d14,0x24a57100,0x24a57e00),(0x277d30,0x24a57780,0x24a57e00),
        (0x277d54,0x3c05d502,0x3c05d501),(0x277d64,0x24a51c7f,0x24a50040),(0x277d88,0x3c051604,0x3c051601),(0x277d98,0x24a53ddf,0x24a5fc3f),(0x277f9c,0x34090080,0x34090040),(0x278220,0x26d2ff80,0x26d2ffc0),
        (0x109200,0x24e70080,0x24e70040),(0x10921c,0x24c60707,0x24c60606),(0x109194,0x3c05c300,0x8e24d600),(0x1091a0,0x34a50003,0x3c05c300)): p.set(x,n,o)
    # reflection on cars: the picture as it is (as on PS2), not coloured by two lamps and doubled. Not with another texture function (V37-V44: the sky and the
    # HUD then sometimes went pale on the PS3) but with a material that gives half white, which the usual doubling makes white: no ambient, no diffuse, emissive 0x808080
    p.set(0x12516c,0x3c045500,0x3c045600); p.set(0x125170,0x24840000,0x2484ffff); p.set(0x1251a0,0x3c055600,0x3c055700); p.set(0x1251a4,0x24a50000,0x24a5ffff)
    p.set(0x10920c,0x3c055480,0x8e24d600); p.set(0x109224,0x34a58080,0x8e24d600); p.set(0x10a688,0x3c055400,0x3c05c100); p.set(0x10a68c,0x24a50000,0x24a50100)
    # a reflection of 0 or 1/255 cannot be seen: not drawn
    p.jal(0x113830,s['refl'],0x33a254); p.set(0x113880,0x0105200b,0x10a00002); p.set(0x113884,0x2c850002,0); p.set(0x113888,0x14a00000|(0x10a5f4-0x11388c>>2)&0xffff,0x01002025)
    # garages: no second set of the stored cars after loading (as on PS2)
    p.set(0x2d0ef4,0,0x0c05a8ce)
    # comparison build: smaller texture copies two steps later (made for 480x272, shown at 1920x1088)
    if mip: p.set(0x8d460,0x3c043e19,0x3c043f19); p.set(0x153328,0x3c053951,0x3c053a51); p.set(0x305dac,0x3c043951,0x3c043a51)
    p.jal(0x14f850,s['veh_name']); p.set(0x14f854,0x02002821,0xac852a50); assert p.im.w(0x14f850) in (0x02002821,0x02002025|0x800)
    # RSX: opaque world textures without blending/alpha test; put back at the end of each world model
    if rsx&1:
        for x in (0xfdb84,0x112e24,0x113744): p.jal(x,s['pass_on'],0x1517e8)
        p.jal(0xec2fc,s['tex_tail']); p.set(0xec300,0x01402821); p.set(0xec304,0x00402021); p.set(0xec308,0); p.set(0xec30c,0)
        assert p.im.w(0xee690)==0x00a41025 and p.im.w(0xee694)==0x0002102b
        def ad(f):
            g=[p.words[s[f]+4*i] for i in range(4)]; return [w for w in g if w>>26==15][0]&0xffff,[w for w in g if w>>26==9][0]&0xffff
        hh,ll=ad('mode_addr')
        w=[0x8e080000,0x3c090000|hh,0x8d290000|ll,0x31290003,0x15200005,0x25080008,0x3c0a0052,0x354a5358,0x10000004,0x254b0001,0x3c0a2100,0x354a0001,0x3c0b2200,0,0xad0afff8,0,0xae080000,2<<26|0xee694>>2,0x00a41025]
        #  0 lw t0,(s0); 1 lui t1; 2 lw t1; 3 andi t1,3; 4 bnez t1,->10; 5 (slot) t0+=8; 6 lui t2,0x52; 7 ori t2,0x5358; 8 b ->13; 9 (slot) t3=t2+1; 10 lui t2,0x2100; 11 ori 1; 12 lui t3,0x2200
        w[13]=0x00000000; w[12]=0x3c0b2200; w[13]=0xad0afff8; w[14]=0xad0bfffc; w[15]=0
        w[10:13]=[0x3c0a2100,0x3c0b2200,0x354a0001]; w.insert(13,0x356b0001); w[8]=0x10000005
        e=p.data(struct.pack('<%dI'%len(w),*w)); p.newrel+=[(e+4,5),(e+8,6),(e+4*(len(w)-2),4)]; p.set(0xee690,2<<26|e>>2,rel=4)
        hh,ll=ad('mip_addr')
        p.set(0x8d460,0x3c040000|hh,0x3c043f19,rel=5); p.set(0x8d464,0xc48e0000|ll,rel=6); p.set(0x8d468,0,0x44847000)
        ll2=ll+4; assert ll2<0x8000 or ll>=0x8000
        p.set(0x153328,0x3c050000|hh,0x3c053a51,rel=5); p.set(0x15332c,0xc4ac0000|ll2&0xffff,rel=6); p.set(0x153330,0,0x44856000)
        p.set(0x305dac,0x3c040000|hh,0x3c043a51,rel=5); p.set(0x305db0,0xc48c0000|ll2&0xffff,rel=6); p.set(0x305db4,0,0x44846000)
        # the branch at 0xee644 also ends here; 0xee694 runs after the stub
    # trails: 4 blur passes with 4 instead of 5 layers of pixels
    if rsx&2:
        for k,(lo,hi) in enumerate(((0x6872e4,0x6875a8),(0x687630,0x6878f4),(0x68797c,0x687c40),(0x687cc8,0x687f8c))):
            assert p.im.w(lo)==0x3c081e00 and p.im.w(hi)==0x3c08cc00,(hex(lo),hex(p.im.w(lo)),hex(p.im.w(hi)))
            p.set(lo,0x02002021); p.jal(lo+4,s['trail_pass']); p.set(lo+8,0x34050000|k); p.set(lo+12,0x10000000|(hi-lo-16)>>2); p.set(lo+16,0)
    # vehicles: the detailed model up to 110 m instead of 50 (+2 % points)
    p.set(0x1421d8,0x3c0442dc,0x3c044248)
    p.jal(0x14194c,s['wheel_lod'],0x2aa058)
    # rain: a third of the sheets, with three patterns in one texture
    p.jal(0x2f934c,s['rain_add'],0x2f8124); p.jal(0x2f968c,s['rain_tex'],0x5d668)
    # V34: larger buffer for the world files (texture upgrade); fits in the extra memory only
    if 'world' in sys.argv:
        for x in (0x14fe74,0x14fe88):
            k=[y for y in range(x+4,x+36,4) if p.im.w(y)>>26 in(9,13) and p.im.w(y)&0xffff==0x2f70][0]
            p.set(x,(p.im.w(x)&0xffff0000)|0x61); p.set(k,p.im.w(k)&0xffff0000)
        p.set(0x14fe9c,(p.im.w(0x14fe9c)&0xffff0000)|0x46); p.set(0x14fea0,p.im.w(0x14fea0)&0xffff0000)      # resident part 4.4 MB, then two slots of 0xd8000
        for hi,lo,v in((0x15375c,0x153760,3),(0x153788,0x15378c,1),(0x153798,0x15379c,2),(0x1537ec,0x1537f0,1),(0x153824,0x153828,1),(0x1538e8,0x1538ec,1),(0x153944,0x153948,1),(0x2b0e34,0x2b0e3c,1)):
            assert p.im.w(hi)>>26==15 and p.im.w(lo)>>26==9; p.set(hi,(p.im.w(hi)&0xffff0000)|v*0xd); p.set(lo,p.im.w(lo)&0xffff0000)     # sector slots 0xbcf70 -> 0xd0000, three in the volatile heap
        for at in(0x1537a8,0x1537ac,0x1537b0,0x1537b4): p.set(at,0)            # fourth slot: set in world_alloc
        p.jal(0x14fe90,s['world_alloc'],0x2ba57c)
    # A01: Air Ambulance (189) gets a radio
    p.set(0x85b44,0x1080000e,0x1080fff9)                  # beq a0,zero -> 0x85b80 (return 0)
    p.set(0x86dc4,0,0x1085ffcb)
    # AU01: stubby shotgun uses the SPAS-12 sound; AU02-04: normal explosion
    p.set(0xcf954,0x34040134,0x3404013d); p.set(0xcf980,0x34050134,0x3405013d); p.set(0xd46b8,0x340400af,0x340400b0)
    # G07: litter as visible as on PS2 (100/128 instead of 100/255)
    p.set(0x1549c4,0x340500c7,0x34050064); p.set(0x154a84,0x3c054347,0x3c0542c8)
    # its colour follows the ambient light: one grey level kept by tc_update
    f=[p.words[s['lit_addr']+4*i] for i in range(4)]; hi=[w for w in f if w>>26==15][0]&0xffff; lo=[w for w in f if w>>26==9][0]&0xffff
    for a,w in zip(range(0x153548,0x153560,4),(0x000420c0,0x00843021,0x00862021,0x00952021,0x3c060000|hi,0x90c60000|lo)): p.set(a,w)
    p.newrel+=[(0x153558,5),(0x15355c,6)]
    if hd:
        p.set(0x2be578,0x24040008,0x3084003f); p.set(0x2be5a4,0x24050008,0x30a5003f)
        p.jal(0x2be4d8,s['font_reloc'],0x2ab460); p.jal(0x2be48c,s['font_free'],0x2aae00)
        p.set(0x1c1268,0x02802025,0x8e850000); p.jal(0x1c126c,s['icon_set'],0x5d668); p.set(0x1c1270,0,0x34040001)
    X=p.write(out); d=open(out,'rb').read(); so,=struct.unpack_from('<I',d,0x20); n,=struct.unpack_from('<H',d,0x30)
    e=max([so+40*n]+[q[4]+q[5] for q in(struct.unpack_from('<10I',d,so+40*i) for i in range(n)) if q[1]!=8]); open(out,'wb').write(d[:(e+15)&~15].ljust((e+15)&~15,b'\0'))    # without what followed the last part
    print(out,'ext +',X,{k:hex(v) for k,v in s.items()}); return p,s
if __name__=='__main__': build(sys.argv[1],meter='meet' in sys.argv,mip=False,rsx=int(([x[3:] for x in sys.argv if x[:3]=='rsx'] or ['3'])[0]))
