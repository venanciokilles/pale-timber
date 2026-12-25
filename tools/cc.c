#include <stdint.h>
static uint32_t f(uint32_t*p,uint32_t x){while(p[x]!=x){p[x]=p[p[x]];x=p[x];}return x;}
void cc(uint32_t*p,uint32_t nv,const uint32_t*idx,uint64_t nt){for(uint32_t i=0;i<nv;i++)p[i]=i;for(uint64_t t=0;t<nt;t++){uint32_t a=f(p,idx[3*t]),b=f(p,idx[3*t+1]),c=f(p,idx[3*t+2]);uint32_t m=a<b?a:b;m=m<c?m:c;p[a]=p[b]=p[c]=m;}for(uint32_t i=0;i<nv;i++)p[i]=f(p,i);}
