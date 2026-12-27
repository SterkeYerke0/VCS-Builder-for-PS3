// mkdelta TARGET OUT SRC... : copy/insert script against several sources laid end to end. ops: kind 0 copy {len, source position}, 2 literal, 3 zeros
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <vector>
#include <string>
using namespace std; typedef uint8_t u8; typedef uint32_t u32; typedef uint64_t u64;
static void rd(const char*n,vector<u8>&v){ FILE*f=fopen(n,"rb"); if(!f){fprintf(stderr,"%s?\n",n);exit(2);} fseek(f,0,2); long z=ftell(f); rewind(f); size_t o=v.size(); v.resize(o+z); if(fread(v.data()+o,1,z,f)!=(size_t)z) exit(2); fclose(f); }
static inline u64 hs(const u8*p){ u64 a; u32 b; memcpy(&a,p,8); memcpy(&b,p+8,4); u64 h=a*0x9E3779B97F4A7C15ull; h=(h^(h>>29)^b)*0xBF58476D1CE4E5B9ull; return h^(h>>32); }
int main(int c,char**v){
  vector<u8> N,S; rd(v[1],N); size_t first=0; for(int i=3;i<c;i++){ rd(v[i],S); if(i==3) first=S.size(); }
  int B=24; while((1ull<<B)<S.size()/2&&B<28) B++; const u64 M=(1ull<<B)-1; vector<u32> T(1ull<<B,0),T2(1ull<<B,0); // +1
  auto flat=[&](const u8*p){ u32 a,b,d; memcpy(&a,p,4); memcpy(&b,p+4,4); memcpy(&d,p+8,4); return a==b&&b==d; };
  for(size_t i=0;i+12<=S.size();i+=(i<first?4:2)){ if(flat(&S[i])) continue; u64 h=hs(&S[i])&M; if(!T[h]) T[h]=i+1; else T2[h]=i+1; }
  string o=v[2]; FILE*fo=fopen(o.c_str(),"wb"),*fl=fopen((o+".lit").c_str(),"wb"); size_t p=0,ls=0,nop=0,lit=0; long long diag=0; vector<size_t> hist;
  auto out=[&](u8 k,u32 l,u32 a){ fwrite(&k,1,1,fo); fwrite(&l,4,1,fo); fwrite(&a,4,1,fo); nop++; };
  auto flush=[&](size_t e){ if(e>ls){ out(2,e-ls,ls); fwrite(&N[ls],1,e-ls,fl); lit+=e-ls; } };
  auto len=[&](size_t s,size_t q){ size_t l=0,m=min(S.size()-s,N.size()-q); while(l<m&&S[s+l]==N[q+l]) l++; return l; };
  while(p<N.size()){
    size_t best=0,src=0;
    if(N[p]==0){ size_t l=0; while(p+l<N.size()&&!N[p+l]) l++; if(l>=16){ flush(p); out(3,l,0); p+=l; ls=p; continue; } }
    { long long s=(long long)p+diag; if(s>=0&&(size_t)s<S.size()){ size_t l=len(s,p); if(l>=8||(l>=4&&p-ls<=8&&l>=p-ls)) best=l+4,src=s; } }
    if(p+12<=N.size()&&!flat(&N[p])) for(auto*t:{&T,&T2}){ u32 k=(*t)[hs(&N[p])&M]; if(k){ size_t l=len(k-1,p); if(l>=12&&l>best){ best=l; src=k-1; } } }
    if(best){ size_t l=len(src,p),b=0; while(p-b>ls&&src-b>0&&S[src-b-1]==N[p-b-1]) b++; p-=b; src-=b; l+=b; flush(p); out(0,l,src); diag=(long long)src-(long long)p; p+=l; ls=p; }
    else p++;
  }
  flush(N.size()); fclose(fo); fclose(fl); printf("%zu ops, literal %.1f KB of %zu KB\n",nop,lit/1024.,N.size()>>10);
}
