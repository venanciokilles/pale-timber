#extension GL_EXT_ray_query : require
#extension GL_EXT_buffer_reference : require
#extension GL_EXT_buffer_reference2 : require
#extension GL_EXT_scalar_block_layout : require
#extension GL_EXT_shader_explicit_arithmetic_types_int64 : require
#extension GL_EXT_shader_image_load_formatted : require
#extension GL_EXT_nonuniform_qualifier : require
struct Geom{uint64_t v,i,pv,rv;uint mat,flags;};
struct Mat{int alb,nrm;uint flags;float rough,scale;};
struct Inst{uint geom,flags;float prev[12];};
struct Light{vec3 p;float r;vec3 c;float pad;};
struct Vtx{vec3 p;uint n;uint uv;uint c;};
layout(buffer_reference,scalar) readonly buffer Geoms{Geom g[];};
layout(buffer_reference,scalar) readonly buffer Mats{Mat m[];};
layout(buffer_reference,scalar) readonly buffer Insts{Inst i[];};
layout(buffer_reference,scalar) readonly buffer Lights{Light l[];};
layout(buffer_reference,scalar) readonly buffer Canopy{vec3 c[];};
layout(buffer_reference,scalar) readonly buffer Splats{vec4 s[];};
layout(buffer_reference,scalar) readonly buffer VB{Vtx v[];};
layout(buffer_reference,scalar) readonly buffer IB{uint i[];};
layout(buffer_reference,scalar) readonly buffer Frame{
 vec3 pos;float tanF;vec3 right;float aspect;vec3 up;float time;vec3 fwd;uint frame;
 vec3 ppos;float ptan;vec3 pright;float dt;vec3 pup;float exposure;vec3 pfwd;float fog;
 vec2 jit,pjit;ivec2 rres,ores;
 vec3 flPos;float flPow;vec3 flDir;float flCos;vec3 moonDir;float moonPow;vec3 moonCol;float amb;
 uint64_t geoms,insts,mats,lights,splats;uint nLights,nSplats;
 float fear,statik,burn,fade,blood,bars,desat,weave;int ground,sky;float uiA;uint reset;float projector;float dof;uint64_t canopy;
 vec4 water;float rain,wetG,breath,pulse;vec3 wind;float lens;ivec2 prres; // lago (centro, raio), chuva, chão molhado, vapor da boca, batimento, vento, gotas na lente
};
layout(push_constant,scalar) uniform PC{Frame F;ivec4 a;ivec4 b;};
layout(set=0,binding=0) uniform accelerationStructureEXT tlas[2]; // 0 câmera e lanterna, 1 luz indireta
layout(set=0,binding=1) uniform image2D img[24];
layout(set=0,binding=2) uniform sampler2D tex[];
layout(set=0,binding=3) uniform sampler2D simg[24];
const int DIRECT=0,IRR=1,ALB=2,ND0=3,MOT=5,VOL=6,IH0=7,AT0=9,AT1=10,VH0=11,TA0=13,BLOOM=15,FINAL=16,UI=17,HDR=18;
const float PI=3.14159265;
uint seed;
uint pcg(inout uint s){s=s*747796405u+2891336453u;uint w=((s>>((s>>28u)+4u))^s)*277803737u;return (w>>22u)^w;}
float rnd(){return float(pcg(seed)>>8)*(1./16777216.);}
vec2 rnd2(){return vec2(rnd(),rnd());}
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
vec3 octd(vec2 e){vec3 n=vec3(e,1.-abs(e.x)-abs(e.y));if(n.z<0.)n.xy=(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.);return normalize(n);}
vec2 octe(vec3 n){n/=abs(n.x)+abs(n.y)+abs(n.z);return n.z>=0.?n.xy:(1.-abs(n.yx))*vec2(n.x>=0.?1.:-1.,n.y>=0.?1.:-1.);}
mat3 basis(vec3 n){float s=n.z>=0.?1.:-1.;float a=-1./(s+n.z),b=n.x*n.y*a;return mat3(vec3(1.+s*n.x*n.x*a,s*b,-s*n.x),vec3(b,s+n.y*n.y*a,-n.y),n);}
float h31(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
float vnA(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z);}
// o mesmo tipo de ruído, lido de uma textura pronta (uma leitura no lugar de oito contas); vnA só onde o desenho precisa bater com o do jogo
float vn(vec3 p){vec3 i=floor(p),f=p-i;f=f*f*(3.-2.*f);vec2 g=textureLod(tex[F.sky+1],(mod(i.xy+vec2(37,17)*i.z,256.)+f.xy+.5)*(1./256.),0.).rg;return mix(g.x,g.y,f.z);}
float fbm(vec3 p){return vn(p)*.5+vn(p*2.03+7.)*.28+vn(p*4.1+3.)*.15+vn(p*8.3)*.07;}
vec3 camDir(vec2 uv){vec2 n=uv*2.-1.;return normalize(F.fwd+F.right*n.x*F.tanF*F.aspect-F.up*n.y*F.tanF);}
vec2 prevUV(vec3 p,out float z){vec3 d=p-F.ppos;z=dot(d,F.pfwd);return vec2(dot(d,F.pright)/(z*F.ptan*F.aspect),-dot(d,F.pup)/(z*F.ptan))*.5+.5;}
