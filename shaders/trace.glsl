#include "common.glsl"
layout(local_size_x=8,local_size_y=8) in;
const uint BF=1u,MF=1u; // rebote e lua tratam folhagem como sólida
struct Hit{float t;uint inst,prim,gi;vec2 bc;mat4x3 o2w,w2o;bool ok;};
struct Surf{vec3 p,n,g,alb;float rough,f0,ao,trans,wet;vec3 emi;uint type;bool fol;};
vec2 huv(uint u){return unpackHalf2x16(u);}
bool alphaOk(uint gi,uint prim,vec2 bc,float lod){
 Geom g=Geoms(F.geoms).g[gi];Mat m=Mats(F.mats).m[g.mat];IB I=IB(g.i);VB V=VB(g.v);uint a0=I.i[prim*3],b0=I.i[prim*3+1],c0=I.i[prim*3+2];
 vec2 uv=huv(V.v[a0].uv)*(1.-bc.x-bc.y)+huv(V.v[b0].uv)*bc.x+huv(V.v[c0].uv)*bc.y;return textureLod(tex[nonuniformEXT(m.alb)],uv,lod).a>.42;}
Hit trace(vec3 o,vec3 d,float tmin,float tmax,uint mask){
 rayQueryEXT q;if(mask==9u)rayQueryInitializeEXT(q,tlas[1],BF,mask,o,tmin,d,tmax);else rayQueryInitializeEXT(q,tlas[0],0u,mask,o,tmin,d,tmax);
 while(rayQueryProceedEXT(q)) if(rayQueryGetIntersectionTypeEXT(q,false)==gl_RayQueryCandidateIntersectionTriangleEXT)
  if(alphaOk(Insts(F.insts).i[rayQueryGetIntersectionInstanceCustomIndexEXT(q,false)].geom+rayQueryGetIntersectionGeometryIndexEXT(q,false),rayQueryGetIntersectionPrimitiveIndexEXT(q,false),rayQueryGetIntersectionBarycentricsEXT(q,false),1.)) rayQueryConfirmIntersectionEXT(q);
 Hit h;h.ok=rayQueryGetIntersectionTypeEXT(q,true)!=0;if(!h.ok){h.t=tmax;return h;}
 h.t=rayQueryGetIntersectionTEXT(q,true);h.inst=rayQueryGetIntersectionInstanceCustomIndexEXT(q,true);h.prim=rayQueryGetIntersectionPrimitiveIndexEXT(q,true);h.bc=rayQueryGetIntersectionBarycentricsEXT(q,true);
 h.gi=Insts(F.insts).i[h.inst].geom+rayQueryGetIntersectionGeometryIndexEXT(q,true);h.o2w=rayQueryGetIntersectionObjectToWorldEXT(q,true);h.w2o=rayQueryGetIntersectionWorldToObjectEXT(q,true);return h;}
float eps=.002; // árvores têm malha leve na luz indireta: afasta o começo do raio
float vism(vec3 o,vec3 d,float tmax,uint mk);
// sombra difusa de lampião: árvores leves, folhas com recorte
float visl(vec3 o,vec3 d,float tmax);
float vis(vec3 o,vec3 d,float tmax){return vism(o,d,tmax,7u);}
float vism(vec3 o,vec3 d,float tmax,uint mk){
 rayQueryEXT q;if(mk==9u)rayQueryInitializeEXT(q,tlas[1],gl_RayFlagsTerminateOnFirstHitEXT|MF,mk,o,eps,d,tmax);else rayQueryInitializeEXT(q,tlas[0],gl_RayFlagsTerminateOnFirstHitEXT,mk,o,.002,d,tmax);
 while(rayQueryProceedEXT(q)) if(rayQueryGetIntersectionTypeEXT(q,false)==gl_RayQueryCandidateIntersectionTriangleEXT)
  if(alphaOk(Insts(F.insts).i[rayQueryGetIntersectionInstanceCustomIndexEXT(q,false)].geom+rayQueryGetIntersectionGeometryIndexEXT(q,false),rayQueryGetIntersectionPrimitiveIndexEXT(q,false),rayQueryGetIntersectionBarycentricsEXT(q,false),2.)) rayQueryConfirmIntersectionEXT(q);
 return rayQueryGetIntersectionTypeEXT(q,true)==0?1.:0.;}
float visl(vec3 o,vec3 d,float tmax){
 rayQueryEXT q;rayQueryInitializeEXT(q,tlas[1],gl_RayFlagsTerminateOnFirstHitEXT,9u,o,eps,d,tmax);
 while(rayQueryProceedEXT(q)) if(rayQueryGetIntersectionTypeEXT(q,false)==gl_RayQueryCandidateIntersectionTriangleEXT)
  if(alphaOk(Insts(F.insts).i[rayQueryGetIntersectionInstanceCustomIndexEXT(q,false)].geom+rayQueryGetIntersectionGeometryIndexEXT(q,false),rayQueryGetIntersectionPrimitiveIndexEXT(q,false),rayQueryGetIntersectionBarycentricsEXT(q,false),2.)) rayQueryConfirmIntersectionEXT(q);
 return rayQueryGetIntersectionTypeEXT(q,true)==0?1.:0.;}
// Copas na luz indireta: densidade média das agulhas por m², atravessada pelo raio (0 = tapado, 1 = livre)
#ifndef CANK
#define CANK .75
#endif
float canTr(vec3 o,vec3 d,float tmax){if(d.y<.03)tmax=min(tmax,14.);float t1=min(tmax,24./max(d.y,.05)),tau=0.;const int N=6;float j=rnd();
 for(int i=0;i<N;i++){float t=(float(i)+j)/float(N)*t1;vec3 p=o+d*t;ivec2 c=ivec2(p.xz+352.);if(any(lessThan(c,ivec2(0)))||any(greaterThan(c,ivec2(703))))continue;vec3 k=Canopy(F.canopy).c[c.y*704+c.x];if(k.x<=0.||p.y<k.y||p.y>k.z)continue;uvec3 z=uvec3(ivec3(floor(p*2.2))+4096);uint hs=z.x*73856093u^z.y*19349663u^z.z*83492791u;tau+=k.x*2.*float(pcg(hs)>>8)*(1./16777216.);}
 return exp(-tau*t1/float(N)*CANK);}
// solo: 4 camadas (agulhas, folhas, lama, trilha) misturadas por altura, com relevo por paralaxe
#include "ground.glsl"
#include "light.glsl"
void groundShade(inout Surf s,vec3 p,vec3 rd,vec4 w,float t,bool full,bool disp){
 vec2 uv=p.xz*.42;float lod=max(0.,log2(t*F.tanF*2./float(F.rres.y)*2048.*.42));{float w0=t*F.tanF*2./float(F.rres.y)*.5;vec2 h=normalize(rd.xz+1e-5);gdx=vec2(-h.y,h.x)*w0*.42;gdy=h*w0*.42/max(abs(dot(rd,s.n)),.06);if(!full){gdx*=8.;gdy*=4.;}}
 vec4 W=gW(p.xz,w);
 int l0=0;for(int i=1;i<4;i++)if(W[i]>W[l0])l0=i;
 if(full&&!disp&&t<11.){ // paralaxe com refinamento
  vec3 v=-rd;float amp=.050*smoothstep(11.,5.,t);vec2 dir=v.xz/max(v.y,.22)*amp*.42;float n=t<4.?18.:10.;float h=1.;vec2 u=uv;float ph=1.,pd=0.;vec2 st=dir/n;float d=1.;
  u+=dir*.5;for(float i=0.;i<n;i++){float a=gA(l0,u,lod+.5).a;if(a>=d){float k=(d+1./n-pd-0.);float x=(a-d)/max(a-d+(ph-pd),1e-3);u+=st*x;break;}pd=a;ph=d;d-=1./n;u-=st;}uv=u;}
 vec4 c=vec4(0);vec3 nr=vec3(0);float ws=0.,hm=0.;vec4 A[4];float H[4];
 for(int i=0;i<4;i++){if(W[i]>.02){A[i]=gB(i,uv);H[i]=A[i].a*.6+W[i];hm=max(hm,H[i]);}else H[i]=-1.;}
 for(int i=0;i<4;i++){float k=max(H[i]-hm+.18,0.);if(k<=0.)continue;int m=F.ground+i;vec4 n4=gT(Mats(F.mats).m[m].nrm,uv);c+=A[i]*k;nr+=n4.xyz*k;ws+=k;}
 c/=ws;nr/=ws;s.alb=c.rgb*c.rgb*.0+c.rgb;s.rough=nr.z;vec2 nn=nr.xy*2.-1.;s.ao=mix(.30,1.,smoothstep(.05,.6,c.a));
 float macro=mix(.62,1.18,fbm(vec3(p.xz*.09,9.)));s.alb*=macro;s.alb=mix(vec3(lum(s.alb)),s.alb,.72)*vec3(.98,.92,.82);s.alb=mix(s.alb,s.alb*vec3(.55,.75,.38),smoothstep(.55,.75,fbm(vec3(p.xz*.8,1.)))*w.b*.8);
 {float bu=burnt(p.xz);s.alb=mix(s.alb,vec3(lum(s.alb))*mix(vec3(.30),vec3(1.5,1.45,1.4),smoothstep(.45,.7,fbm(vec3(p.xz*1.7,2.)))),bu*.88);}
 s.wet=clamp(w.g*1.2+smoothstep(.52,.72,fbm(vec3(p.xz*.23,5.)))*.65,0.,1.);
 mat3 B=basis(s.n);vec3 T=normalize(vec3(1,0,0)-s.n*s.n.x),Bt=cross(T,s.n);s.n=normalize(s.n+(T*nn.x+Bt*-nn.y)*1.25);
 float blo=0.;for(uint i=0;i<F.nSplats;i++){vec4 q=Splats(F.splats).s[i];float d=length(p-q.xyz);if(d<q.w*1.6)blo=max(blo,smoothstep(q.w*1.35,q.w*.55,d+(vn(p*26.)-.5)*q.w*.9));}
 if(blo>0.){s.alb=mix(s.alb,vec3(.055,.0025,.0018),blo*.94);s.wet=max(s.wet,blo);s.rough=mix(s.rough,.12,blo);}
 s.wet=max(s.wet,F.wetG*.75);s.alb*=mix(1.,.55,s.wet);s.rough=mix(s.rough,.22+.25*nr.z,s.wet*.8);s.f0=mix(.03,.045,s.wet);
 float pk=pud(p.xz,w,s.g.y,c.a);s.alb*=mix(1.,.72,smoothstep(0.,.2,pk));if(pk>0.){s.n=normalize(mix(s.n,waterN(p.xz,.012+.03*length(F.wind)),smoothstep(.15,.8,pk)));s.alb*=mix(1.,.42,pk);s.alb=mix(s.alb,s.alb*vec3(1.05,.86,.62),pk);s.rough=mix(s.rough,.03,smoothstep(.2,.8,pk));s.ao=mix(s.ao,1.,pk);if(pk>.55)s.type=15u;}}
void procShade(inout Surf s,uint ty,vec3 o,vec4 c,float t,uint fl){
 s.alb=c.rgb*c.rgb*0.+c.rgb;s.wet=c.a;float d=smoothstep(14.,3.,t);vec3 e=vec3(.0012,0,0);float n0,k=0.;vec3 q;
 #define BUMP(fn,amp) {vec3 P_=o;float h0=fn(P_);vec3 g=vec3(fn(P_+e.xyy)-h0,fn(P_+e.yxy)-h0,fn(P_+e.yyx)-h0)/e.x;s.n=normalize(s.n-(g-s.n*dot(g,s.n))*amp*d);k=h0;}
 #define SK(p) (vn((p)*vec3(150,46,150))*.6+vn((p)*vec3(420,190,420))*.4)
 #define FL(p) (vn((p)*170.)*.55+vn((p)*430.)*.45)
 #define CL(p) (.5+.25*sin((p).y*2600.)*sin(((p).x+(p).z)*2600.)+vn((p)*300.)*.4)
 #define FU(p) (vn((p)*vec3(520,520,90))*.7+vn((p)*vec3(1100,1100,160))*.3)
 #define WD(p) (vn((p)*vec3(190,24,190))*.7+vn((p)*vec3(520,60,520))*.3)
 #define GO(p) (vn((p)*110.)*.6+vn((p)*260.)*.4)
 if(ty==1u){vec3 n0=s.n;float raw=smoothstep(1.8,3.0,c.r/(c.g+.002)),px=t*F.tanF*2./float(F.rres.y)*.5;mat3 B=basis(n0);vec4 al;vec3 nn;float ro;photoTri(2,o,n0,B[0]*px,B[1]*px,4.6,al,nn,ro);float near_=smoothstep(9.,2.,t);
  #define MF(p) (vn((p)*vec3(330,20,330))*.62+vn((p)*vec3(980,64,980))*.38)
  #define VE(p) smoothstep(.10,.0,abs(vn((p)*vec3(27,15,27)+vn((p)*46.)*.9)-.5))
  s.n=normalize(n0+(nn-n0)*mix(.30,.12,raw));float f=0.,ve=0.;
  if(raw>.02){vec3 sv=s.n;BUMP(MF,.0021);s.n=normalize(mix(sv,s.n,raw));f=k;}else f=MF(o);
  if(raw<.98){vec3 sv=s.n;BUMP(FL,.0010);BUMP(VE,.0016);ve=k;s.n=normalize(mix(s.n,sv,raw));}
  vec3 mu=c.rgb*(.42+1.15*f);mu=mix(mu,vec3(.150,.090,.066),smoothstep(.70,.88,vn(o*vec3(430,13,430)))*.62);mu=mix(mu,vec3(.022,.0018,.0018),smoothstep(.36,.18,f)*.75);
  vec3 sk=c.rgb*(.62+2.1*lum(al.rgb))*(.82+.36*vn(o*620.));sk=mix(sk,sk*vec3(.46,.40,.62),ve*.72);sk=mix(sk,vec3(.12,.012,.010),smoothstep(.60,.78,fbm(o*vec3(34,9,34)+4.))*.62);
  s.alb=mix(sk,mu,raw);float bl=smoothstep(.57,.70,fbm(o*vec3(21,4.5,21)+9.));s.alb=mix(s.alb,vec3(.040,.0022,.0018),bl*.72);s.ao=mix(.35,1.,smoothstep(.05,.55,mix(al.a,f,raw)));
  s.rough=mix(mix(.52,.27,c.a),.20+.16*f,raw);s.rough=mix(s.rough,.13,bl*.8);s.wet=max(c.a,raw*.8);s.f0=.045;}
 else if(ty==2u&&c.a>.2&&c.a<.24){BUMP(FU,.0060);s.alb*=.10+.75*k;s.rough=.38+.2*k;s.f0=.05;s.ao=.25+.75*k;}
 else if(ty==2u){vec3 n0=s.n;float px=t*F.tanF*2./float(F.rres.y)*.5;mat3 B=basis(n0);vec4 al;vec3 nn;float ro;photoTri(2,o,n0,B[0]*px,B[1]*px,3.4,al,nn,ro);s.n=normalize(n0+(nn-n0)*.34);BUMP(FL,.0011);float L=lum(al.rgb);float mt=fbm(o*13.);
  s.alb*=mix(1.,.45+5.*L,.7)*(.80+.3*k)*.62;s.alb=mix(s.alb,s.alb*vec3(.62,.50,.62),smoothstep(.45,.75,mt)*.7);s.alb=mix(s.alb,al.rgb*.6,smoothstep(.55,.8,fbm(o*5.+al.a*1.2))*.75);s.ao=mix(.45,1.,al.a);s.rough=mix(.60,.24,s.wet)+k*.12;s.f0=.035;}
 else if(ty==3u){vec3 n0=s.n;float px=t*F.tanF*2./float(F.rres.y)*.5;mat3 B=basis(n0);vec4 al;vec3 nn;float ro;photoTri(2,o,n0,B[0]*px,B[1]*px,1.7,al,nn,ro);vec4 a2;vec3 n2;float r2;photoTri(4,o.yzx*vec3(1,1,1)+5.1,n0.yzx,B[0].yzx*px,B[1].yzx*px,4.2,a2,n2,r2);
  s.n=normalize(n0+(nn-n0)*.45+(n2.zxy-n0)*.22);BUMP(CL,.0011);float L=lum(al.rgb),cr=smoothstep(.05,.5,a2.a);s.alb*=(.30+4.2*L)*mix(.78,1.05,cr)*(.75+.45*k);float dirt=smoothstep(.40,.70,fbm(o*4.3)+(al.a-.5)*.45);s.alb=mix(s.alb,al.rgb*.75,dirt*.8);s.ao=mix(.35,1.,min(cr,al.a*.6+.5));s.rough=.93-s.wet*.55;}
 else if(ty==4u){BUMP(FL,.0011);s.rough=mix(.62,.32,s.wet);s.alb*=.8+.4*k;}
 else if(ty==5u){BUMP(GO,.0062);s.alb*=(.35+.9*k)*vec3(.30,.13,.11);s.ao=.35+.65*k;s.rough=.10+.16*k;s.f0=.05;s.wet=1.;}
 else if(ty==6u){BUMP(FU,.0036);s.alb*=mix(1.,.45+1.1*k,d);s.rough=mix(.95,.35,s.wet);}
 else if(ty==7u){float r=smoothstep(.42,.62,fbm(o*9.)+vn(o*60.)*.12);BUMP(FL,.0016);s.alb=mix(s.alb*.7,vec3(.105,.038,.016)*(.6+.8*k),r);s.rough=mix(.38,.93,r);s.f0=mix(.45,.03,r);}
 else if(ty==8u){BUMP(WD,.0038);s.alb*=.45+1.*k;s.rough=.86;s.alb=mix(s.alb,vec3(.03,.045,.015),smoothstep(.55,.7,fbm(o*4.))*.6);}
 else if(ty==9u){BUMP(CL,.0013);s.rough=.9;s.trans=.35;}
 else if(ty==10u){s.emi=c.rgb*(c.g<.2?14.:26.);s.alb=vec3(0);}
 else if(ty==13u){vec3 n0=s.n;float px=t*F.tanF*2./float(F.rres.y)*.5;mat3 B=basis(n0);vec4 al;vec3 nn;float ro;photoTri(2,o,n0,B[0]*px,B[1]*px,1.3,al,nn,ro);s.n=normalize(n0+(nn-n0)*.7);BUMP(FL,.002);s.alb*=(.45+4.5*lum(al.rgb))*(.7+.5*k);s.alb=mix(s.alb,vec3(.035,.05,.018),smoothstep(.5,.7,fbm(o*3.))*.7);s.ao=mix(.4,1.,al.a);s.rough=.92;}
 else if(ty==14u){vec3 w=vec3(vn(vec3(o.xz*3.1,F.time*.35))-.5,0,vn(vec3(o.zx*3.7+9.,F.time*.31))-.5);s.n=waterN(o.xz,.030+.05*length(F.wind));float sc=smoothstep(.57,.68,fbm(vec3(o.xz*.7,3.)));s.alb=mix(vec3(.006,.007,.005),vec3(.03,.045,.012),sc);s.rough=mix(.04,.6,sc);s.f0=.03;}
 else if(ty==11u){s.rough=.05;s.f0=.05;s.alb=mix(vec3(.010,.007,.005),vec3(.05,.012,.008),smoothstep(.45,.7,vn(o*260.))*.6);}
 else {s.rough=.85;s.alb*=.8+.4*vn(o*240.);}
}
Surf shade(Hit h,vec3 ro,vec3 rd,bool full){
 Surf s;s.p=ro+rd*h.t;Geom g=Geoms(F.geoms).g[h.gi];Mat m=Mats(F.mats).m[g.mat];IB I=IB(g.i);VB V=VB(g.v);Vtx a=V.v[I.i[h.prim*3]],b=V.v[I.i[h.prim*3+1]],c=V.v[I.i[h.prim*3+2]];vec3 w=vec3(1.-h.bc.x-h.bc.y,h.bc);
 vec3 lp=a.p*w.x+b.p*w.y+c.p*w.z;vec3 e1=b.p-a.p,e2=c.p-a.p;vec3 gn=cross(e1,e2);vec3 ln=octd(unpackSnorm2x16(a.n))*w.x+octd(unpackSnorm2x16(b.n))*w.y+octd(unpackSnorm2x16(c.n))*w.z;
 mat3 nm=transpose(mat3(h.w2o));s.g=normalize(nm*gn);s.n=normalize(nm*ln);if(any(isnan(s.n)))s.n=s.g;if(dot(s.g,rd)>0.)s.g=-s.g;s.fol=(m.flags&2u)!=0u;if(dot(s.n,s.g)<0.)s.n=-s.n;
 s.rough=m.rough;s.f0=.04;s.ao=1.;s.trans=0.;s.emi=vec3(0);s.wet=0.;s.type=m.flags>>8;vec4 vc=unpackUnorm4x8(a.c)*w.x+unpackUnorm4x8(b.c)*w.y+unpackUnorm4x8(c.c)*w.z;
 if((g.flags&1u)!=0u){
#ifndef NOGROUND
groundShade(s,s.p,rd,vc,h.t,full,(g.flags&4u)!=0u);
#else
s.alb=vec3(.1);
#endif
return s;}
 if((m.flags&4u)!=0u){vec3 n=normalize(mat3(h.w2o)*s.n);vec3 wn=s.n;s.n=n;if(g.rv!=0ul){VB Q=VB(g.rv);lp=Q.v[I.i[h.prim*3]].p*w.x+Q.v[I.i[h.prim*3+1]].p*w.y+Q.v[I.i[h.prim*3+2]].p*w.z;}bool gx=s.type==8u&&a.uv==1u,gz=s.type==8u&&a.uv==2u;if(s.type==8u&&a.uv!=0u)lp+=vec3(fract(float(a.c&0xffffffu)*.00137))*3.;if(gx){lp=lp.yxz;s.n=s.n.yxz;}else if(gz){lp=lp.xzy;s.n=s.n.xzy;}
  
#ifndef NOPROC
procShade(s,s.type,lp,vc,full?h.t:99.,g.flags);
#else
s.alb=vec3(.1);
#endif
if(gx)s.n=s.n.yxz;else if(gz)s.n=s.n.xzy;if(s.type==14u)s.n=wn;s.n=normalize(nm*s.n);if(dot(s.n,rd)>.0)s.n=normalize(s.n-rd*dot(s.n,rd)*1.02);return s;}
 if((m.flags&128u)!=0u){vec3 on=normalize(ln);float w0=h.t*F.tanF*2./float(F.rres.y)*(full?.5:6.);vec3 mj=rd-s.g*dot(rd,s.g);float ml=length(mj);mj=ml>1e-3?mj/ml:basis(s.g)[0];vec3 mn=cross(s.g,mj)*w0;mj*=w0/max(abs(dot(rd,s.g)),.08);vec4 al;vec3 nn;float ro;barkTri(lp,on,mat3(h.w2o)*mj,mat3(h.w2o)*mn,1.,al,nn,ro);vec3 q=normalize(nm*nn);if(dot(q,s.g)<0.)q=normalize(q-s.g*dot(q,s.g)*1.05);
  float bu=burnt(h.o2w[3].xz);
  float hue=h31(vec3(h.o2w[3].xz,1.));float ms=smoothstep(.50,.72,fbm(lp*vec3(2.6,1.1,2.6)+hue*9.)+on.z*.10)*smoothstep(3.2,.2,lp.y);s.alb=al.rgb*mix(.42,.72,hue);s.alb=mix(s.alb,vec3(.045,.065,.018)*(.5+al.a),ms*.75*smoothstep(.25,.6,al.a));if(bu>0.){float ck=smoothstep(.25,.6,al.a);s.alb=mix(s.alb,mix(vec3(.006),vec3(.035,.033,.031),ck),bu*smoothstep(9.,5.,lp.y+4.*al.a));}s.rough=max(ro,.35);s.ao=mix(.22,1.,smoothstep(.02,.55,al.a));s.wet=.25;s.n=q;if(dot(s.n,rd)>0.)s.n=normalize(s.n-rd*dot(s.n,rd)*1.02);return s;}
 vec2 ua=huv(a.uv),ub=huv(b.uv),uc=huv(c.uv);vec2 uv=ua*w.x+ub*w.y+uc*w.z;vec2 d1=ub-ua,d2=uc-ua;float det=d1.x*d2.y-d1.y*d2.x;vec2 ts=vec2(textureSize(tex[nonuniformEXT(m.alb)],0));
 vec3 E1=mat3(h.o2w)*e1,E2=mat3(h.o2w)*e2;float dens=sqrt(abs(det)/max(length(mat3(h.o2w)*gn),1e-9))*ts.x;float lod=max(0.,log2(max(h.t*F.tanF*2./float(F.rres.y)*dens/max(sqrt(abs(dot(s.g,rd))),.25),1e-4))-1.);if(!full)lod+=4.;
 vec4 al,nr;if(full&&!s.fol){float w0=h.t*F.tanF*2./float(F.rres.y)*.5;vec3 mj=rd-s.g*dot(rd,s.g);float ml=length(mj);mj=ml>1e-3?mj/ml:basis(s.g)[0];vec3 mn=cross(s.g,mj)*w0;mj*=w0/max(abs(dot(rd,s.g)),.06);float g1=dot(E1,E1),g2=dot(E1,E2),g3=dot(E2,E2),gd=max(g1*g3-g2*g2,1e-20);vec2 q1=vec2(dot(mj,E1),dot(mj,E2)),q2=vec2(dot(mn,E1),dot(mn,E2));vec2 dx=((q1.x*g3-q1.y*g2)*d1+(q1.y*g1-q1.x*g2)*d2)/gd,dy=((q2.x*g3-q2.y*g2)*d1+(q2.y*g1-q2.x*g2)*d2)/gd;al=textureGrad(tex[nonuniformEXT(m.alb)],uv,dx,dy);nr=textureGrad(tex[nonuniformEXT(m.nrm)],uv,dx,dy);}else{al=textureLod(tex[nonuniformEXT(m.alb)],uv,s.fol?min(lod,3.):lod);nr=textureLod(tex[nonuniformEXT(m.nrm)],uv,lod);}s.alb=al.rgb;s.rough=max(nr.z,.12);s.ao=mix(1.,nr.w,.8);
 if(full&&abs(det)>1e-12){vec3 T=(e1*d2.y-e2*d1.y)/det;T=mat3(h.o2w)*T;T=normalize(T-s.n*dot(T,s.n));vec3 Bt=cross(s.n,T)*(det<0.?-1.:1.);vec2 n2=nr.xy*2.-1.;s.n=normalize(s.n*sqrt(max(1.-dot(n2,n2),.05))+T*n2.x+Bt*n2.y);}
 if(s.fol){s.trans=.45;s.f0=.03;s.rough=max(s.rough,.45);s.alb*=.85;}
 float hue=h31(vec3(h.o2w[3].xz,1.));s.alb*=mix(vec3(.72),vec3(1.12,1.02,.86),hue);
 // umidade sobe do chão
 s.wet=.25;if(dot(s.n,rd)>0.)s.n=normalize(s.n-rd*dot(s.n,rd)*1.02);
 return s;}
vec3 brdf(Surf s,vec3 v,vec3 l,out vec3 spec){float nl=dot(s.n,l);float d=max(nl,0.);if(s.trans>0.)d=max(nl,0.)*.75+max(-nl,0.)*s.trans+.12*s.trans;vec3 h=normalize(v+l);float a=max(s.rough*s.rough,.004),nh=max(dot(s.n,h),0.),nv=max(dot(s.n,v),1e-3),q=nh*nh*(a*a-1.)+1.;float D=a*a/(PI*q*q);float k=(s.rough+1.);k=k*k/8.;float cl=max(nl,0.);float G=1./((cl*(1.-k)+k)*(nv*(1.-k)+k)*4.);float Fr=s.f0+(1.-s.f0)*pow(1.-max(dot(v,h),0.),5.);spec=vec3(min(D*G*Fr,60.)*cl);return vec3(d/PI);}
vec3 skyc(vec3 d,bool prim){vec2 uv=vec2(atan(d.z,d.x)/(2.*PI)+.5,acos(clamp(d.y,-1.,1.))/PI);vec3 c=textureLod(tex[F.sky],uv,prim?0.:6.).rgb*(prim?.016:.011);float up=clamp(d.y,0.,1.);vec3 g=mix(vec3(.0021,.0029,.0040),vec3(.0010,.0016,.0030),pow(up,.5));float m=max(dot(d,F.moonDir),0.);
 float cl=smoothstep(.42,.75,fbm(vec3(d.xz/max(d.y+.12,.08)*1.1+F.time*.004,2.)));c*=1.-cl*.9;g+=F.moonCol*(pow(m,220.)*.05+pow(m,14.)*.006)*(1.+cl*1.2)*F.moonPow;if(prim){float disc=smoothstep(.99985,.99990,m);g+=disc*vec3(1.5,1.42,1.25)*(1.-cl*.8)*(.7+.5*fbm(d*190.))*min(F.moonPow,1.);}return (c+g)*F.amb;}
vec3 locals(vec3 p,vec3 n,float trans){if(F.nLights==0u)return vec3(0);float tot=0.;uint pick=0u;float pw=0.;for(uint i=0u;i<F.nLights;i++){Light L=Lights(F.lights).l[i];vec3 d=L.p-p;float r2=dot(d,d);float w=lum(L.c)/(r2+.02);tot+=w;if(rnd()*tot<w){pick=i;pw=w;}}
 if(tot<2e-4)return vec3(0);Light L=Lights(F.lights).l[pick];vec3 q=L.p+(vec3(rnd2(),rnd())*2.-1.)*L.r;vec3 d=q-p;float r=length(d);d/=r;float nl=max(dot(n,d),0.)+max(-dot(n,d),0.)*trans;if(nl<=0.)return vec3(0);return L.c*nl/(r*r+.02)*visl(p+n*.004,d,max(r-L.r*1.8-.05,.01))*tot/pw/PI;}
float leak(vec3 p,float c);
#define LEAK leak
vec3 moon(vec3 p,vec3 n,vec3 g,float trans){float nl=dot(n,F.moonDir);nl=max(nl,0.)+max(-nl,0.)*trans;if(nl<=0.||F.moonPow<=0.)return vec3(0);vec3 d=normalize(F.moonDir+basis(F.moonDir)*vec3((rnd2()*2.-1.)*.020,0.));return F.moonCol*F.moonPow*.055*nl/PI*vism(p+g*.006,d,55.,9u)*LEAK(p,canTr(p,d,55.));}
// feixes: buracos na copa, fixos ao longo da direção da lua, então a coluna de luz atravessa a névoa inteira
float shaft(vec3 p){mat3 B=basis(F.moonDir);vec2 q=vec2(dot(p,B[0]),dot(p,B[1]))+F.wind.xz*.35;float n=vn(vec3(q*.50,1.))*.58+vn(vec3(q*1.55,2.))*.42;return smoothstep(.60,.73,n);}
float leak(vec3 p,float c){return c+(1.-c)*shaft(p)*.62;}
float fogD(vec3 p){float wsp=smoothstep(.42,.78,fbm(vec3(p.x*.55+F.time*.11,p.y*.9-F.time*.03,p.z*.55+F.time*.07)));float h=p.y-F.pos.y+1.6;float b=fbm(vec3(p.xz*.13+F.time*vec2(.05,.02),p.y*.25+F.time*.03));return F.fog*(.34+2.3*exp(-max(h,0.)*.85))*(.10+1.55*b*b*1.6+1.6*wsp);}
// O traçado é dividido em passes compactos: nenhum pixel espera pelo raio do vizinho.
// 0 raio da câmera | 4 sombra da lanterna | 5 reflexo | 1 rebote (meia grade) | 2 oclusão curta, lua e luzes (outra metade) | 3 neblina (1/4)
const int GP=22,GN=23;
#if PASS==0
void main(){
 ivec2 px=ivec2(gl_GlobalInvocationID.xy);if(any(greaterThanEqual(px,F.rres)))return;seed=uint(px.x)*1973u+uint(px.y)*9277u+F.frame*26699u;pcg(seed);
 vec2 uv=(vec2(px)+.5+F.jit)/vec2(F.rres);vec3 ro=F.pos,rd=camDir(uv);
 if(F.dof>0.){float fd=F.dof;vec3 fp=ro+rd*fd/dot(rd,F.fwd);float a=rnd()*6.283,r=sqrt(rnd())*.010;ro+=(F.right*cos(a)+F.up*sin(a))*r;rd=normalize(fp-ro);}
 Hit h=trace(ro,rd,.03,110.,7);
#ifdef ONLYHIT
 imageStore(img[VOL],px,vec4(h.t));return;
#endif
 vec3 direct=vec3(0),alb=vec3(0);vec4 nd=vec4(0,0,1e4,1);vec2 mot=uv;float flag=0.;vec3 lit=vec3(0);vec4 gp=vec4(ro+rd*110.,0),gn=vec4(0,0,0,-1);
 if(!h.ok){direct=skyc(rd,true);float z;mot=prevUV(F.ppos+rd*1000.,z);}
 else{
#ifdef NOSHADE
Surf s;s.p=ro+rd*h.t;s.n=s.g=-rd;s.alb=vec3(.1);s.rough=.8;s.f0=.04;s.ao=1.;s.trans=0.;s.wet=0.;s.emi=vec3(0);s.type=0u;s.fol=false;
#else
Surf s=shade(h,ro,rd,true);
#endif
if((Insts(F.insts).i[h.inst].flags&2u)!=0u)eps=.03+h.t*.0015;vec3 v=-rd;alb=s.alb;vec3 off=s.p+s.g*max(.0025,h.t*.0006);
  // lanterna: sombra nítida, sai sem denoiser para manter o detalhe
  vec3 l,sp;float dl;vec3 Li=flash(s.p,l,dl);if(lum(Li)>1e-5){vec3 df=brdf(s,v,l,sp);if(s.type==1u||s.type==2u||s.type==4u){vec3 sn=normalize(s.n+s.g*.8),nl=vec3(dot(sn,l),dot(normalize(s.n+s.g*.25),l),dot(s.n,l)),wr=vec3(.44,.13,.07);df=clamp((nl+wr)/((1.+wr)*(1.+wr)),0.,1.)/PI;}else if(s.trans<=0.){float ap=2.*s.ao*s.ao;df*=clamp(dot(s.n,l)+ap+.15,0.,1.);}vec3 c=(df*s.alb*mix(1.,s.ao,.6)+sp*mix(.35,1.,s.ao))*Li;if(lum(c)>6e-5)lit=c;}
  direct+=s.emi;if(h.t<1.)direct+=s.alb*FLC*F.flPow*.0060*s.ao*pow(max(dot(s.n,normalize(F.flDir+F.up*.9-F.right*.5)),0.),1.5)*(1.-smoothstep(.6,1.,h.t)); // névoa acesa devolve luz para a mão
  // brilho especular da lua e de luzes locais em superfícies molhadas


  if(s.type==11u&&(Mats(F.mats).m[Geoms(F.geoms).g[h.gi].mat].flags&4u)!=0u){float r=max(dot(F.flDir,rd),0.);direct+=vec3(.9,.80,.55)*pow(max(dot(s.g,v),0.),14.)*r*F.flPow*.0016*smoothstep(1.2,4.,h.t)*coneOf(rd)/(.3+h.t*.05);} // olho reflete a lanterna
  nd=vec4(octe(s.n),dot(s.p-F.pos,F.fwd),s.rough);Inst I=Insts(F.insts).i[h.inst];vec3 lp=h.w2o*vec4(s.p,1.);Geom gg=Geoms(F.geoms).g[h.gi];if((gg.flags&2u)!=0u){IB I2=IB(gg.i);VB P2=VB(gg.pv);lp=P2.v[I2.i[h.prim*3]].p*(1.-h.bc.x-h.bc.y)+P2.v[I2.i[h.prim*3+1]].p*h.bc.x+P2.v[I2.i[h.prim*3+2]].p*h.bc.y;}vec3 pp=vec3(dot(vec4(I.prev[0],I.prev[1],I.prev[2],I.prev[3]),vec4(lp,1)),dot(vec4(I.prev[4],I.prev[5],I.prev[6],I.prev[7]),vec4(lp,1)),dot(vec4(I.prev[8],I.prev[9],I.prev[10],I.prev[11]),vec4(lp,1)));gp=vec4(off,eps);gn=vec4(octe(s.g),s.trans,float(s.type)+clamp(s.ao,0.,1.)*.96);float z;mot=prevUV(pp,z);flag=s.fol?.5:(I.flags&1u)!=0u?1.:.25;}
 if(any(isnan(direct))||any(isinf(direct)))direct=vec3(0);
 imageStore(img[DIRECT],px,vec4(min(direct,vec3(60)),flag));imageStore(img[ALB],px,vec4(sqrt(alb),flag));imageStore(img[a.x],px,nd);imageStore(img[MOT],px,vec4(mot-F.jit/vec2(F.rres),0,0));imageStore(img[IRR],px,vec4(min(lit,vec3(60)),0));imageStore(img[GP],px,gp);imageStore(img[GN],px,gn);}
#elif PASS==4
// sombra da lanterna, nítida e sem denoiser para manter o detalhe
void main(){ivec2 px=ivec2(gl_GlobalInvocationID.xy);if(any(greaterThanEqual(px,F.rres)))return;vec3 c=imageLoad(img[IRR],px).rgb;vec4 gn=imageLoad(img[GN],px);uint ty=uint(max(gn.w,0.));if(gn.w>0.&&(ty==1u||ty==2u||ty==4u)){vec3 g=octd(gn.xy),P=imageLoad(img[GP],px).xyz,l;float dl;vec3 Li=flash(P,l,dl);
  if(dl<9.&&dot(g,l)<.35&&lum(Li)>1e-4){Hit h=trace(P-g*.007,l,.0004,.09,1u);if(h.ok&&vis(P+l*(h.t+.012),l,dl-h.t-.14)>.5){vec3 A=imageLoad(img[ALB],px).rgb;vec4 k=imageLoad(img[DIRECT],px);k.rgb+=Li*exp(-h.t*vec3(26.,95.,130.))*(A*A*.6+vec3(.05,.004,.002))*.20*(1.-smoothstep(.0,.35,dot(g,l)));imageStore(img[DIRECT],px,k);}}}
 if(lum(c)<=0.)return;seed=uint(px.x)*3571u+uint(px.y)*6151u+F.frame*24593u;pcg(seed);
#ifndef NOFL
 vec3 o=imageLoad(img[GP],px).xyz,d=F.flPos+(vec3(rnd2(),rnd())*2.-1.)*.027-o;float r=length(d);if(vis(o,d/r,r-.12)<.5)return;
#endif
 vec4 k=imageLoad(img[DIRECT],px);imageStore(img[DIRECT],px,vec4(min(k.rgb+c,vec3(60)),k.a));}
#elif PASS==5
// reflexo em superfícies molhadas (meia grade alternada)
void main(){
#ifndef NOSPEC
 ivec2 hp=ivec2(gl_GlobalInvocationID.xy);if(hp.x>=F.rres.x/2||hp.y>=F.rres.y)return;ivec2 px=ivec2(hp.x*2+int((F.frame+uint(hp.y))&1u),hp.y);vec4 n4=imageLoad(img[a.x],px),q1=imageLoad(img[GN],px);if(q1.w<0.||n4.w>=.42||uint(q1.w)==14u||uint(q1.w)==15u)return;seed=uint(px.x)*4241u+uint(px.y)*5113u+F.frame*19463u;pcg(seed);
 vec4 q0=imageLoad(img[GP],px);eps=q0.w;vec3 off=q0.xyz,n=octd(n4.xy),g0=octd(q1.xy),rd=normalize(off-F.pos),r=reflect(rd,n);float Fr=.04+.96*pow(1.-max(-dot(n,rd),0.),5.);mat3 B=basis(r);vec2 x=rnd2();float al=n4.w*n4.w,ct=sqrt((1.-x.x)/(1.+(al*al-1.)*x.x)),st=sqrt(1.-ct*ct);vec3 d=normalize(B*vec3(cos(x.y*6.283)*st*.7,sin(x.y*6.283)*st*.7,ct));if(dot(d,g0)<=0.)return;
 Hit g=trace(off,d,eps,22.,9u);vec3 rc;if(!g.ok)rc=skyc(d,false)*2.*canTr(off,d,22.);else{Surf q=shade(g,off,d,false);vec3 l2;float d2;vec3 L2=flash(q.p,l2,d2);rc=q.emi+(L2*max(dot(q.n,l2),0.)/PI)*q.alb;}
 if(any(isnan(rc)))return;vec4 k=imageLoad(img[DIRECT],px);imageStore(img[DIRECT],px,vec4(min(k.rgb+min(rc*Fr*2.,vec3(4.)),vec3(60)),k.a));
#endif
}
#elif PASS==6
// água: espelho traçado por pixel, fundo visto por refração e cáusticas
vec3 seen(vec3 o,vec3 d,float tm){Hit g=trace(o,d,.004,tm,9u);if(!g.ok)return skyc(d,false)*1.6*canTr(o,d,40.);Surf q=shade(g,o,d,false);vec3 l;float dl;vec3 L=flash(q.p,l,dl);float nl=max(dot(q.n,l),0.)+max(-dot(q.n,l),0.)*q.trans;vec3 r=q.emi+q.alb*vec3(.0030,.0040,.0058)*F.amb;if(lum(L)*nl>1e-4)r+=q.alb/PI*L*nl*vism(q.p+q.g*.004,l,dl-.12,9u);float f=exp(-F.fog*1.4*g.t);return r*f+vec3(.0011,.0015,.0021)*F.amb*(1.-f);}
void main(){ivec2 px=ivec2(gl_GlobalInvocationID.xy);if(any(greaterThanEqual(px,F.rres)))return;vec4 q1=imageLoad(img[GN],px);if(q1.w<0.)return;uint ty=uint(q1.w);bool wt=ty==14u||ty==15u;if(!wt&&F.water.w<=0.)return;
 vec4 q0=imageLoad(img[GP],px);vec3 P=q0.xyz;vec4 K=imageLoad(img[DIRECT],px);seed=uint(px.x)*1447u+uint(px.y)*9311u+F.frame*17389u;pcg(seed);
 if(wt){vec4 n4=imageLoad(img[a.x],px);vec3 n=octd(n4.xy),rd=normalize(P-F.pos),r=reflect(rd,n);r.y=max(r.y,.015);r=normalize(r);float Fr=.035+.965*pow(1.-max(-dot(n,rd),0.),4.),cl=1.-smoothstep(.06,.45,n4.w);
  if(cl>.01){vec3 add=seen(P,r,48.)*Fr;if(ty==14u){vec3 t=refract(rd,n,.75);Hit h=trace(P-vec3(0,.012,0),t,.001,7.,9u);float s=h.ok?h.t:7.;vec3 ab=exp(-s*vec3(3.4,2.3,3.1)),l;float dl;vec3 b=P+t*s,L=flash(b,l,dl);vec3 mk=L*vec3(.0017,.0019,.0012)*(1.-ab);if(h.ok){Surf q=shade(h,P,t,false);float ct=caus(b.xz*.55+vn(vec3(b.xz*2.,F.time*.2))*.2);mk+=q.alb*ab*(L*max(dot(q.n,l),.15)/PI*(.45+2.8*ct)+F.moonCol*F.moonPow*.0045*(.4+2.*ct));}add+=mk*(1.-Fr);}K.rgb+=add*cl;}}
 else{ // reflexo ondulante do lago nos troncos, na margem e em quem estiver perto
  float h=P.y-F.water.y;vec2 d=P.xz-F.water.xz;if(h<.02||h>7.||dot(d,d)>(F.water.w+7.)*(F.water.w+7.))return;vec3 L=F.flPos;L.y=2.*F.water.y-L.y;vec3 v=L-P;float k=h/max(-v.y,1e-3);vec3 q=P+v*k;vec2 e=q.xz-F.water.xz;if(k>=1.||dot(e,e)>F.water.w*F.water.w)return;vec3 l;float dl;vec3 I=flash(q,l,dl);if(lum(I)<1e-4)return;vec3 u=normalize(q-P);vec3 n=octd(imageLoad(img[a.x],px).xy),A=imageLoad(img[ALB],px).rgb;float c=caus(q.xz*.8+n.xz*.3+vec2(P.x+P.z,P.y)*.35),ed=1.-smoothstep(.7,1.,length(e)/F.water.w);K.rgb+=A*A*I*max(dot(n,u)*.8+.2,0.)*c*(.10+.9*pow(1.-max(l.y,0.),5.))*ed*.95*exp(-k*length(v)*.10)/(1.+h*h*.35);}
 if(any(isnan(K.rgb)))return;imageStore(img[DIRECT],px,min(K,vec4(60)));}
#elif PASS==3
#ifndef MOONFOG
#define MOONFOG 3.4
#endif
void main(){ivec2 hp=ivec2(gl_GlobalInvocationID.xy);if(any(greaterThanEqual(hp,F.rres/2)))return;ivec2 px=hp*2+ivec2(F.frame&1u,(F.frame>>1)&1u);seed=uint(px.x)*2791u+uint(px.y)*7919u+F.frame*30011u;pcg(seed);
 vec3 ro=F.pos,rd=camDir((vec2(px)+.5+F.jit)/vec2(F.rres));float T=length(imageLoad(img[GP],px).xyz-ro);
 // neblina volumétrica: luz da lanterna recortada pelos troncos
 vec3 ins=vec3(0);float tr=1.;{float tm=min(T,70.);
#ifndef VN
#define VN 4
#endif
const int N=VN;float od=0.;for(int i=0;i<4;i++)od+=fogD(ro+rd*tm*(float(i)+rnd())/4.);od*=tm/4.;tr=exp(-od);
  if(F.flPow>0.){vec3 dL=F.flPos-ro;float td=dot(dL,rd);float D=max(length(dL-rd*td),.12);float ta=atan(-td/D),tb=atan((min(tm,32.)-td)/D);for(int i=0;i<N;i++){float x=(float(i)+rnd())/float(N);float t=D*tan(mix(ta,tb,x))+td;t=clamp(t,.05,tm);vec3 p=ro+rd*t;vec3 l;float dl;vec3 Li=flash(p,l,dl);if(lum(Li)<4e-4*F.flPow*.1)continue;float g=.62,c=dot(rd,-l)*-1.;float ph=(1.-g*g)/(4.*PI*pow(1.+g*g-2.*g*dot(-l,-rd),1.5));float pdf=D/((tb-ta)*(D*D+(t-td)*(t-td)));ins+=Li*ph*fogD(p)*.62*exp(-od*t/tm)*vism(p,l,max(dl-.12,.01),9u)/(pdf*float(N));}}
  float m=max(dot(rd,F.moonDir),0.);float ph=.085+.38*pow(m,6.);float tg=min(tm,34.);if(F.moonPow>0.)for(int i=0;i<2;i++){float t=tg*(float(i)+rnd())*.5;vec3 p=ro+rd*t;float k=canTr(p,F.moonDir,55.);k=(k*.03+shaft(p)*(.34+.40*k))*(1.-.55*k);if(k>.01)ins+=F.moonCol*F.moonPow*.055*ph*fogD(p)*tg*.5*exp(-od*t/tm)*vism(p,F.moonDir,55.,9u)*k*MOONFOG;}{ins+=(1.-tr)*vec3(.0011,.0015,.0021)*F.amb;}
  for(uint i=0u;i<F.nLights;i++){Light L=Lights(F.lights).l[i];vec3 d=L.p-ro;float td=dot(d,rd);if(td<-3.||dot(d,d)>5000.)continue;float D=max(length(d-rd*td),.06);float ta=atan(-td/D),tb=atan((tm-td)/D);ins+=L.c*(tb-ta)/D*F.fog*.05*exp(-od*clamp(td/tm,0.,1.));}
 }
 if(any(isnan(ins)))ins=vec3(0);imageStore(img[VOL],hp,vec4(min(ins,vec3(20)),tr));}
#else
void main(){ivec2 hp=ivec2(gl_GlobalInvocationID.xy);if(hp.x>=F.rres.x/2||hp.y>=F.rres.y)return;ivec2 px=ivec2(hp.x*2+int((F.frame+uint(hp.y)+(PASS==1?0u:1u))&1u),hp.y);seed=uint(px.x)*2221u+uint(px.y)*8887u+F.frame*28657u+uint(PASS)*77u;pcg(seed);
 vec4 q0=imageLoad(img[GP],px),q1=imageLoad(img[GN],px);if(q1.w<0.){imageStore(img[IRR],px,vec4(0,0,0,1));imageStore(img[19],px,vec4(1));return;}
 Surf s;s.g=octd(q1.xy);s.n=octd(imageLoad(img[a.x],px).xy);s.trans=q1.z;s.type=uint(q1.w);s.ao=fract(q1.w)/.96;vec3 off=q0.xyz;eps=q0.w;vec3 irr=vec3(0);float aoR=1.;
 irr+=locals(off,s.n,s.trans);
#if PASS==1
#ifndef NOBNC
  {vec2 x=rnd2();float r=sqrt(x.x),ph=x.y*6.283;vec3 d=basis(s.n)*vec3(r*cos(ph),r*sin(ph),sqrt(1.-x.x));if(dot(d,s.g)<0.)d=reflect(d,s.g);Hit g=trace(off,d,eps,12.,9u);aoR=(s.type==10u||!g.ok||g.t>.035*pow(28.,rnd()))?1.:0.;
   if(!g.ok)irr+=skyc(d,false)*1.6*mix(.35,1.,smoothstep(.1,.6,d.y))*2.*canTr(off,d,12.);else{Surf q=shade(g,off,d,false);vec3 l2;float d2;vec3 L2=flash(q.p,l2,d2);vec3 r2=q.emi*.25;float nl=max(dot(q.n,l2),0.)+max(-dot(q.n,l2),0.)*q.trans;if(lum(L2)*nl>1e-5)r2+=q.alb/PI*L2*nl*vism(q.p+q.g*.004,l2,d2-.12,9u);r2+=q.alb*vec3(.0016,.0021,.0030)*F.amb;irr+=min(r2,vec3(3.))*2.;}}

#endif
#else
#ifndef NOLOC
 irr+=moon(off,s.n,s.g,s.trans)*2.2;
#endif
  {vec2 x=rnd2();float r=sqrt(x.x),ph=x.y*6.283;vec3 d=basis(normalize(s.n+s.g))*vec3(r*cos(ph),r*sin(ph),sqrt(1.-x.x));if(dot(d,s.g)<0.)d=reflect(d,s.g);aoR=s.type==10u?1.:vism(off,d,.035*pow(28.,rnd()),9u);}

#endif
 irr*=s.ao;if(any(isnan(irr)))irr=vec3(0);imageStore(img[IRR],px,vec4(min(irr,vec3(12)),1));imageStore(img[19],px,vec4(aoR));}
#endif
