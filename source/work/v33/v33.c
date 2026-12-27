#include "flags.h"
/* V33 additions: HD textures, PS2 lighting table, PS2 data values */
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef short s16; typedef unsigned int u32;
#define INL static inline __attribute__((always_inline))
#define NOI __attribute__((noinline))
INL u8*gp_(void){u8*g; __asm__("move %0,$28":"=r"(g)); return g;}
#define GP(o,t) (*(t*)(gp_()+(o)))
typedef struct {u32 node,data,dim,fmt;} Ras;
typedef struct {u32 at,off,dim;} Ent;            /* at: bit31 = inside the font chunk, else inside GAME.DTZ */
typedef struct {char name[12]; u32 off;} Wep;
typedef struct {u32 magic,size,ntex,nwep,texs,weps,save,slot;} Hd;
typedef struct {u32 v[4];} Q;
/* state (zero at start); lives in the image */
typedef struct {u32 lit,mem; u8*dtz; Hd*hd; u8*chunk; int cur; u32 opt; int nextslot; Ras ras[2];} St;
St y_st={255,0,0,0,0,-1,0,0,{{0,0,0,0},{0,0,0,0}}};
extern u8*x_22d37c(void*,void*); extern void*x_2ba57c(void*,u32); extern void x_2ba8f4(void*,void*);
extern int x_134f04(const char*); extern int x_134fd8(int); extern int x_135050(int,void*,int); extern void x_134f40(int);
extern int x_13281c(void*,const void*,u32,u32*); extern void*x_2ab460(void*,void*); extern void x_31d2b4(void*); extern int x_05d668(int,void*);
extern int x_2aae00(int,int,int); extern u32 x_36f564(void); extern u8 x_3da4b0[]; extern void x_0da338(void*);
extern u8 x_3c3230[];                            /* volatile heap object 0x8bc7230 */
extern u8 x_387fc0[];                            /* time cycle object */
u32 y_pad=1;
const char hdname[]="DISC0:/PSP_GAME/USRDIR/SMALLPAD.DAT";
#ifdef PS2DATA
#include "gen.h"
#else
#include "genp.h"                                /* the same without the places of the PS2 textures and the PS2 lighting table */
#endif
#define VH ((u8*)x_3c3230)
extern u8 x_3bc2f8[],x_3bb7c4[]; extern int x_2b1fcc(void),x_2b1f30(void),x_36f40c(int); extern void x_2b10bc(void);
extern u8 x_3c2500[];                            /* heap of the city and GAME.DTZ, object 0x8bc6500 */
#define GH ((u8*)x_3c2500)
/* GAME.DTZ has been unpacked and relocated: put the PS2 values in */
#ifdef PS2DATA
#include "gen34.h"
u32 y_rcol[24] __attribute__((aligned(16)))={1}; u32 y_rmi[24] __attribute__((aligned(16)))={1};             /* collision and model info of the rocks at the south point */
static NOI void dtz34(u8*r){
  const u32*p=y_w34; int i;
  while(p[0]){ *(u32*)(r+p[0])=p[1]; p+=2; }
  p=y_p34; while(p[0]){ *(u32**)(r+p[0])=(u32*)(r+p[1]); p+=2; }
  for(i=0;i<14;i++) y_rcol[i]=y_rh[i];
  y_rcol[14]=y_rcol[15]=y_rcol[16]=0; y_rcol[17]=(u32)y_rg; y_rcol[18]=(u32)y_rv; y_rcol[19]=(u32)y_rt;
  for(i=0;i<16;i++) y_rmi[i]=((u32*)(r+ROCK_SRC))[i];
  y_rmi[5]=(u32)y_rcol; y_rmi[11]=ROCK_DIST; *(u32**)(r+ROCK_TAB)=y_rmi;
}
#endif
void*dtz_load(void*desc,void*base){
  u8*r=x_22d37c(desc,base);
  if(r){ const u32*p=y_words; r-=0x20; y_st.dtz=r; while(p[0]){ *(u32*)(r+p[0])=p[1]; p+=2; }
#ifdef PS2DATA
    dtz34(r);
#endif
    r+=0x20; }
  return r;
}
/* largest free block of a heap */
static NOI u32 biggest(u8*h){
  u8*a=*(u8**)(h+0xc),*top=*(u8**)(h+0x10); u32 b=0; int n=0;
  while(a<top&&n++<100000){ u32 z=*(u32*)a; if(!z||(z&3)) break; if((*(u32*)(a+4)>>30)&&z>b) b=z; a+=z; }
  return b;
}
/* does a block of the heap start at q? (not after the heap has been set up anew) */
static NOI int is_block(u8*h,u8*q){
  u8*a=*(u8**)(h+0xc),*top=*(u8**)(h+0x10); int n=0;
  while(a<top&&a<q&&n++<200000){ u32 z=*(u32*)a; if(!z||(z&3)) return 0; a+=z; }
  return a==q&&a<top;
}
INL void drop(Ras*r){ if(r->node) x_31d2b4((void*)r->node); }
static NOI void swap(Hd*h,int on){
  Ent*e=(Ent*)((u8*)h+h->texs); Ras*s=(Ras*)((u8*)h+h->save); int i;
  for(i=0;i<(int)h->ntex;i++,e++,s++){
    Ras*r=(Ras*)((e->at>>31?y_st.chunk:y_st.dtz)+(e->at&0x7fffffff));
    drop(r); r->node=0;
    if(on){ s->data=r->data; s->dim=r->dim; s->fmt=r->fmt; r->data=(u32)h+e->off; r->dim=e->dim; r->fmt=0x4500c104; }
    else { r->data=s->data; r->dim=s->dim; r->fmt=s->fmt; }
  }
  GP(0xe70,u32)=0;
}
u8*y_hh=(u8*)1; void*y_hb=(void*)1;              /* heap and block of the HD font/HUD */
u32 y_hz=1;                                      /* size asked for */
static NOI void hd_on(Hd*h){
  int i; y_st.hd=h; y_st.cur=-1;
  for(i=0;i<2;i++){ Ras*r=&y_st.ras[i]; r->node=0; r->data=(u32)h+h->slot+i*(8192+64); r->dim=0x07070040; r->fmt=0x4500c104; }
  swap(h,1);
}
static NOI void hd_load(void){
  int f,z; Hd*h;
  if(!y_st.dtz) return;
  if(y_hh==GH&&y_hb){                            /* still there from before a save dialog: no need to read it again */
    const u32*q=(const u32*)y_hb-2; h=(Hd*)(((u32)y_hb+63)&~63);
    if(is_block(GH,(u8*)q)&&q[0]>=y_hz&&q[0]<=y_hz+0x100&&!(q[1]>>30)&&h->magic==0x33444856&&h->size+0x40==y_hz){ hd_on(h); return; }
    y_hb=0;
  }
  f=x_134f04(hdname); if(!f) return;
  z=x_134fd8(f);
  if(z>0x10000&&(y_hh=biggest(GH)>=(u32)z+0x1000?GH:biggest(VH)>=(u32)z+0xc0000?VH:0)!=0){     /* the room that the smaller city buffer leaves; the 4 MB block also holds the display lists */
    h=y_hb=x_2ba57c(y_hh,z+0x40);
    if(h){
      x_135050(f,(void*)(((u32)h+63)&~63),z); h=(Hd*)(((u32)h+63)&~63);
      if(h->magic==0x33444856&&h->size==(u32)z){
        y_hz=(u32)z+0x40; hd_on(h);
      }
    }
  }
  x_134f40(f);
#ifdef HOG
  x_2ba57c(VH,HOG);
#endif
}
/* called where the font chunk is relocated after unpacking */
void*font_reloc(void*chunk,void*slot){ void*r=x_2ab460(chunk,slot); y_st.chunk=chunk; y_st.hd=0; hd_load(); return r; }
/* the pictures of the pause menu have been unpacked: use the 512x512 controller */
void*pad_reloc(u8*chunk,void*slot){
  void*r=x_2ab460(chunk,slot); Ras*q=(Ras*)(chunk+0x23af0);
  if(*(u32*)chunk==0x746578&&q->dim==0x07080080){ q->data=y_pad; q->dim=0x09090100; q->fmt=0x4500c104; }
  return r;
}
/* the block is about to be given back to the system (save dialogs and so on) */
int font_free(int a,int b,int c){
  Hd*h=y_st.hd; int i;
  if(h){ swap(h,0); for(i=0;i<2;i++){ drop(&y_st.ras[i]); y_st.ras[i].node=0; } y_st.hd=0; }           /* outside the 4 MB block it stays */
  return x_2aae00(a,b,c);
}
/* weapon icon of the HUD: a sharp version by name, unpacked when the weapon changes */
void icon_set(void**tex){
  Hd*h=y_st.hd; void*r=tex[0];
  if(h&&r){
    const char*n=(const char*)tex+16; Wep*w=(Wep*)((u8*)h+h->weps); int i,k,m=h->nwep;
    for(i=0;i<m;i++,w++){ for(k=0;k<12&&w->name[k]==n[k]&&n[k];k++); if(k==12?!n[12]:w->name[k]==n[k]) break; }
    if(i<m){
      if(i!=y_st.cur){ int q=y_st.nextslot^=1; x_13281c((void*)y_st.ras[q].data,(u8*)h+w->off,8192+64,0); y_st.cur=i; GP(0xe70,u32)=0; }
      r=&y_st.ras[y_st.nextslot];
    }
  }
  x_05d668(1,r);
}
/* time cycle: PS2 table, or the one from GAME.DTZ */
void tc_update(void*t){
#ifdef PS2DATA
  const u32*s=y_st.opt?(const u32*)(y_st.dtz+0x390):y_tc;
#else
  const u32*s=(const u32*)(y_st.dtz+0x390);
#endif
  u32*d=(u32*)((u8*)t+0x280);
  if(y_st.dtz&&(d[0]!=s[0]||d[0x6b0/4]!=s[0x6b0/4]||d[0x1c80/4]!=s[0x1c80/4])){ int i; for(i=0;i<0x2880/4;i++) d[i]=s[i]; }
  x_0da338(t);
  { const float*a=(const float*)((u8*)t+0x2b00); int g=(int)((a[0]+a[1]+a[2])*(255.f/3*255/128)); y_st.lit=!y_st.dtz?255:g>255?255:g<0?0:g; }   /* litter follows the ambient light, as on PS2 */
}
u32*lit_addr(void){ return &y_st.lit; }
u32*pad_addr(void){ return &y_pad; }
/* menu: LIGHTING PS2/PSP in the DISPLAY page (hook id 18), kept in the save next to the V28 options */
extern int x_0adb74(const char**), x_1c28c0(u8*,int,void*), x_689e80(u8*,int,void*), x_689f28(u8*,int,int), x_689f8c(int,int,int,int), x_205b70(int,int,int,int);
const char hookname[]="HOOK_PS2_LIGHT";
int m_parse(const char**t){
  const char*a=t[0]; int i;
  for(i=0;i<14&&a+i<t[1]&&a[i]==hookname[i];i++) ;
  if(i==14) return 18;
  return x_0adb74(t);
}
int m_get(u8*o,int id,void*str){
  if(id==18){ u8 k=o[8]; int r; o[8]=(u8)y_st.opt; r=x_1c28c0(o,3,str); o[8]=k; return r; }   /* the subtitles byte is borrowed for the formatting */
  return x_689e80(o,id,str);
}
int m_set(u8*o,int id,int v){ if(id==18){ y_st.opt=v!=0; return 0; } return x_689f28(o,id,v); }
/* ---- the newest save. At the start the game looks through the folder of the saves for the newest one and loads it. The PS3 keeps them elsewhere, so nothing
   is found there and a new game starts. Then the eight places are tried one by one, by name. Every save gets a number, one higher than the highest seen;
   without numbers the longest playing time counts. The number is in bytes of the first block that the game does not use */
static u32 y_seq=1;
#define SEQ 0x3151534eu
int m_save(int a,int b,int c,int d){ u8*s; int r; __asm__("move %0,$16":"=r"(s)); r=x_689f8c(a,b,c,d); s[0x83]|=(u8)(y_st.opt<<3); *(u32*)(s+0x88)=SEQ; *(u32*)(s+0x8c)=++y_seq; return r; }
int find_save(void){
  int i,j,k,best=-1; u32 bs=0,bt=0; u8*nm=(u8*)x_3bc2f8;
  if(x_2b1fcc()) return 1;
  for(i=0;i<8;i++){
    for(j=0;j<20;j++) nm[j]=0;
    nm[0]='S'; nm[1]='9'; nm[2]='2'; nm[3]='F'; nm[4]=(u8)('0'+i);
    GP(-0x4cd8,u8)=0; x_2b1f30();
    for(k=0;k<200&&GP(-0x8bc,int)!=-1;k++) x_36f40c(10000);
    if(GP(-0x4cd8,u8)){
      const u8*p=*(const u8**)((u8*)x_3bb7c4+0x74);
      if(p&&*(const u32*)p==0x504d4953){ const u8*s=p+8; u32 q=*(const u32*)(s+0x88)==SEQ?*(const u32*)(s+0x8c):0,t=*(const u32*)(s+0x20);
        if(q>y_seq) y_seq=q;
        if(best<0||q>bs||(q==bs&&t>bt)){ best=i; bs=q; bt=t; } }
      x_2b10bc();                                      /* gives the working memory back, or it runs out after eight */
    }
  }
  GP(-0x4cd8,u8)=0;
  if(best<0){ nm[0]=0; return 0; }
  nm[4]=(u8)('0'+best); return 1;
}
int m_load(int a,int b,int c,int d){ u8*s; int r; __asm__("move %0,$16":"=r"(s)); r=x_205b70(a,b,c,d); if(s[0x84]=='T'&&s[0x85]=='R') y_st.opt=(s[0x83]>>3)&1; if(*(u32*)(s+0x88)==SEQ&&*(u32*)(s+0x8c)>y_seq) y_seq=*(u32*)(s+0x8c); return r; }
/* ---- PS2 script ---- */
#include "gensave.h"
extern void x_06189c(void*,u32*,int,void*); extern int x_05f6c8(u8*); extern u8 x_3c3408[];
#define SS GP(-0x71dc,u8*)
#define PAR ((int*)x_3c3408)
#define GV(i) (((int*)SS)[i])
int op_skip1(u8*s){ x_06189c(s,(u32*)(s+0x10),1,PAR); return 0; }      /* records: the script keeps these times itself */
int op_skip2(u8*s){ x_06189c(s,(u32*)(s+0x10),2,PAR); return 0; }
int op_rush(u8*s){ x_06189c(s,(u32*)(s+0x10),1,PAR); if(PAR[0]>GV(1446)) GV(1446)=PAR[0]; return 0; }
/* a save made with the PSP script has 0x63b4 bytes of variables: rewrite it to the PS2 layout.
   Work area: the space for a mission script, which is not in use while loading */
#ifdef PS2DATA
int load_vars(u8*a){
  u32 n=*(u32*)(a+8);
  if(n==0x63b4&&SS[3]==0xf4&&SS[4]==0x63){
    u8*b=(u8*)(((u32)SS+GP(0x1f44,u32)+15)&~15); const u32*o=(const u32*)(a+12); u32*d=(u32*)(b+12); const u16*r; const u32*q; u32 i;
    for(i=0;i<0x63f4/4;i++) d[i]=0;
    d[0]=((u32*)SS)[0]; d[1]=((u32*)SS)[1];
    for(r=y_runs;r[2];r+=3) for(i=0;i<r[2];i++) d[r[1]+i]=o[r[0]+i];
    for(q=y_defs;q[0];q+=2) d[q[0]]=q[1];
    for(i=0;i<8;i++) b[i]=a[i];
    *(u32*)(b+8)=0x63f4; a=b;
  }
  return x_05f6c8(a);
}
#else
/* the other way round: a save made with the PS2 script, in the version without it */
int load_vars(u8*a){
  u32 n=*(u32*)(a+8);
  if(n==0x63f4&&SS[3]==0xb4&&SS[4]==0x63){
    u8*b=(u8*)(((u32)SS+GP(0x1f44,u32)+15)&~15); const u32*o=(const u32*)(a+12); u32*d=(u32*)(b+12); const u16*r; u32 i;
    for(i=0;i<0x63b4/4;i++) d[i]=((u32*)SS)[i];
    for(r=y_runs;r[2];r+=3) for(i=0;i<r[2];i++) d[r[0]+i]=o[r[1]+i];
    for(i=0;i<8;i++) b[i]=a[i];
    *(u32*)(b+8)=0x63b4; a=b;
  }
  return x_05f6c8(a);
}
#endif
u32 mem_probe(void){ u32 r=x_36f564(); y_st.mem=r; return r; }

/* ---- statistics page: the records of the new PS2 missions ---- */
extern void x_192d78(void);
static NOI void ln(const char*k,void*a,int f,void*b,int c,int d){
  register const char*r4 __asm__("$4")=k; register void*r5 __asm__("$5")=a; register int r6 __asm__("$6")=f; register void*r7 __asm__("$7")=b; register int r8 __asm__("$8")=c; register int r9 __asm__("$9")=d;
  __asm__ volatile("jal x_192d78":"+r"(r4),"+r"(r5),"+r"(r6),"+r"(r7),"+r"(r8),"+r"(r9)::"$1","$2","$3","$10","$11","$12","$13","$14","$15","$24","$25","$31","hi","lo","memory");
}
static NOI void tm(const char*k,int ms,int f){ int v[2]; ms/=1000; v[0]=ms/60; v[1]=ms%60; ln(k,&v[0],0,&v[1],1,f); }
const char k_cra2[]="ST_CRA2"; const char k_arf2[]="ST_ARF2"; const char k_pcj3[]="ST_PCJ3"; const char k_pcj4[]="ST_PCJ4"; const char k_mf2[]="ST_M_F2"; const char k_golf[]="TT_GOLF"; const char k_ftim[]="ST_FTIM"; const char k_flap[]="ST_FLAP"; const char k_mair[]="ST_MAIR";
#define LINE(cond,body) if(cond){ if(c==n){ body; return -1; } c++; }
/* n = wanted line, c = lines so far, k = place in the page; returns the new count, or -1 when the line was made */
int stat_lines(int n,int c,int k){
  int v; float f;
  if(GP(-0x1BA8,u8)||!SS) return c;
  if(k==0){ v=GV(1446); LINE(v>0,{ f=(float)v; ln(k_cra2,&f,3,0,0,0); }) }
  else if(k==1){ v=GV(1443); LINE(v>0&&v<150000,tm(k_arf2,v,0)) }
  else if(k==2){ v=GV(1438); LINE(v>0&&v<75000,tm(k_pcj3,v,0)) v=GV(1439); LINE(v>0&&v<70000,tm(k_pcj4,v,0)) }
  else if(k==3){ v=GV(1441); LINE(v>0&&v<290000,tm(k_mf2,v,0)) }
  else {
    int t=GV(1444),l=GV(1445); f=*(float*)&GV(1447);
    if(t>0||l>0){ LINE(1,ln(k_golf,0,0,0,0,0)) LINE(t>0,tm(k_ftim,t,4)) LINE(l>0,tm(k_flap,l,4)) LINE(f>0.f,{ f=(float)(int)(f*10.f)*0.1f; ln(k_mair,&f,1,0,0,2); }) }
  }
  return c;
}

/* ---- engine pitch of the PS2: its recordings of some engines have a lower rate, played at the same speed ---- */
extern u8 x_3b0780[];                            /* sound channels: +0x10 recording, +0x1d0 speed (x4 per channel) */
u32 y_ch[32]={1};                               /* recording per channel, noted when a sound starts */
u32*ch_addr(void){ return y_ch; }
void set_freq(void*o,int ch,u32 f){ u32*c=(u32*)(x_3b0780+ch*4); u32 i=(u32)ch<32?y_ch[ch]-5911:99; if(i<57) f=f*y_q[i]>>12; if(f>44000) f=44000; c[0x1d0/4]=f; }

/* ---- D-pad functions of our layout. With PLAYER MOVEMENT on the D-pad they sit on the left stick, as in the original ---- */
extern u8*x_0acfac(void);                        /* the player's vehicle */
#define PD(p,o) (*(s16*)((u8*)(p)+(o)))
#define SWP (GP(-0x3f00,u8)?8:0)
#define UP_(p) PD(p,0x12+k)
#define DN_(p) PD(p,0x14+k)
#define OFF_(p) PD(p,0x9a)
#define R1_(p) PD(p,0xe)
int look_side(void*p,int right){ int k=SWP,o=right?2:0; return PD(p,0x16+k+o)&&!PD(p,0x18+k-o)&&!DN_(p); }
int look_foot(void*p){ int k=SWP; return !GP(-0x414,u32)&&!OFF_(p)&&!R1_(p)&&DN_(p); }     /* not indoors, as on both consoles */
/* L1 in a vehicle: a tap changes the radio station (when let go), holding it looks back */
int y_l1=-1; u32 y_tap=2;                        /* frames held (-1: was already held on foot); 1 = tapped in this frame */
#define L1HOLD 6
void mode_next(void*);
void l1_upd(void*p){
  int h=PD(p,0xa); PD(p,0xc)=0; y_tap=0; mode_next(p);
  if(!x_0acfac()){ y_l1=h?-1:0; return; }
  PD(p,0xa)=0;
  if(h){ if(y_l1>=0&&y_l1<1000) y_l1++; }
  else { if(y_l1>0&&y_l1<L1HOLD) y_tap=1; y_l1=0; }
}
int radio_tap(void*p){ return y_tap==1&&!OFF_(p); }
int look_back(void*p){ return y_l1>=L1HOLD&&x_0acfac()!=0; }
int handbrake(void*p){ return OFF_(p)?0:R1_(p); }
int horn_held(void*p){ int k=SWP; return !OFF_(p)&&!y_l1&&DN_(p); }                        /* never while L1 (look back) is held */
int horn_hit(void*p){ int k=SWP; return !OFF_(p)&&!y_l1&&DN_(p)&&!PD(p,0x46+k); }
/* forklift: fork on the up/down direction of the steering stick; below zero = up */
int fork_ud(void*p,int m){
  int k=8,x,y; if(OFF_(p)) return 0;
  if(SWP){ k=0; return (DN_(p)?127:0)-(UP_(p)?127:0); }
  x=PD(p,2); y=PD(p,4); if(x<0) x=-x; k=y<0?-y:y; return k>40&&k>x?y:0;
}

/* ---- less work for the RSX, same picture ---- */
/* parts that can be switched while playing (y_mode): 1 no blending, 2 no alpha test, 4 trails with 4 layers, 8 mipmaps two steps later */
u32 y_mode=0x8000000f;                           /* top bit only keeps it out of .bss */
float y_mipf[2]={0.15f,0.0002f};
u32*mode_addr(void){ return &y_mode; }
float*mip_addr(void){ return y_mipf; }
#define MODE (y_mode&63)                         /* 32: the sharper PS2 textures at PSP size (their first smaller copy) */
#define M_OP 0x52535831u                         /* mark after a texture list: opaque / not */
#define M_NO 0x52535832u
#define M_P2 0x52535833u                         /* opaque, and one of the sharper PS2 textures (first two palette colours have alpha 253 and 251) */
#define IS_M(x) ((x)>=M_OP&&(x)<=M_P2)
#define N1 0x00525358u                           /* no-operation words that hold the place of "blending on, alpha test on" */
#define N2 0x00525359u
#define N3 0x0052535au                           /* place of a left out TEXFLUSH */
extern void x_1517e8(void*,void*,int);
int y_pass=9;                                    /* render pass of the world; 6 = lights, added to the picture */
void pass_on(void*r,void*l,int n){ y_pass=n; x_1517e8(r,l,n); }
static NOI void tail_set(u32*a,int op){
  a[0]=MODE&16?N3:0xcb000000;          /* a[0] = TEXFLUSH; without the option the list ends right after it */
  if(MODE&3){ a[1]=op&&(MODE&1)?0x21000000:0x21000001; a[2]=op&&(MODE&2)?0x22000000:0x22000001; } else { a[1]=0x0b000000; a[2]=0; }
}
/* w = TEXFLUSH place of a texture list: use it from the second size on (half=1) or whole. The unused largest size waits in the last place */
static NOI void half_set(u32*w,int half){
  int i,n,j,k,now; u32*t,s[3];
  for(i=6;i<40&&w[-i]!=0x1e000001;i++); if(i==40||w[3-i]>>24!=0xc7||w[1-i]>>24!=0xc2) return;
  t=w-i+5; for(n=0;n<8&&t+3*n+2<w&&t[3*n]>>24==0xa0u+n&&t[3*n+1]>>24==0xa8u+n&&t[3*n+2]>>24==0xb8u+n;n++);
  if(n<2) return;
  now=(t[3*n-1]&15)>(t[2]&15); if(now==half) return;
#define PUT(a,b) (a)=((a)&0xff000000u)|((b)&0xffffffu)
  if(half){ for(k=0;k<3;k++) s[k]=t[k]; for(j=0;j<n-1;j++) for(k=0;k<3;k++) PUT(t[3*j+k],t[3*j+3+k]); for(k=0;k<3;k++) PUT(t[3*n-3+k],s[k]); }
  else { for(k=0;k<3;k++) s[k]=t[3*n-3+k]; for(j=n-1;j>0;j--) for(k=0;k<3;k++) PUT(t[3*j+k],t[3*j-3+k]); for(k=0;k<3;k++) PUT(t[k],s[k]); }
  w[1-i]=(w[1-i]&0xfff8ffffu)|(u32)(n-1-half)<<16;
}
/* texture setup list of the world: end of the list a (last word written: CLUTLOAD), palette p. alpha 250..255 everywhere = opaque */
u32*tex_tail(u32*a,const u32*p){
  int n=(a[2]&0xff)==2?16:256,op=y_pass!=6,hi=p[0]>>24==253&&p[1]>>24==251; if(op) while(n--) if(*p++<0xfa000000u){ op=0; break; }
  tail_set(a+3,op); a[6]=0x0b000000; a[7]=op?hi?M_P2:M_OP:M_NO; if(op&&hi&&(MODE&32)) half_set(a+3,1); return a+8;
}
/* one blur pass of the trails: clearing to black + 4 added layers = the first layer without blending (its uncovered edge black) + 3 added layers */
static NOI u32*vtx(u32*c,void**s,const short*v,int n){                     /* s: display list object, vertices grow down from s[3] */
  short*d=(short*)(((u32)s[3]-n*10)&~3u); int i; s[3]=d; for(i=0;i<n*5;i++) d[i]=v[i];
  *c++=0x12800102; *c++=0x10000000|((u32)d>>8&0xf0000); *c++=0x01000000|((u32)d&0xffffff); return c;
}
/* reflection on vehicles as on PS2: 128x128, in the block the trails only need at the end of the picture, and laid over the car along the camera's
   right and up (the PSP used fixed world axes, so it hardly moved). The PS3 remembers a picture by its address: this one must have the same height
   (136 lines), limits and address bits as the work picture of the trails, or the last lines of the trails disappear (V38-V44) */
#define NOREFL (y_mode&64)
extern float x_33a254(void*);
float refl(void*m){ return NOREFL?0.f:x_33a254(m); }
extern void x_277b14(void); extern u8 x_3c3370[];                /* display list: place to write */
void env_pic(void){
  const float*m=(const float*)(gp_()+0x160d0); float*r=(float*)(gp_()-0x4500),*u=(float*)(gp_()-0x44f0); int i;
  u32*c=*(u32**)x_3c3370; static const short y_all[12]={0,0,0,0,0,0,0,128,136,0,0,0};
  for(i=0;i<3;i++){ r[i]=-m[i]; u[i]=-m[8+i]; }
  /* always made: the game crashes when this is left out */
  *c++=0xcc000000; *c++=0x9c1dc000; *c++=0x9d000080; *c++=0xd2000003; *c++=0xd4000000; *c++=0xd5021c7f; *c++=0xd3000301;         /* clear all 136 lines */
  *c++=0x12800102; *c++=0x10000000|((u32)y_all>>8&0xf0000); *c++=0x01000000|((u32)y_all&0xffffff); *c++=0x04060002; *c++=0xd3000000; *(u32**)x_3c3370=c;
  x_277b14(); GP(-0x4510,u32)=0x041dc000;
}
/* The blur of the trails, k: 0..3. The PS3 seems to cut texture positions of flat pictures down to whole points: layers that are shifted by a part of a point
   all end up to the right and down there (V36-1.2). So nothing is shifted any more: the picture is made two times as small and again, and then larger again in
   the same steps, twice. Filtering does the blur and every corner is a whole point. The first step of each round also turns the picture upside down: whatever
   shift the PS3 adds to every step in round one is taken back in round two. Two steps for each k. One extra column and row repeat the edge, because the
   filter reads just past it at a higher resolution */
#define LV(W,H,w,h) {0,0,0,0,0, W,H,w,h,0, W-1,0,w,0,0, W,H,w+1,h,0, 0,H-1,0,h,0, W,H,w,h+1,0, W-1,H-1,w,h,0, W,H,w+1,h+1,0}
#define LT(W,H,w,h) {W,H,0,0,0, 0,0,w,h,0, 1,H,w,0,0, 0,0,w+1,h,0, W,1,0,h,0, 0,0,w,h+1,0, 1,1,w,h,0, 0,0,w+1,h+1,0}
static const short y_lv[4][40]={LT(120,136,60,68),LV(60,68,30,34),LV(30,34,60,68),LV(60,68,120,136)};
void trail_pass(void**s,int k){
  u32*c=(u32*)s[0]; int n=k&1,i;
  *c++=0x1e000001; *c++=0x21000000; *c++=0xc3000003; *c++=0xa8040080; *c++=0xb8000807; *c++=0x55fefefe; *c++=0x580000ff;
  for(i=0;i<2;i++){
    *c++=i?0x9c1dc000:0x9c1ee000; *c++=0x9d000080; *c++=0xcc000000; *c++=i?0xa01ee000:0xa01dc000; *c++=0xcb000000;
    c=vtx(c,s,y_lv[2*n+i],8); *c++=0x04060008;
  }
  *c++=0x21000001; *c++=0xdf0000aa; *c++=0xe0ffffff; *c++=0xe1ffffff; s[0]=c;
}
/* ---- rain: up to 35 large see-through sheets in front of the camera, together 16 times the whole screen. Now a third of them, with a texture that
   holds three patterns of streaks on top of each other: as many streaks, as bright */
Ras y_rras={0,0,1,0}; u32 y_rtex[528] __attribute__((aligned(16)))={1};
static NOI int rain_at(const u8*p,int x,int y){ int b; x&=63; y&=63; b=p[(y>>3)*256+(x>>5)*128+(y&7)*16+(x>>1&15)]; return p[2048+4*(x&1?b>>4:b&15)]; }
void rain_tex(int st,Ras*q){
  if((MODE&4)&&q&&q->dim==0x06060020){
    if(y_rras.data!=(u32)y_rtex){
      const u8*p=(const u8*)q->data; u8*o=(u8*)y_rtex; u8 lv[16]; int i,j,k,x,y,v[2],m;
      for(i=0;i<16;i++){ k=i*i*(30+i); lv[i]=(u8)(60+k*195/(225*45)); o[2048+4*i]=o[2049+4*i]=o[2050+4*i]=lv[i]; o[2051+4*i]=255; }
      for(y=0;y<64;y++) for(x=0;x<64;x+=2){
        for(j=0;j<2;j++){ k=rain_at(p,x+j,y)+rain_at(p,x+j+27,y+21)+rain_at(p,x+j+11,y+43); for(m=0;m<15&&2*k>lv[m]+lv[m+1];m++); v[j]=m; }
        o[(y>>3)*256+(x>>5)*128+(y&7)*16+(x>>1&15)]=(u8)(v[0]|v[1]<<4);
      }
      y_rras.data=(u32)y_rtex; y_rras.dim=q->dim; y_rras.fmt=q->fmt;
    }
    q=&y_rras;
  }
  x_05d668(st,(void*)q);
}
/* one sheet ($22 = its number): only every third, with the savings on */
__asm__(".text\n.set push\n.set noreorder\n.set noat\n.globl rain_add\n.type rain_add,@function\nrain_add: lui $24,%hi(y_mode)\nlw $24,%lo(y_mode)($24)\nandi $24,$24,4\nbeqz $24,1f\n"
"addiu $25,$0,171\nmult $22,$25\nmflo $25\nsrl $25,$25,9\nsll $24,$25,1\naddu $25,$25,$24\nbeq $25,$22,1f\nnop\njr $31\nnop\n1: j x_2f8124\nnop\n.size rain_add,.-rain_add\n.set pop\n");
/* ---- wheels: separate models, each with its own largest distance. Past that distance there was no wheel, also when the detailed body is shown (now up to
   110 m): then the simplest wheel is taken. $4 = wheel model, $f12 = distance; 0x46..3c = c.lt.s $f0,$f1 */
__asm__(".text\n.set push\n.set noreorder\n.set noat\n.globl wheel_lod\n.type wheel_lod,@function\nwheel_lod: addiu $29,$29,-16\nsw $31,12($29)\nsw $4,8($29)\njal x_2aa058\nnop\nbnez $2,1f\nlw $4,8($29)\n"
"lwc1 $f0,0x19ac($28)\nlwc1 $f1,0x22d4($28)\n.word 0x4601003c\nnop\nbc1f 1f\nlw $6,0x28($4)\nbeqz $6,1f\nlbu $5,0x38($4)\nblez $5,1f\nsll $5,$5,2\naddu $6,$6,$5\nlw $2,-4($6)\n"
"1: lw $31,12($29)\njr $31\naddiu $29,$29,16\n.size wheel_lod,.-wheel_lod\n.set pop\n");
/* ---- switching: R1 + D-pad up in a vehicle ---- */
extern u8 x_3c3cf0[],x_3c2500[]; extern void x_1b7028(void*,const u16*,int,int,int);
#ifdef PS2DATA
#define NMODE 5
static const char y_txt[NMODE][32]={"1 normal","2 PSP-size textures","3 fewer refreshes","4 without RSX savings","5 no reflections"};
static const u8 y_modes[NMODE]={15,47,31,8,79};
#else
#define NMODE 4
static const char y_txt[NMODE][32]={"1 normal","2 fewer refreshes","3 without RSX savings","4 no reflections"};
static const u8 y_modes[NMODE]={15,31,8,79};
#endif
u16 y_msg[2][32]={{1}}; int y_on=0x100; int y_step=0x100,y_held=0x100;
static NOI void redo(u32*w,u32*e,int mip){       /* display lists that were made before: bring them up to date; mip = -1, 0, 1 */
  int on=MODE&3,i;
  for(;w+8<e;w++){
    u32 v=*w;
    if(v==0xcb000000||v==N3){
      /* a list of the world starts with 1e c2 c3 c7; the HUD reuses freed blocks, with an old mark behind its own shorter list */
      if(w[3]==0x0b000000&&IS_M(w[4])){ for(i=6;i<40&&w[-i]!=0x1e000001;i++); if(i==40||w[3-i]>>24!=0xc7) continue; tail_set(w,w[4]!=M_NO); if(w[4]==M_P2) half_set(w,MODE>>5&1); w+=4; } }
    else if(v==N1||v==0x21000001){ if(w[1]==N2||w[1]==0x22000001){ w[0]=on?0x21000001:N1; w[1]=on?0x22000001:N2; w++; } }
    else if(mip&&v>>24==0xd0){
      for(i=1;i<5&&(w[i]>>24==0x4a||w[i]>>24==0x4b||w[i]>>24==0x5c||w[i]>>24==0x10);i++);
      if(w[i]>>24==0x0a) i++;
      if(w[i]>>16==0x0404&&(v&0x7f8000)>0x100000) *w=mip>0?v-0x10000:v+0x10000;
    }
  }
}
void mode_next(void*p){
  int k=SWP,h=R1_(p)&&UP_(p)&&x_0acfac()!=0,i,o,m; const char*t; u8*b;
  if(!x_0acfac()) y_on=0x100;
  if(!h){ y_held=0x100; return; }
  if(y_held==1) return;
  y_held=1; y_step=((y_step&0xff)+1)%NMODE|0x100; o=MODE; y_mode=0x80000000|y_modes[y_step&0xff]; m=(int)(MODE>>3&1)-(o>>3&1);
  y_mipf[0]=MODE&8?0.15f:0.6f; y_mipf[1]=MODE&8?0.0002f:0.0008f;
  for(i=0;i<3;i++){ b=i==0?(u8*)x_3c3230:i==1?(u8*)x_3c3cf0:(u8*)x_3c2500; redo(*(u32**)(b+12),*(u32**)(b+16),m); }
  y_on=y_on==1?2:1; t=y_txt[y_step&0xff]; for(i=0;t[i];i++) y_msg[y_on-1][i]=t[i]; y_msg[y_on-1][i]=0;
}
/* the mode is shown where the name of the vehicle appears (bottom right), until you get out */
void veh_name(u8*hud,const u16*t){
  const u16**h=(const u16**)(hud+0x2a50);        /* +0 name, +1 last, +2 time shown, +3 fade 0..1000, +4 state (1 = shown), +5 text on screen */
  if(y_on<3){ t=y_msg[y_on-1]; if(h[1]!=t){ h[1]=h[5]=t; ((int*)h)[2]=0; ((int*)h)[3]=1000; ((int*)h)[4]=1; } }     /* at once, no fading */
  h[0]=t;
}
#ifdef V34
/* ---- V34: buffer of the world files: 4.4 MB resident + two sector slots of 0xd8000; the second one is set here */
extern void*x_2ba57c(void*,u32); extern u8 x_3af448[];
void*world_alloc(void*h,u32 n){ u8*p=x_2ba57c(h,n); *(u8**)(*(u8**)x_3af448+0x22c)=p+0x460000+0xd8000; return p; }
#endif
/* ---- V39: PS2 streams (ADPCM, 32 kHz) in place of an .AT3.
   The player of the game keeps working as it was: these functions answer in the place of sceAtrac3plus when the file starts with VB39.
   File: 2 KB header {VB39, bytes of data, length in samples of 44.1 kHz, channels, samples of 32 kHz to skip}, then blocks of 512 frames of 15 bytes
   per channel (the PS2 frame without its empty flag byte). */
#include "vbtab.h"
extern int x_36f274(void*,u32,u32),x_36f27c(int,u32,u32*),x_36f284(int,u32*,u32*,u32*),x_36f28c(int),x_36f294(int,u32,u32,u32),x_36f2a4(int,u32),x_36f2ac(int,int),x_36f2b4(int,int*),x_36f2bc(int,int*,int*,int*),x_36f2c4(int,u32*),x_36f2cc(int,int*);
extern u32 x_36f494(void);                       /* sceKernelGetSystemTimeLow */
extern void x_048998(u8*);
extern u8 x_3d1ad0[];                            /* state of the player: +0x14 number of the stream */
#define TRACK (*(int*)(x_3d1ad0+0x14))
#define VID 0x77
typedef struct {u8*buf; u32 end,rd,wr,total,out,bs,ring; int ch,skip,fr,n,ph,on; int h[2][2]; u32 pcm[2][8+58*28];} Vb;      /* pcm: sample + VB0 = the bits of the float 12582912 + sample */
#define VB0 0x4b400000u
Vb y_vb={0,0,0,0,0,0,1,0,2,0,0,0,0,1,{{0,0},{0,0}},{{1}}};
struct {u32 at; int us,run,fresh,wait,avg;} y_cs={1,0,0,0,0,0};
u32 y_dec[3]={1,0,0};                            /* remain pointer, write and read place in the ring of the game */
/* the clock of a cutscene: counted once per picture */
void cs_update(u8*m){
  float t;
  x_048998(m); t=*(float*)(m+0x20);
  if(*(int*)(m+0x1c)==2&&m[0x12]){ y_cs.us=(int)(t*1000000.0f); y_cs.at=x_36f494(); y_cs.run=1; } else y_cs.run=0;
}
/* sample (44.1 kHz) that belongs to the next output, or -0x7fffffff when there is no running clock. The picture of a frame is seen about 50 ms after
   its clock was set, a sound about 10 ms after it was handed over: 40 ms between them */
static int cs_want(void){
  int q=(int)y_dec[1]-(int)y_dec[2]; u32 d;
  if(!y_cs.run||TRACK<53||TRACK>108) return -0x7fffffff;
  d=x_36f494()-y_cs.at; if(d>66000) d=66000; if(q<0) q+=0x1800;
  return (int)((y_cs.us+(int)d-40000)/1000*441/10)+q;
}
static u8*vb_at(Vb*v,u32 off){ return v->buf+(off-2048)%v->ring; }
static void vb_pos(Vb*v,u32 smp){                /* smp at 44.1 kHz; start of the block that holds it */
  u32 s=smp/441*320+smp%441*320/441+v->skip,b=s/14336; int i,j;
  v->rd=2048+b*v->bs; v->fr=0; v->n=3; v->ph=0; s=b*14336; v->out=s>(u32)v->skip?(s-v->skip)/320*441+(s-v->skip)%320*441/320:0;
  for(i=0;i<2;i++){ v->h[i][0]=v->h[i][1]=0; for(j=0;j<8;j++) v->pcm[i][j]=VB0; }
}
int vb_open(u32*b,u32 n,u32 size){
  Vb*v=&y_vb;
  y_cs.fresh=1; y_cs.wait=0; y_cs.avg=0;
  if(b[0]!=0x39334256) return x_36f274(b,n,size);
  v->buf=(u8*)b; v->end=2048+b[1]; v->total=b[2]; v->ch=b[3]; v->skip=b[4]; v->bs=7680*v->ch; v->ring=size/v->bs*v->bs; vb_pos(v,0); v->wr=v->rd; return VID;
}
int vb_bitrate(int id,u32*r){ if(id!=VID) return x_36f2c4(id,r); *r=146*y_vb.ch; return 0; }
int vb_length(int id,int*e,int*a,int*b){ if(id!=VID) return x_36f2bc(id,e,a,b); *e=y_vb.total-1; *a=*b=-1; return 0; }
int vb_seekinfo(int id,u32 smp,u32*o){           /* where to put what to start at this sample */
  Vb*v=&y_vb; u32 l,p;
  if(id!=VID) return x_36f27c(id,smp,o);
  vb_pos(v,smp); p=(v->rd-2048)%v->ring; l=v->ring-p; if(l>6*v->bs) l=6*v->bs; if(l>v->end-v->rd) l=v->end-v->rd;
  o[0]=(u32)v->buf+p; o[1]=l; o[2]=v->bs; o[3]=v->rd; o[4]=o[5]=o[6]=o[7]=0; return 0;
}
int vb_seek(int id,u32 smp,u32 n,u32 m){ if(id!=VID) return x_36f294(id,smp,n,m); vb_pos(&y_vb,smp); y_vb.wr=y_vb.rd+n; return 0; }
int vb_loop(int id,int n){ return id==VID?0:x_36f2ac(id,n); }
int vb_added(int id,u32 n){ if(id!=VID) return x_36f2a4(id,n); y_vb.wr+=n; return 0; }
int vb_room(int id,u32*p,u32*n,u32*off){
  Vb*v=&y_vb; u32 f,l,q;
  if(id!=VID) return x_36f284(id,p,n,off);
  q=(v->wr-2048)%v->ring; f=v->ring-(v->wr-v->rd); l=v->ring-q; if(l<f) f=l; if(v->end-v->wr<f) f=v->end-v->wr;
  *p=(u32)v->buf+q; *n=f; *off=v->wr; return 0;
}
int vb_remain(int id,int*r){
  Vb*v=&y_vb;
  if(id!=VID) return x_36f2b4(id,r);
  if(v->wr>=v->end) *r=-2; else { *r=(int)((v->wr-v->rd)/v->bs*7)-(v->fr*7>>9); if(*r<0) *r=0; } return 0;
}
int vb_close(int id){ return id==VID?0:x_36f28c(id); }
int vb_err(int id,int*e){ if(id!=VID) return x_36f2cc(id,e); *e=0; return 0; }
/* 28 samples; the loops are in vbtab.h, one for each number of products in the filter of the PS2 */
void vb_ad0(const u8*p,u32*d,int s,int*h,int a,int b); void vb_ad1(const u8*p,u32*d,int s,int*h,int a,int b); void vb_ad2(const u8*p,u32*d,int s,int*h,int a,int b);
static const signed char y_k[5][2]={{0,0},{60,0},{115,-52},{98,-55},{122,-60}};
/* arguments five and six go in $8 and $9 */
#define vb_call(F,P,D,S,H,A,B) do{ register const u8*a0_ __asm__("$4")=(P); register u32*a1_ __asm__("$5")=(D); register int a2_ __asm__("$6")=(S); register int*a3_ __asm__("$7")=(H); register int t0_ __asm__("$8")=(A),t1_ __asm__("$9")=(B);\
  __asm__ volatile("jal " #F "\n nop":"+r"(a0_),"+r"(a1_),"+r"(a2_),"+r"(a3_),"+r"(t0_),"+r"(t1_)::"$2","$3","$10","$11","$12","$13","$14","$15","$24","$25","$31","hi","lo","memory"); }while(0)
static NOI void vb_frame(Vb*v,int c,const u8*p,u32*d){
  int s=(p[0]&15)+16,f=p[0]>>4;
  if(f==1) vb_call(vb_ad1,p+1,d,s,v->h[c],60,0); else if(f>1&&f<5) vb_call(vb_ad2,p+1,d,s,v->h[c],y_k[f][0],y_k[f][1]); else vb_call(vb_ad0,p+1,d,s,v->h[c],0,0);
}
static int vb_next(Vb*v){                        /* 28 more samples; 0 = nothing there */
  int c,i;
  if(v->rd+v->bs>v->wr||v->rd>=v->end){ for(c=0;c<v->ch;c++) for(i=0;i<28;i++) v->pcm[c][v->n+i]=VB0; v->n+=28; return 0; }
  for(c=0;c<v->ch;c++) vb_frame(v,c,vb_at(v,v->rd)+c*7680+v->fr*15,v->pcm[c]+v->n);
  v->n+=28; if(++v->fr==512){ v->fr=0; v->rd+=v->bs; }
  return 1;
}
static void vb_drop(Vb*v,int j){ int c,q,k; for(c=0;c<v->ch;c++) for(q=j,k=0;q<v->n;q++,k++) v->pcm[c][k]=v->pcm[c][q]; v->n-=j; }
static void vb_skip(Vb*v,int in){                /* forward by this many samples of 32 kHz */
  while(in>0){ int j; if(v->n<12&&!vb_next(v)) return; j=v->n-8; if(j>in) j=in; vb_drop(v,j); in-=j; }
}
static int silent(s16*o,int k,int*n,int*end){ int i; if(k>2048) k=2048; for(i=0;i<2*k;i++) o[i]=0; *n=k; *end=0; return 0; }
int at3_call(int id,s16*o,int*n,int*end,int*rem);
__asm__(".text\n.set push\n.set noreorder\n.set noat\n"
".globl at3_call\n.type at3_call,@function\nat3_call: lw $8,16($29)\nj x_36f29c\nnop\n.size at3_call,.-at3_call\n"
".globl vb_decode\n.type vb_decode,@function\nvb_decode: lui $2,%hi(y_dec)\naddiu $2,$2,%lo(y_dec)\nsw $8,0($2)\nsw $18,4($2)\nj vb_dec\nsw $17,8($2)\n.size vb_decode,.-vb_decode\n.set pop\n");
typedef struct {u32 p,end,step,len; u32*l,*r,*out; int n;} Mix;
void vb_mix2(Mix*m); void vb_mix1(Mix*m);
u32 y_mix[256]={1};
void vb_out2(const u32*i,u32*o,int n); void vb_out1(const u32*i,u32*o,int n);
int vb_dec(int id,s16*o,int*n,int*end){          /* the fifth argument comes in $t0 (EABI) */
  Vb*v=&y_vb; Mix m; u32*w32=(u32*)o; int i,j=0,need,q,ph=0,a,st=320,w=cs_want(),*rem=(int*)y_dec[0];
  if(y_cs.fresh&&TRACK>=53&&TRACK<=108){         /* start of a cutscene: wait for its clock, then begin at the sample that belongs to the picture */
    if(w==-0x7fffffff){ if(y_cs.wait++<80) return silent(o,512,n,end); w=0; }
    if(w<0) return silent(o,-w,n,end);
    y_cs.fresh=0;
    if(id==VID){ vb_skip(v,v->skip+w/441*320+w%441*320/441); v->out+=w; }
    else for(;;){
      q=at3_call(id,o,n,end,rem); if(q<0||*end) return q;
      if(*n<=w){ w-=*n; continue; }
      for(i=2*w;i<2**n;i++) o[i-2*w]=o[i]; *n-=w; return q;
    }
  } else if(id!=VID) return at3_call(id,o,n,end,rem);
  else if(y_cs.fresh){ y_cs.fresh=0; if(v->rd==2048) vb_skip(v,v->skip); }
  else if(w!=-0x7fffffff){                       /* keep it there: at most 1 % faster or slower, jump when it is far away */
    a=w-(int)v->out; 
    if(a>5300){ vb_skip(v,a/441*320); v->out+=a/441*441; y_cs.avg=0; }
    else if(a<-5300){ y_cs.avg=0; silent(o,2048,n,end); vb_remain(id,rem); return 0; }
    else { y_cs.avg+=(a*16-y_cs.avg)>>3; a=y_cs.avg/16; i=a<0?-a:a; if(i>220){ i=(i-220)/200+1; if(i>3) i=3; st=a<0?320-i:320+i; } }
  }
  need=(v->ph+2048*st)/441+8;                    /* 3 samples before and 4 after the last place */
  while(v->n<need&&v->n<=8+57*28) vb_next(v);
  m.p=(u32)y_firf[v->ph]; m.end=(u32)y_firf+441*32; m.step=st*32; m.len=441*32; m.l=v->pcm[0]; m.r=v->pcm[1];
  for(i=0;i<2048;i+=128){                        /* in pieces: what was stored as a float is read back much later */
    m.out=y_mix; m.n=128; if(v->ch==2){ vb_mix2(&m); vb_out2(y_mix,w32,128); } else { vb_mix1(&m); vb_out1(y_mix,w32,128); } w32+=128;
  }
  ph=(int)(m.p-(u32)y_firf)>>5; j=(int)(m.l-v->pcm[0]);
  vb_drop(v,j); v->ph=ph; v->out+=2048*st/320; *n=2048; *end=v->out>=v->total; vb_remain(id,rem); if(*end) *rem=0; return 0;
}
