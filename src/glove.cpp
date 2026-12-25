// punho de luva fechado na lanterna: soma suave de cápsulas virada em malha (surface nets)
#include "build.hpp"
#include <glm/gtc/packing.hpp>
#include <unordered_map>
static float cap(vec3 p,vec3 a,vec3 b,float r0,float r1){vec3 d=b-a;float t=clamp(dot(p-a,d)/dot(d,d),0.f,1.f);return length(p-a-d*t)-mix(r0,r1,t);}
static float smn(float a,float b,float k){float h=max(k-fabsf(a-b),0.f)/k;return min(a,b)-h*h*k*.25f;}
static float sdf(vec3 p){auto W=[](float deg,float R,float z){float t=radians(deg);return vec3(-cos(t)*R,-sin(t)*R,z);};float f=1e9;
 for(int i=0;i<4;i++){float z=-.026f-.0205f*i,r=(i==3?.0082f:.0093f),k=i==0?-.002f:i==3?.003f:0;vec3 a=W(8,.037f,z+k),b=W(72,.0315f,z),c=W(150,.0275f,z-.001f),d=W(228-(i==3?22:0),.0262f,z-.002f);float g=min(cap(p,a,b,r+.0014f,r+.0004f),min(cap(p,b,c,r+.0006f,r),cap(p,c,d,r,r*.90f)));f=smn(f,g,.0035f);}
 vec3 q=p-vec3(-.032f,.006f,-.060f);vec3 e=abs(q)-vec3(.0035f,.021f,.032f);float palm=length(max(e,0.f))+min(max(e.x,max(e.y,e.z)),0.f)-.0115f;f=smn(f,palm,.010f);
 float th=min(cap(p,{-.030f,.024f,-.088f},{-.017f,.0325f,-.056f},.0125f,.0108f),cap(p,{-.017f,.0325f,-.056f},{-.002f,.0300f,-.020f},.0106f,.0088f));f=smn(f,th,.009f);
 f=smn(f,cap(p,{-.031f,.004f,-.088f},{-.040f,-.008f,-.135f},.0235f,.0225f),.016f);
 // punho da manga com elástico
 f=smn(f,cap(p,{-.040f,-.008f,-.134f},{-.045f,-.016f,-.175f},.0285f,.031f)+.0008f*sin(p.z*900),.004f);
 // dobras do tecido
 f+=.00055f*sin(p.x*410+sin(p.z*260)*1.7f)*sin(p.y*330+p.z*190)+.0011f*(vnoise(vec2(p.x+p.y,p.z)*160.f)-.5f);return f;}
void makeGlove(MB&m){const float h=.0021f;const vec3 lo(-.086f,-.056f,-.200f);const ivec3 N(66,54,100);std::vector<float> S((size_t)N.x*N.y*N.z);auto id=[&](int x,int y,int z){return (size_t)(z*N.y+y)*N.x+x;};
 for(int z=0;z<N.z;z++)for(int y=0;y<N.y;y++)for(int x=0;x<N.x;x++)S[id(x,y,z)]=sdf(lo+vec3(x,y,z)*h);std::vector<int> V(S.size(),-1);
 for(int z=0;z<N.z-1;z++)for(int y=0;y<N.y-1;y++)for(int x=0;x<N.x-1;x++){vec3 s(0);int n=0;for(int a=0;a<8;a++)for(int k=0;k<3;k++){if(a>>k&1)continue;int b=a|1<<k;auto g=[&](int c){return S[id(x+(c&1),y+(c>>1&1),z+(c>>2&1))];};float u=g(a),v=g(b);if((u<0)==(v<0))continue;vec3 A(a&1,a>>1&1,a>>2&1);A[k]+=u/(u-v);s+=A;n++;}if(!n)continue;
  vec3 p=lo+(vec3(x,y,z)+s/float(n))*h;const float e=.0009f;vec3 g=normalize(vec3(sdf(p+vec3(e,0,0))-sdf(p-vec3(e,0,0)),sdf(p+vec3(0,e,0))-sdf(p-vec3(0,e,0)),sdf(p+vec3(0,0,e))-sdf(p-vec3(0,0,e))));V[id(x,y,z)]=m.v.size();bool cuff=p.z<-.137f;MB t;t.quad(vec3(0),vec3(0,0,1),vec3(1,0,1),vec3(1,0,0),0,0);Vtx o=t.v[0];o.p=p;vec3 a=abs(g);float l=a.x+a.y+a.z;vec2 q=vec2(g.x,g.y)/l;if(g.z<0)q=(1.f-abs(vec2(q.y,q.x)))*vec2(q.x>=0?1:-1,q.y>=0?1:-1);o.n=packSnorm2x16(q);vec3 c=cuff?vec3(.10f,.115f,.10f):vec3(.075f,.062f,.050f);o.c=packUnorm4x8(vec4(c,0));m.v.push_back(o);}
 for(int z=1;z<N.z-1;z++)for(int y=1;y<N.y-1;y++)for(int x=1;x<N.x-1;x++){float s=S[id(x,y,z)];for(int k=0;k<3;k++){ivec3 d(k==0,k==1,k==2);float t=S[id(x+d.x,y+d.y,z+d.z)];if((s<0)==(t<0))continue;ivec3 u(k==1,k==2,k==0),w(k==2,k==0,k==1);int a=V[id(x,y,z)],b=V[id(x-u.x,y-u.y,z-u.z)],c=V[id(x-u.x-w.x,y-u.y-w.y,z-u.z-w.z)],e=V[id(x-w.x,y-w.y,z-w.z)];if(a<0||b<0||c<0||e<0)continue;std::initializer_list<uint32_t> A{(uint32_t)a,(uint32_t)b,(uint32_t)c,(uint32_t)a,(uint32_t)c,(uint32_t)e},B{(uint32_t)a,(uint32_t)c,(uint32_t)b,(uint32_t)a,(uint32_t)e,(uint32_t)c};m.i.insert(m.i.end(),s<0?A:B);}}}
