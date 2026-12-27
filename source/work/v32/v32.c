/* hand-optimised replacements for hot routines (V32). Built by cc.py; x_ADDR = address in the game image */
typedef unsigned char u8; typedef signed char s8; typedef unsigned short u16; typedef short s16; typedef unsigned int u32;
typedef struct {float x,y,z,w;} V4;
typedef struct {V4 a,b;} Line;
typedef struct {float x,y,z,r; u8 surf; u8 pad[15];} Sph;
typedef struct {V4 mn,mx; u8 surf; u8 pad[15];} Box;
typedef struct {s16 mx0,my0,mz0,first,mx1,my1,mz1,last;} Grp;
typedef struct {u16 v[3]; u8 surf,pad;} Tri;
typedef struct {u8 p[0x30]; u16 nbox,ntri; u8 nsph,nline,ngrp,pad; Sph*sph; void*lines; Box*box; Grp*grp; u8*vert; Tri*tri;} Col;
#define INL static inline __attribute__((always_inline))
#define NOI __attribute__((noinline))
#define likely(x) __builtin_expect(!!(x),1)
#define unlikely(x) __builtin_expect(!!(x),0)
INL float sqrtf_(float x){float r; __asm__("sqrt.s %0,%1":"=f"(r):"f"(x)); return r;}
INL float fabsf_(float x){float r; __asm__("abs.s %0,%1":"=f"(r):"f"(x)); return r;}
INL u8*gp_(void){u8*g; __asm__("move %0,$28":"=r"(g)); return g;}
#define GP(o,t) (*(t*)(gp_()+(o)))
/* the game passes 8 arguments in registers ($4-$11), the compiler 4 and the rest on the stack */
#define OUT6(n,t) __asm__(".text\n.set noreorder\n.globl " #n "\n.type " #n ",@function\n.ent " #n "\n" #n ":\n lw $8,16($sp)\n j " #t "\n lw $9,20($sp)\n.end " #n "\n.size " #n ",.-" #n "\n.set reorder\n")
#define IN8(n,t) __asm__(".text\n.set noreorder\n.globl " #n "\n.type " #n ",@function\n.ent " #n "\n" #n ":\n addiu $sp,$sp,-48\n sw $31,44($sp)\n sw $8,16($sp)\n sw $9,20($sp)\n sw $10,24($sp)\n jal " #t "\n sw $11,28($sp)\n lw $31,44($sp)\n jr $31\n addiu $sp,$sp,48\n.end " #n "\n.size " #n ",.-" #n "\n.set reorder\n")
#define IN10(n,t) __asm__(".text\n.set noreorder\n.globl " #n "\n.type " #n ",@function\n.ent " #n "\n" #n ":\n lw $2,0($sp)\n lw $3,4($sp)\n addiu $sp,$sp,-48\n sw $31,44($sp)\n sw $8,16($sp)\n sw $9,20($sp)\n sw $10,24($sp)\n sw $11,28($sp)\n sw $2,32($sp)\n jal " #t "\n sw $3,36($sp)\n lw $31,44($sp)\n jr $31\n addiu $sp,$sp,48\n.end " #n "\n.size " #n ",.-" #n "\n.set reorder\n")
OUT6(o_0ada34,x_0ada34); OUT6(o_0ad8ec,x_0ad8ec);
extern int o_0ada34(const Line*,const u8*,const Tri*,void*,float*,void*), o_0ad8ec(const Line*,const u8*,const Tri*,void*,float*,void*);
IN8(e_vert_line,vert_line); IN8(e_proc_line,proc_line); IN10(e_near_tris,near_tris);
extern int x_0ad554(const Line*,const Sph*,void*,float*), x_0af060(const Line*,const Box*,void*,float*), x_689ca8(const Line*,const void*), x_0ad2a8(const Line*,const Sph*);
extern int x_0af6d0(const Line*,const u8*,const Tri*);
extern u8 x_3b53c0[];                       /* last hit triangle: 3 points + flag */
/* ------------------------------------------------------------------ script interpreter */
typedef struct {u8 p0[0x10]; int pc; u8 p1[0x54-0x14]; int loc[(0x1fc-0x54)/4]; int sp; u8 p2[0x20c-0x200]; u8 neg;} Scr;
typedef struct {u32 z; int(*f)(Scr*,int);} Op;
extern Op x_3806e0[];
int run_ops(Scr*s){
  u8*g=gp_();
  for(;;){
    int pc=s->pc; u8*p=*(u8**)(g-0x71dc)+pc; u32 lo=p[0],hi=p[1]; int(*f)(Scr*,int);
    s->pc=pc+2; s->neg=hi>>7; lo|=(hi&0x7f)<<8;
    f=x_3806e0[lo].f;
    if(unlikely(!f)) return -1;
    int r=f(s,lo)<<24;
    if(r) return r>>24;
  }
}
/* 0x06189c (a0 script, a1 &pc, a2 count, a3 out); v1 cursor, t1 script space. Written by hand: no saves, no jump table */
__asm__(".text\n.set noreorder\n.set noat\n.globl get_params\n.type get_params,@function\n.ent get_params\nget_params:\n"
" lw $9,-0x71dc($28)\n lw $3,0($5)\n addu $3,$3,$9\n"
"1: lbu $10,0($3)\n sltiu $1,$10,11\n beqz $1,10f\n addiu $1,$10,-7\n"
" beqz $1,3f\n addiu $11,$10,-9\n"
" beqz $11,4f\n addiu $11,$10,-6\n beqz $11,4f\n sltiu $1,$10,3\n beqz $1,5f\n nop\n"
" beqz $10,20f\n addiu $3,$3,1\n move $2,$0\n"                                          /* 1,2: zero ; 0: end of list */
"2: addiu $6,$6,-1\n sw $2,0($7)\n bnez $6,1b\n addiu $7,$7,4\n"
" subu $3,$3,$9\n sw $3,0($5)\n jr $31\n move $2,$6\n"
"3: lb $2,1($3)\n b 2b\n addiu $3,$3,2\n"                                               /* 7: byte */
"4: lwr $2,1($3)\n lwl $2,4($3)\n b 2b\n addiu $3,$3,5\n"                                /* 6,9: word */
"5: addiu $1,$10,-4\n beqz $1,6f\n addiu $1,$10,-8\n beqz $1,7f\n addiu $1,$10,-3\n beqz $1,8f\n addiu $1,$10,-5\n beqz $1,9f\n addiu $3,$3,1\n"
" subu $2,$3,$9\n"                                                                      /* 10: text, value = its offset */
"51: lb $11,0($3)\n bnez $11,51b\n addiu $3,$3,1\n b 2b\n nop\n"
"6: lwr $2,1($3)\n lwl $2,4($3)\n addiu $3,$3,3\n b 2b\n sll $2,$2,16\n"
"7: lb $2,2($3)\n lbu $11,1($3)\n sll $2,$2,8\n addiu $3,$3,3\n b 2b\n or $2,$2,$11\n"
"8: lbu $2,1($3)\n addiu $3,$3,2\n b 2b\n sll $2,$2,24\n"
"9: lwr $2,0($3)\n lwl $2,3($3)\n addiu $3,$3,3\n b 2b\n sll $2,$2,8\n"
/* variables */
"10: sltiu $1,$10,0x6d\n beqz $1,12f\n addiu $11,$10,-13\n bltz $11,11f\n lw $12,0x1fc($4)\n addu $11,$11,$12\n"
"101: sll $11,$11,2\n addu $11,$11,$4\n lw $2,0x54($11)\n b 2b\n addiu $3,$3,1\n"
"11: b 101b\n addiu $11,$11,106\n"
"12: sltiu $1,$10,0xcd\n bnez $1,14f\n lbu $11,1($3)\n sltiu $1,$10,0xe6\n beqz $1,15f\n addiu $10,$10,-0xcd\n"
" sll $10,$10,8\n or $11,$11,$10\n addiu $3,$3,2\n"
"13: sll $11,$11,2\n addu $11,$11,$9\n b 2b\n lw $2,0($11)\n"
"14: lw $12,0x1fc($4)\n lbu $13,2($3)\n addu $11,$11,$12\n sll $11,$11,2\n addu $11,$11,$4\n lw $11,0x54($11)\n addiu $3,$3,3\n"
" sltu $1,$11,$13\n beqz $1,16f\n addu $11,$11,$12\n addu $11,$11,$10\n sll $11,$11,2\n addu $11,$11,$4\n b 2b\n lw $2,0x54-4*0x6d($11)\n"
"15: lw $12,0x1fc($4)\n lbu $13,2($3)\n addu $13,$13,$12\n sll $13,$13,2\n addu $13,$13,$4\n lw $13,0x54($13)\n lbu $12,3($3)\n addiu $3,$3,4\n"
" sltu $1,$13,$12\n beqz $1,16f\n addiu $10,$10,0xcd-0xe6\n sll $10,$10,8\n addu $11,$11,$10\n b 13b\n addu $11,$11,$13\n"
"16: b 2b\n lw $2,0x176c($28)\n"
"20: subu $3,$3,$9\n sw $3,0($5)\n jr $31\n move $2,$6\n"
".end get_params\n.size get_params,.-get_params\n.set reorder\n.set at\n");
/* ------------------------------------------------------------------ line against a collision model */
typedef struct {float x0,y0,z0,x1,y1,z1; int ix0,iy0,iz0,ix1,iy1,iz1;} Bb;
INL void mm(float a,float b,float*lo,float*hi){if(b<a){*lo=b;*hi=a;}else{*lo=a;*hi=b;}}
INL void bbline(const Line*l,Bb*b){
  mm(l->a.x,l->b.x,&b->x0,&b->x1); mm(l->a.y,l->b.y,&b->y0,&b->y1); mm(l->a.z,l->b.z,&b->z0,&b->z1);
}
INL void bbint(Bb*b){
  b->ix0=(int)(b->x0*128.f)-2; b->iy0=(int)(b->y0*128.f)-2; b->iz0=(int)(b->z0*128.f)-2;
  b->ix1=(int)(b->x1*128.f)+2; b->iy1=(int)(b->y1*128.f)+2; b->iz1=(int)(b->z1*128.f)+2;
}
INL int boxout(const Bb*b,const Box*x){
  return b->x1<x->mn.x||x->mx.x<b->x0||b->y1<x->mn.y||x->mx.y<b->y0||b->z1<x->mn.z||x->mx.z<b->z0;
}
INL int grpout(const Bb*b,const Grp*q){
  return q->mx0>b->ix1||q->mx1<b->ix0||q->my0>b->iy1||q->my1<b->iy0||q->mz0>b->iz1||q->mz1<b->iz0;
}
INL int out1(int a,int b,int c,int lo,int hi){
  if(a<lo) return b<lo&&c<lo;
  if(a>hi) return b>hi&&c>hi;
  return 0;
}
INL int triout(const Bb*b,const u8*vb,const Tri*t){
  const s16*A=(const s16*)(vb+t->v[0]),*B=(const s16*)(vb+t->v[1]),*C=(const s16*)(vb+t->v[2]);
  return out1(A[0],B[0],C[0],b->ix0,b->ix1)||out1(A[1],B[1],C[1],b->iy0,b->iy1)||out1(A[2],B[2],C[2],b->iz0,b->iz1);
}
INL void grpf(const Grp*g,V4*o){
  const float k=1.f/128.f;
  o[0].x=g->mx0*k; o[0].y=g->my0*k; o[0].z=g->mz0*k; o[1].x=g->mx1*k; o[1].y=g->my1*k; o[1].z=g->mz1*k;
}
/* surface filters: bit set = skip */
#define SEE   ((0x80010180u)|(1u<<31)|(1u<<12))
#define SHOOT ((0x80010100u)|(1u<<31)|(1u<<12))
INL int skipt(u32 mask,u32 s){return s<32&&(mask>>s&1);}
INL void xf(V4*o,const float*m,const V4*i){
  float x=i->x,y=i->y,z=i->z;
  o->x=x*m[0]+y*m[4]+z*m[8]+m[12]; o->y=x*m[1]+y*m[5]+z*m[9]+m[13]; o->z=x*m[2]+y*m[6]+z*m[10]+m[14];
}
INL void rot(V4*o,const float*m,const V4*i){
  float x=i->x,y=i->y,z=i->z;
  o->x=x*m[0]+y*m[4]+z*m[8]; o->y=x*m[1]+y*m[5]+z*m[9]; o->z=x*m[2]+y*m[6]+z*m[10];
}
INL void cpyw(void*d,const void*s,int n){int*a=d; const int*b=s; do{*a++=*b++;}while(--n);}
/* 0x0b026c */
int vert_line(const Line*l,const float*m,const Col*c,V4*out,float*dist,int flag,int t2,V4*tri){
  Bb b; float best=0; int i; V4 gb[2];
  u32 mask=(flag&0xff)?0x180:0;
  best=*dist; bbline(l,&b);
  for(i=0;i<c->nsph;i++){const Sph*s=c->sph+i; if(skipt(mask,s->surf)) continue; x_0ad554(l,s,out,&best);}
  if(c->nbox){const Box*x=c->box; i=c->nbox; do{ if(!boxout(&b,x)&&!skipt(mask,x->surf)) x_0af060(l,x,out,&best); x++;}while(--i);}
  x_3b53c0[0x30]=0;
  if(c->ntri){
    const Tri*T=c->tri; const u8*vb=c->vert;
    bbint(&b);
    if(c->ngrp>=2){
      const Grp*g=c->grp; i=c->ngrp;
      do{
        if(!grpout(&b,g)){
          grpf(g,gb);
          if(x_689ca8(l,gb)&&g->first<=g->last){
            const Tri*t=T+g->first; int n=g->last-g->first+1;
            do{ if(!triout(&b,vb,t)&&!skipt(mask,t->surf)) o_0ada34(l,vb,t,out,&best,x_3b53c0); t++;}while(--n);
          }
        }
        g++;
      }while(--i);
    }else{
      const Tri*t=T; int n=c->ntri;
      do{ if(!triout(&b,vb,t)&&!skipt(mask,t->surf)) o_0ada34(l,vb,t,out,&best,x_3b53c0); t++;}while(--n);
    }
  }
  if(!(best<*dist)) return 0;
  xf(out,m,out); rot(out+1,m,out+1);
  if(x_3b53c0[0x30]&&tri){
    V4*s=(V4*)x_3b53c0;
    cpyw(tri,s,12); *((u8*)tri+0x30)=x_3b53c0[0x30];
    xf(tri,m,tri); xf(tri+1,m,tri+1); xf(tri+2,m,tri+2);
  }
  *dist=best;
  return 1;
}
/* 0x0afcec */
int proc_line(const Line*l,const Col*c,V4*out,float*dist,int f1,int f2){
  Bb b; float best=*dist; int i; V4 gb[2];
  u32 mask=((f1&0xff)?SEE:0)|((f2&0xff)?SHOOT:0);
  bbline(l,&b);
  for(i=0;i<c->nsph;i++){Sph*s=c->sph+i;
    if(s->x!=s->x) s->x=0; if(s->y!=s->y) s->y=0; if(s->z!=s->z) s->z=0;
    if(skipt(mask,s->surf)) continue; x_0ad554(l,s,out,&best);}
  if(c->nbox){const Box*x=c->box; i=c->nbox; do{ if(!boxout(&b,x)&&!skipt(mask,x->surf)) x_0af060(l,x,out,&best); x++;}while(--i);}
  if(c->ntri){
    const Tri*T=c->tri; const u8*vb=c->vert;
    bbint(&b);
    if(c->ngrp>=2){
      const Grp*g=c->grp; i=c->ngrp;
      do{
        if(!grpout(&b,g)){
          grpf(g,gb);
          if(x_689ca8(l,gb)&&g->first<=g->last){
            const Tri*t=T+g->first; int n=g->last-g->first+1;
            do{ if(!triout(&b,vb,t)&&!skipt(mask,t->surf)) o_0ad8ec(l,vb,t,out,&best,0); t++;}while(--n);
          }
        }
        g++;
      }while(--i);
    }else{
      const Tri*t=T; int n=c->ntri;
      do{ if(!triout(&b,vb,t)&&!skipt(mask,t->surf)) o_0ad8ec(l,vb,t,out,&best,0); t++;}while(--n);
    }
  }
  if(!(best<*dist)) return 0;
  *dist=best;
  return 1;
}
/* 0x0af800 */
int test_line(const Line*l,const Col*c,int f1,int f2){
  Bb b; int i; V4 gb[2];
  u32 mask=((f1&0xff)?SEE:0)|((f2&0xff)?SHOOT:0);
  bbline(l,&b);
  for(i=0;i<c->nsph;i++){const Sph*s=c->sph+i; if(skipt(mask,s->surf)) continue; if(x_0ad2a8(l,s)) return 1;}
  if(c->nbox){const Box*x=c->box; i=c->nbox; do{ if(!boxout(&b,x)&&!skipt(mask,x->surf)&&x_689ca8(l,x)) return 1; x++;}while(--i);}
  if(c->ntri){
    const Tri*T=c->tri; const u8*vb=c->vert;
    bbint(&b);
    if(c->ngrp>=2){
      const Grp*g=c->grp; i=c->ngrp;
      do{
        if(!grpout(&b,g)){
          grpf(g,gb);
          if(x_689ca8(l,gb)&&g->first<=g->last){
            const Tri*t=T+g->first; int n=g->last-g->first+1;
            do{ if(!triout(&b,vb,t)&&!skipt(mask,t->surf)&&x_0af6d0(l,vb,t)) return 1; t++;}while(--n);
          }
        }
        g++;
      }while(--i);
    }else{
      const Tri*t=T; int n=c->ntri;
      do{ if(!triout(&b,vb,t)&&!skipt(mask,t->surf)&&x_0af6d0(l,vb,t)) return 1; t++;}while(--n);
    }
  }
  return 0;
}
/* ------------------------------------------------------------------ spheres and lines against the triangles (0x0ac8ac) */
typedef struct {float x,y,z;} V3;
typedef struct {float x,y,z,r; V4 pt,nrm; } SphC;       /* 0x40 bytes: centre, contact, normal, depth */
typedef struct {V4 p; u32 r4[3]; float best2;} S0;
INL V3 v3(float x,float y,float z){V3 r={x,y,z}; return r;}
INL V3 sub(V3 a,V3 b){return v3(a.x-b.x,a.y-b.y,a.z-b.z);}
INL float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
INL V3 crs(V3 a,V3 b){return v3(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);}
INL V3 mad(V3 a,V3 d,float s){return v3(a.x+d.x*s,a.y+d.y*s,a.z+d.z*s);}
extern float x_68b050[],x_68b0d0[],x_68b150[],x_68b1d0[],x_68b1e0[];
typedef struct {V3 A,B,C,N,ab,ac,ba,cb,Nab,Nac,Nbc;} TriW;
/* closest point of the triangle to P (radius r, plane distance d) */
static NOI int closest(const TriW*t,const V3*P_,float r,float d,V3*out){
  V3 P=*P_, pa=sub(P,t->A), pb=sub(P,t->B);
  float s2=dot(crs(t->ab,pa),t->Nab), s1=dot(crs(t->ac,pa),t->Nac), s0=dot(crs(t->cb,pb),t->Nbc);
  const V3*a,*b=0;
  if(s2>=0){
    if(s1>=0){
      if(s0>=0){*out=mad(P,t->N,-d); return 1;}
      a=&t->B; b=&t->C;
    }else if(s0>=0){a=&t->A; b=&t->C;}
    else a=&t->C;
  }else{
    if(s1>=0){ if(s0>=0){a=&t->A; b=&t->B;} else a=&t->B; }
    else if(s0>=0) a=&t->A;
    else return 0;
  }
  V3 pv=sub(P,*a); float q=dot(pv,pv), r2=r*r;
  if(q<=r2){*out=*a; return 1;}
  if(!b) return 0;
  V3 e=sub(*b,*a); float l2=dot(e,e), k=1.f/sqrtf_(l2); e=v3(e.x*k,e.y*k,e.z*k);
  float s=dot(pv,e);
  if(s<0) return 0;
  q-=s*s;
  if(q>r2) return 0;
  float len=sqrtf_(l2);
  if(s-sqrtf_(r2-q)>len) return 0;
  if(len<s) s=len;
  *out=mad(*a,e,s);
  return 1;
}
INL void ext(Bb*b,float x,float y,float z,float r){
  float v;
  v=x-r; if(v<b->x0) b->x0=v; v=x+r; if(b->x1<v) b->x1=v;
  v=y-r; if(v<b->y0) b->y0=v; v=y+r; if(b->y1<v) b->y1=v;
  v=z-r; if(v<b->z0) b->z0=v; v=z+r; if(b->z1<v) b->z1=v;
}
typedef struct {u8 b[0x40];} Rec;
INL V3 vtx(const s16*p){const float k=1.f/128.f; return v3(p[0]*k,p[1]*k,p[2]*k);}
/* one triangle that is near; returns 1 when it passes the bounding tests */
typedef struct {const u8*sph,*sphe,*lin,*line; u8*lout; V3 cen; float R; float s603;} Job;
static NOI int one_tri(Job*j,const Tri*t,const s16*pa,const s16*pb,const s16*pc){
  TriW w; w.A=vtx(pa); w.B=vtx(pb); w.C=vtx(pc);
  const float k=1.f/3.f;
  V3 c=v3((w.A.x+w.B.x+w.C.x)*k,(w.A.y+w.B.y+w.C.y)*k,(w.A.z+w.B.z+w.C.z)*k);
  V3 da=sub(w.A,c),db=sub(w.B,c),dc=sub(w.C,c),dd=sub(j->cen,c);
  float ra=dot(da,da),rb=dot(db,db),rc=dot(dc,dc); if(ra<rb) ra=rb; if(ra<rc) ra=rc;
  float rad=sqrtf_(ra), q=rad+j->R;
  if(dot(dd,dd)>q*q) return 0;
  w.ab=sub(w.B,w.A); w.ac=sub(w.C,w.A);
  V3 n=crs(w.ac,w.ab); w.Nac=n;
  float inv=1.f/sqrtf_(dot(n,n));
  w.N=v3(n.x*inv,n.y*inv,n.z*inv);
  if(fabsf_(dot(w.N,sub(j->cen,w.A)))>j->R) return 0;
  float D=dot(w.N,w.A);
  w.ba=sub(w.A,w.B); w.cb=sub(w.C,w.B);
  w.Nab=crs(w.ab,w.ac); w.Nbc=crs(w.cb,w.ba);
  const u8*s;
  for(s=j->sph;s!=j->sphe;s+=0x40){
    const float*f=(const float*)s; V3 P=v3(f[0],f[1],f[2]),e=sub(P,c),h; float r=f[3];
    q=rad+r;
    if(dot(e,e)>q*q) continue;
    float d=dot(P,w.N)-D;
    if(fabsf_(d)>r||d*d>f[7]) continue;
    if(!closest(&w,&P,r,d,&h)) continue;
    if(j->s603>=f[7]) continue;
    e=sub(P,h); q=dot(e,e); j->s603=q; inv=1.f/sqrtf_(q);
    float*o=(float*)s;
    o[4]=h.x; o[5]=h.y; o[6]=h.z; o[7]=q;
    o[8]=e.x*inv; o[9]=e.y*inv; o[10]=e.z*inv;
    /* the original takes the second surface from two triangles back; kept as it is */
    ((u32*)s)[11]=*(const u16*)(s+0x2c)+((u32)*(const u16*)((const u8*)t-10)<<16);
    o[12]=r-sqrtf_(q);
  }
  if(j->lin!=j->line&&j->lout){
    u8*lo=j->lout; const u8*l;
    for(l=j->lin;l!=j->line;l+=0x20,lo+=0x20){
      const float*f=(const float*)l; V3 p=v3(f[0],f[1],f[2]),p1=v3(f[4],f[5],f[6]);
      float a=dot(p,w.N),b=dot(p1,w.N);
      if((a>D)==(b>D)) continue;
      V3 e=sub(p1,p); float u=(D-a)*(1.f/dot(e,w.N)); float*o=(float*)lo;
      if(u>=o[3]) continue;
      p=v3(e.x*u+p.x,e.y*u+p.y,e.z*u+p.z);
      V3 xa=sub(p,w.A),xb=sub(p,w.B);
      if(!(dot(crs(w.ab,xa),w.Nab)>=0&&dot(crs(w.ac,xa),w.Nac)>=0&&dot(crs(w.cb,xb),w.Nbc)>=0)) continue;
      o[0]=p.x; o[1]=p.y; o[2]=p.z; o[3]=u; o[4]=w.N.x; o[5]=w.N.y; o[6]=w.N.z;
      ((u32*)lo)[7]=(u32)*(const u16*)((const u8*)t+6)<<16;
    }
  }
  return 1;
}
/* a0,a1: boxes ; a2: triangles ; stack: vertices, spheres, end, lines, end, line results */
int near_tris(const Grp*g,const Grp*ge,const Tri*T,int unused,const u8*vb,const u8*sph,const u8*sphe,const u8*lin,const u8*line,u8*lout){
  Job j; Bb b,c; int n=0; const u8*p;
  j.sph=sph; j.sphe=sphe; j.lin=lin; j.line=line; j.lout=lout;
  j.cen=v3(x_68b050[0],x_68b0d0[0],x_68b150[0]); j.R=x_68b1d0[0]; j.s603=x_68b1e0[0];
  b.x0=j.cen.x-j.R; b.x1=j.cen.x+j.R; b.y0=j.cen.y-j.R; b.y1=j.cen.y+j.R; b.z0=j.cen.z-j.R; b.z1=j.cen.z+j.R;
  c=b; bbint(&b);
  for(p=sph;p!=sphe;p+=0x40){const float*f=(const float*)p; ext(&c,f[0],f[1],f[2],f[3]);}
  if(lout) for(p=lin;p!=line;p+=0x20){const float*f=(const float*)p; ext(&c,f[0],f[1],f[2],0); ext(&c,f[4],f[5],f[6],0);}
  bbint(&c);
  for(;g!=ge;g++){
    if(grpout(&b,g)) continue;
    /* exact test of the original */
    { const float k=1.f/128.f; float r=j.R;
      if(j.cen.x<g->mx0*k-r||j.cen.y<g->my0*k-r||j.cen.z<g->mz0*k-r||j.cen.x>g->mx1*k+r||j.cen.y>g->my1*k+r||j.cen.z>g->mz1*k+r) continue; }
    const Tri*t=T+(u16)g->first,*te=T+(u16)g->last+1;
    for(;t!=te;t++){
      const s16*A=(const s16*)(vb+t->v[0]),*B=(const s16*)(vb+t->v[1]),*C=(const s16*)(vb+t->v[2]);
      if(out1(A[0],B[0],C[0],c.ix0,c.ix1)||out1(A[1],B[1],C[1],c.iy0,c.iy1)||out1(A[2],B[2],C[2],c.iz0,c.iz1)) continue;
      n+=one_tri(&j,t,A,B,C);
    }
  }
  x_68b1e0[0]=j.s603;
  return n;
}
/* ------------------------------------------------------------------ small ones */
/* 0x2e9ec8: texture coordinates of flat sprites; float(u)*2^-15*2^k truncated is a plain shift */
void scale_uv(u16*p,int n){
  const s8*t=GP(0xe70,const s8*); int a,b;
  if(!t||!n) return;
  a=15-(t[10]&0x3f); b=15-(t[11]&0x3f);
  if(((a|b)&~31)==0){ do{ u32 u=p[0],v=p[1]; p[0]=u>>a; p[1]=v>>b; p+=8; }while(--n); return; }
  do{ u32 u=p[0],v=p[1]; p[0]=a<0?u<<(-a&31):u>>a; p[1]=b<0?v<<(-b&31):v>>b; p+=8; }while(--n);
}
extern u32 x_6727c0[];
void clr_list(void){ u32*p=x_6727c0,*e=p+0x26c/4-3; do{p[0]=0;p[1]=0;p[2]=0;p[3]=0;p[4]=0;p[5]=0;p[6]=0;p[7]=0;p+=8;}while(p!=e); p[0]=0;p[1]=0;p[2]=0; }
/* twenty tables of 64 halfwords */
void clr128(u16*p){ u32*q=(u32*)(p+1),*e; p[0]=0; e=q+28; do{q[0]=0;q[1]=0;q[2]=0;q[3]=0;q[4]=0;q[5]=0;q[6]=0;q+=7;}while(q!=e); q[0]=0;q[1]=0;q[2]=0; ((u16*)q)[6]=0; }
extern int x_2b4a34(const u16*); extern int x_2b5874(const u16*,u16*); extern void*x_689070(void*,int,int);
/* 0x2b5a5c: replaces ~k~ button names in a text of 256 characters */
void fix_text(u16*s){
  u16 a[256],b[256]; int n,i=0,o=0,j,m;
  if(!s) return;
  n=x_2b4a34(s);
  for(i=0;i+2<n;i++) if(unlikely(s[i]=='~')&&s[i+1]=='k'&&s[i+2]=='~') goto slow;
  if(n<256) x_689070(s+n,0,512-2*n);
  return;
slow:
  x_689070(b,0,512);
  i=0;
  while(i<n){
    if(s[i]=='~'&&s[i+1]=='k'&&s[i+2]=='~'){
      i=(i+4)&0xffff;
      i=((x_2b5874(s+i,b)+i)&0xffff)+1; i&=0xffff;
      m=x_2b4a34(b);
      for(j=0;j<m;j++){a[o++]=b[j]; b[j]=0;}
    }else a[o++]=s[i++];
  }
  a[o]=0;
  m=x_2b4a34(a);
  for(j=0;j<m;j++) s[j]=a[j];
  if(m<256) x_689070(s+m,0,512-2*m);
}
/* ------------------------------------------------------------------ meshes near the camera: output of the clip driver */
typedef struct {int ff,base; u32 cnt; u8*low;} ClipS;
extern ClipS x_68b240; extern float x_68b400[4][4];
extern u32*x_3c3370;             /* display list write pointer; +0xc top of the vertex space; +0x14 current base */
#define TOP  (*(u8**)((u8*)&x_3c3370+0xc))
#define BASE (*(u32*)((u8*)&x_3c3370+0x14))
/* part of a strip: state that has not changed is not sent again */
void strip_out(u32 v,int n,int par){
  ClipS*s=&x_68b240; u32*d=x_3c3370; u32 b;
  if(!n) return;
  b=(v>>8)&0xf0000; par&=1;
  if(par!=s->ff){s->ff=par; *d++=0x9b000000u|par;}
  if((int)b!=s->base){ if(s->base<0) *d++=0x12000115; s->base=b; BASE=b; *d++=0x10000000|b; }
  d[0]=0x01000000|(v&0xffffff); d[1]=0x04040000+n+2;
  x_3c3370=d+2;
}
/* the clipped triangles of one mesh in a single draw */
void clip_end(void){
  ClipS*s=&x_68b240; u32*d=x_3c3370; u32 v=(u32)s->low,b=(v>>8)&0xf0000,n=s->cnt;
  if(!n) return;
  s->cnt=0;
  if(s->ff!=0) *d++=0x9b000000u;
  *d++=0x1200019f; *d++=0x10000000|b; BASE=b; *d++=0x01000000|(v&0xffffff); *d++=0x04030000|n;
  x_3c3370=d; s->ff=0; s->base=-1;
}
typedef struct {float x,y,z,a,b;} CV;          /* position and the weights of the second and third corner */
typedef struct {u8 u,v; u16 c; s16 x,y,z;} __attribute__((packed,aligned(2))) MV;
typedef struct {float u,v; u32 c; float x,y,z;} OV;
void clip_tri(const MV*m,int par){
  CV p0[8],p1[8]; CV*A=p0,*B=p1; float (*P)[4]=x_68b400; int n=3,i,k; u32 need=0;
  const float q=1.f/32768.f;
  for(i=0;i<3;i++){p0[i].x=m[i].x*q; p0[i].y=m[i].y*q; p0[i].z=m[i].z*q; p0[i].a=0; p0[i].b=0;}
  p0[1].a=1.f; p0[2].b=1.f;
  for(k=0;k<4;k++){
    float*r=P[k]; int o=0;
    if(p0[0].x*r[0]+p0[0].y*r[1]+p0[0].z*r[2]+r[3]>0) o=1;
    if(p0[1].x*r[0]+p0[1].y*r[1]+p0[1].z*r[2]+r[3]>0) o++;
    if(p0[2].x*r[0]+p0[2].y*r[1]+p0[2].z*r[2]+r[3]>0) o++;
    if(o==3) return;
    if(o) need|=1<<k;
  }
  for(k=0;need;k++,need>>=1){
    float*r=P[k]; const CV*l,*c,*e; CV*o; float dl;
    if(!(need&1)) continue;
    e=A+n; l=e-1; o=B; dl=l->x*r[0]+l->y*r[1]+l->z*r[2]+r[3];
    for(c=A;c!=e;l=c,c++){
      float d=c->x*r[0]+c->y*r[1]+c->z*r[2]+r[3];
      if(dl<=0){ *o++=*l; if(d<=0){dl=d; continue;} }
      else if(!(d<=0)){dl=d; continue;}
      { float t=dl/(dl-d),s=1.f-t; o->x=l->x*s+c->x*t; o->y=l->y*s+c->y*t; o->z=l->z*s+c->z*t; o->a=l->a*s+c->a*t; o->b=l->b*s+c->b*t; o++; }
      dl=d;
    }
    n=o-B; if(n<3) return;
    { CV*t=A; A=B; B=t; }
  }
  {
    OV w[8]; ClipS*s=&x_68b240; OV*o; float u0=m[0].u,v0=m[0].v,u1=(float)m[1].u-u0,v1=(float)m[1].v-v0,u2=(float)m[2].u-u0,v2=(float)m[2].v-v0; float C[3][3];
    for(i=0;i<3;i++){u32 c=m[i].c; C[i][0]=(int)((c&31)<<3|(c>>2&7)); C[i][1]=(int)((c>>2&0xf8)|(c>>7&7)); C[i][2]=(int)((c>>7&0xf8)|(c>>12&7));}
    for(i=1;i<3;i++) for(k=0;k<3;k++) C[i][k]-=C[0][k];
    for(i=0;i<n;i++){
      float a=A[i].a,b=A[i].b;
      w[i].u=(u0+u1*a+u2*b)*(1.f/128.f); w[i].v=(v0+v1*a+v2*b)*(1.f/128.f);
      w[i].c=0xff000000u|(int)(C[0][0]+C[1][0]*a+C[2][0]*b)|(int)(C[0][1]+C[1][1]*a+C[2][1]*b)<<8|(int)(C[0][2]+C[1][2]*a+C[2][2]*b)<<16;
      w[i].x=A[i].x; w[i].y=A[i].y; w[i].z=A[i].z;
    }
    k=(n-2)*3; if(!s->cnt) s->low=(u8*)((u32)TOP&~3u);
    s->cnt+=k; o=(OV*)s->low-k; s->low=(u8*)o; TOP=(u8*)o;
    par=(par&1)?1:0;
    for(i=1;i<n-1;i++,o+=3){ o[0]=w[0]; o[1+par]=w[i]; o[2-par]=w[i+1]; }
  }
}
void clip_one(const MV*m,int par){ x_68b240.cnt=0; clip_tri(m,par); clip_end(); }
/* ------------------------------------------------------------------ light effects of an object (0x238c80): leave at once when none of them does anything now */
typedef struct {u8 p0[0x14]; u8 type; u8 p1[0x28-0x15]; u8 mode; u8 p2[3]; u8 flags; u8 p3[0x40-0x2d];} Fx;
extern void y_238c80(void*);
void fx_pre(u8*o){
  u8*g=gp_(); u32 f=*(u32*)(o+0x48); int i,n,id; const u8*mi; const Fx*e; u32 t,h;
  if((f&0x2080000)!=0x80000) return;
  if(*(float*)(o+0x28)<0.96f) return;
  id=*(s16*)(o+0x56);
  if(unlikely(id>=*(int*)(g+0x1de8))) goto full;
  mi=(*(const u8***)(g+0x18))[id]; n=mi[0x11];
  if(!n) return;
  i=*(s16*)(mi+0x18);
  if(unlikely(i<0)) goto full;
  e=*(const Fx**)(g+0x21e0)+i; t=*(u32*)(g+0x1dec); h=g[0x1de0]; h=h>=19||h<7;
  i=0;
  do{
    if(!e->type){
      u32 m=e->mode;
      if(e->flags&12) goto full;
      if(m==1){ if(h) goto full; }
      else if(m==3){ if(h||*(float*)(g+0x1ed0)>0.5f) goto full; }
      else if(m<15&&(0x405>>m&1)) goto full;                                     /* 0,2,3,10: (almost) always on */
      else if(m==11){ if(h) goto full; }
      else if(m>=4&&m<=9){ if((!(m&1)||h)&&((t+(i<<(7+((m-4)>>1))))&(0x200<<((m-4)>>1)))) goto full; }
    }else if(e->type==4&&!(*(float*)(g+0x2434)<0)) goto full;
    e++;
  }while(++i<n);
  return;
full:
  y_238c80(o);
}
/* ------------------------------------------------------------------ search back in the display list for the current state (0x686e5c) */
__asm__(".text\n.set noreorder\n.set noat\n.globl dl_scan\n.type dl_scan,@function\n.ent dl_scan\ndl_scan:\n"
" addiu $29,$29,-272\n move $1,$19\n addiu $25,$19,256\n move $24,$29\n"
"1: lw $9,0($1)\n lw $11,4($1)\n addiu $1,$1,16\n sw $9,0($24)\n sw $11,4($24)\n lw $9,-8($1)\n lw $11,-4($1)\n addiu $24,$24,16\n sw $9,-8($24)\n bne $1,$25,1b\n sw $11,-4($24)\n"
"2: addiu $1,$8,-32\n slt $1,$1,$10\n bnez $1,5f\n lbu $9,-1($8)\n"
#define SC(k,r,q,nx) " addu " r "," r ",$29\n lb " r ",0(" r ")\n bgez " r "," #k "f\n lbu " q "," nx "($8)\n"
SC(11,"$9","$11","-5") SC(12,"$11","$9","-9") SC(13,"$9","$11","-13") SC(14,"$11","$9","-17") SC(15,"$9","$11","-21") SC(16,"$11","$9","-25") SC(17,"$9","$11","-29") SC(18,"$11","$9","-33")
" b 2b\n addiu $8,$8,-32\n"
"11: b 3f\n addiu $8,$8,-4\n12: b 3f\n addiu $8,$8,-8\n13: b 3f\n addiu $8,$8,-12\n14: b 3f\n addiu $8,$8,-16\n15: b 3f\n addiu $8,$8,-20\n16: b 3f\n addiu $8,$8,-24\n17: b 3f\n addiu $8,$8,-28\n18: addiu $8,$8,-32\n"
/* a register not seen yet: note its last value and stop looking for it */
"3: lw $9,0($8)\n srl $11,$9,24\n addu $11,$11,$29\n lbu $24,0($11)\n li $25,255\n sb $25,0($11)\n li $25,1\n sllv $25,$25,$24\n or $12,$12,$25\n sll $24,$24,2\n addu $24,$24,$14\n and $25,$12,$13\n bne $25,$13,4f\n sw $9,0($24)\n"
" jr $31\n addiu $29,$29,272\n"
"4: b 2b\n nop\n"
/* the last few words one at a time */
"5: addiu $8,$8,-4\n slt $1,$8,$10\n bnez $1,6f\n lbu $9,3($8)\n addu $9,$9,$29\n lb $9,0($9)\n bgez $9,3b\n nop\n b 5b\n nop\n"
"6: jr $31\n addiu $29,$29,272\n"
".end dl_scan\n.size dl_scan,.-dl_scan\n.set reorder\n.set at\n");
/* ------------------------------------------------------------------ one smoke/fire/light sprite into the sprite buffer (0x2a5b20) */
typedef struct {float x,y,z,w,h; u32 r,g,b; int k; u32 a;} SprA;
typedef struct {u16 u,v; u8 c[4]; s16 x,y,z,pad;} SprV;
extern SprV x_3dbef0[]; extern u16 x_3deef0[]; extern float x_2a4278(float); extern void x_2a4bdc(void);
__asm__(".text\n.set noreorder\n.globl e_sprite\n.type e_sprite,@function\n.ent e_sprite\ne_sprite:\n addiu $sp,$sp,-64\n sw $31,60($sp)\n swc1 $f12,16($sp)\n swc1 $f13,20($sp)\n swc1 $f14,24($sp)\n swc1 $f15,28($sp)\n swc1 $f16,32($sp)\n"
" sw $4,36($sp)\n sw $5,40($sp)\n sw $6,44($sp)\n sw $7,48($sp)\n sw $8,52($sp)\n jal sprite\n addiu $4,$sp,16\n lw $31,60($sp)\n jr $31\n addiu $sp,$sp,64\n.end e_sprite\n.size e_sprite,.-e_sprite\n.set reorder\n");
INL void edge(float*p,float*t,float s,float lim){            /* cut off at the screen edge */
  if(*p<0){*t=*p/s*-0.5f; *p=0;}
  if(!(*p<=lim)){*t=1.f-(*p-lim)*0.5f/s; *p=lim;}
}
void sprite(SprA*q){
  u8*g=gp_(); float x0=q->x-q->w,x1=q->x+q->w,y0=q->y-q->h,y1=q->y+q->h,u0=0,u1=1.f,v0=0,v1=1.f,W,H; int n=*(int*)(g-0xbb0),i,z,k=(s16)q->k; SprV*o; u16*ix; u32 c,U0,U1,V0,V1; int X0,X1,Y0,Y1;
  *(int*)(g-0xba8)=0;
  W=(float)*(int*)(g-0x2228); H=(float)*(int*)(g-0x2224);
  edge(&x0,&u0,q->w,W); edge(&x1,&u1,q->w,W); edge(&y0,&v0,q->h,H); edge(&y1,&v1,q->h,H);
  z=(int)x_2a4278(q->z); n=*(int*)(g-0xbb0);
  c=((u32)((int)(q->r&255)*k)>>8&255)|((u32)((int)(q->g&255)*k)&0xff00)|((u32)((int)(q->b&255)*k)<<8&0xff0000)|q->a<<24;
  X0=(int)x0; X1=(int)x1; Y0=(int)y0; Y1=(int)y1;
  U0=(u16)(int)(u0*32768.f+0.5f); U1=(u16)(int)(u1*32768.f+0.5f); V0=(u16)(int)(v0*32768.f+0.5f); V1=(u16)(int)(v1*32768.f+0.5f);
  o=x_3dbef0+4*n;
#define SV(i,U,V,X,Y) ((u32*)&o[i])[0]=U|V<<16; ((u32*)&o[i])[1]=c; ((u32*)&o[i])[2]=(X&0xffff)|Y<<16; o[i].z=z;
  SV(0,U0,V0,X0,Y0) SV(1,U0,V1,X0,Y1) SV(2,U1,V1,X1,Y1) SV(3,U1,V0,X1,Y0)
  ix=x_3deef0+6*n; i=4*n;
  ((u32*)ix)[0]=i|(i+1)<<16; ((u32*)ix)[1]=(i+2)|(i+3)<<16; ((u32*)ix)[2]=i|(i+2)<<16;
  *(int*)(g-0xbb0)=n+1;
  if(n+1>=0x60) x_2a4bdc();
}
/* ------------------------------------------------------------------ two small queries that are asked hundreds of times per frame */
extern u8 x_3da4b0[]; extern int x_10cb38(void*);
void*find_veh(void){ u8*p=*(u8**)(x_3da4b0+gp_()[0x1e78]*352); if(!p||!*(void**)(p+0x480)||!x_10cb38(p)) return 0; return *(void**)(p+0x480); }
void*get_key(u8*o){ void*a=*(void**)(o+0x14); if(*(u32*)(*(u8**)(o+0x18)+8)&0x8000) a=*(void**)(o+0x1c); return a; }
