// funções do solo e da casca, usadas pelo traçado e pelo gerador de relevo
vec2 rotUV(vec2 p){return mat2(.8,-.6,.6,.8)*p*.73+17.3;}
vec4 gA(int l,vec2 uv,float lod){vec4 a=textureLod(tex[nonuniformEXT(Mats(F.mats).m[F.ground+l].alb)],uv,lod);vec4 b=textureLod(tex[nonuniformEXT(Mats(F.mats).m[F.ground+l].alb)],rotUV(uv),lod);float k=smoothstep(.35,.65,vn(vec3(uv*.55,l*7.))+(b.a-a.a)*.35);return mix(a,b,k);}
vec2 gdx,gdy;
vec4 gT(int id,vec2 uv){return textureGrad(tex[nonuniformEXT(id)],uv,gdx,gdy);}
vec4 gB(int l,vec2 uv){int id=Mats(F.mats).m[F.ground+l].alb;vec4 a=gT(id,uv),b=textureGrad(tex[nonuniformEXT(id)],rotUV(uv),mat2(.8,-.6,.6,.8)*gdx*.73,mat2(.8,-.6,.6,.8)*gdy*.73);float k=smoothstep(.35,.65,vn(vec3(uv*.55,l*7.))+(b.a-a.a)*.35);return mix(a,b,k);}

vec4 gW(vec2 p,vec4 w){float nz=fbm(vec3(p*.35,3.));vec4 W=vec4(1.-w.r-w.g,w.b*1.1+smoothstep(.5,.7,nz)*.8,w.g*1.6,w.r*1.5);return max(W,0.);}
float burnt(vec2 p){return smoothstep(1.,.82,length(p-vec2(-172,4))/38.+(fbm(vec3(p*.077,1.))-.5)*.6);}
const float GAMP=.055;
// poças: enchem as baixadas da lama e da trilha; a mesma conta vale para o relevo, a cor e o som do passo (Game::puddle)
float pud(vec2 p,vec4 w,float ny,float h){float base=-.665+w.g*.16+w.r*.055+(.42-h)*.12,n=vnA(vec3(p*.23,11.))*.62;if(ny<.955||n+.38+base<=0.)return 0.;n+=vnA(vec3(p*.71,23.))*.28;if(n+.10+base<=0.)return 0.;n+=vnA(vec3(p*1.9,5.))*.10;return smoothstep(0.,.045,n+base)*smoothstep(.955,.982,ny);}
vec2 hh2(vec2 c){return vec2(h31(vec3(c,3.)),h31(vec3(c,17.)));}
// anéis de chuva
vec2 rings(vec2 p,float t){vec2 s=vec2(0);for(int k=0;k<3;k++){vec2 q=p*(5.+2.7*float(k))+float(k)*9.3,c=floor(q);float o=h31(vec3(c,7.+float(k))),T=t*1.5+o,a=fract(T);if(h31(vec3(c,floor(T)+40.))>F.rain)continue;vec2 d=fract(q)-.5-(hh2(c+floor(T)*3.1)-.5)*.45;float r=length(d)+1e-4,e=r-a*.42;s+=d/r*sin(e*46.)*smoothstep(.10,0.,abs(e))*(1.-a)*(1.-a);}return s;}
vec3 waterN(vec2 p,float amp){float t=F.time;vec2 e=vec2(.03,0);
 #define WH(q) (vnA(vec3((q)*3.1+vec2(t*.21,t*.13),t*.30))*.6+vnA(vec3((q)*7.7-vec2(t*.33,t*.19),t*.5))*.28)
 float h=WH(p);vec2 g=vec2(WH(p+e.xy)-h,WH(p+e.yx)-h)/e.x;return normalize(vec3(-g.x*amp-rings(p,t).x*.22,1.,-g.y*amp-rings(p,t).y*.22));}
// rede de luz que a água projeta
float caus(vec2 q){vec2 p=mod(q*6.2832,6.2832)-250.,i=p;float c=1.,t=F.time*.55+9.;for(int n=0;n<4;n++){float k=t*(1.-3.5/float(n+1));i=p+vec2(cos(k-i.x)+sin(k+i.y),sin(k-i.y)+cos(k+i.x));c+=1./length(vec2(p.x/(sin(i.x+k)/.005),p.y/(cos(i.y+k)/.005)));}c=1.17-pow(c*.25,1.4);return pow(abs(c),8.);}
const float BS=.95;
// casca fotografada em projeção tripla no espaço do objeto; dx,dy são os vetores de um pixel
void photoTri(int L_,vec3 o,vec3 n,vec3 dx,vec3 dy,float sc,out vec4 al,out vec3 nn,out float ro){int id=Mats(F.mats).m[F.ground+L_].alb,ib=Mats(F.mats).m[F.ground+L_].nrm;float S=BS*sc;o*=S;dx*=S;dy*=S;vec3 w=pow(abs(n),vec3(6.));w/=w.x+w.y+w.z;al=vec4(0);vec3 g=vec3(0);ro=0.;float ws=0.;
 vec4 A[3];vec4 N[3];float H=0.;for(int i=0;i<3;i++){A[i]=vec4(0);if(w[i]<.03)continue;vec2 u=i==0?vec2(o.z,-o.y):i==1?vec2(o.z,-o.x):vec2(o.x,-o.y),x=i==0?vec2(dx.z,-dx.y):i==1?vec2(dx.z,-dx.x):vec2(dx.x,-dx.y),y=i==0?vec2(dy.z,-dy.y):i==1?vec2(dy.z,-dy.x):vec2(dy.x,-dy.y);A[i]=textureGrad(tex[nonuniformEXT(id)],u,x,y);N[i]=textureGrad(tex[nonuniformEXT(ib)],u,x,y);H=max(H,w[i]+A[i].a*.35);}
 for(int i=0;i<3;i++){if(w[i]<.03)continue;float k=max(w[i]+A[i].a*.35-H+.15,0.);vec2 q=N[i].xy*2.-1.;al+=A[i]*k;ro+=N[i].z*k;g+=(i==0?vec3(0,q.y,q.x):i==1?vec3(q.y,0,q.x):vec3(q.x,q.y,0))*k;ws+=k;}al/=ws;ro/=ws;nn=normalize(n+g/ws*1.35);}
void barkTri(vec3 o,vec3 n,vec3 dx,vec3 dy,float sc,out vec4 al,out vec3 nn,out float ro){photoTri(4,o,n,dx,dy,sc,al,nn,ro);}
