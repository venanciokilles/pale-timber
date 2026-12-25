// Câmera de cinema: grava as tomadas descritas em um roteiro de texto (tools/trailer/tomadas.txt).
//   ./pale-timber --headless --scale 1 --film roteiro.txt pasta [nomes,separados] [--still]
// Linhas de cada tomada (alturas em metros acima do solo):
//   shot NOME DURAÇÃO
//   c T  X Z H  AX AZ AH  CAMPO        câmera e ponto olhado
//   p T  X Z H  AX AZ AH               luz em lugar próprio (sem isso, ela acompanha a câmera)
//   l T  FORÇA                         força da lanterna
//   m T  X Z  GUINADA POSE OLHAR LIFT  monstro dirigido (OLHAR 0..1 para a câmera)
//   s VARIANTE SEMENTE INÍCIO X Z GUINADA [CASA]  atuação do próprio jogo, vista pelo jogador
//   k INÍCIO                           cena da captura a partir desse instante
//   o CHAVE VALOR                      fog expo hand walk fear dof cone moon sub
#include "game.hpp"
#include <algorithm>
#include <fstream>
#include <sstream>
#include <cstring>
Pose filmPose(int k);
static float nz(float t,float s){return vnoise(vec2(t,s))*2-1;}
struct FK{float t;float v[8];};
struct FShot{std::string n;float dur=1;std::vector<FK> c,p,l,m;bool show=false,cap=false;float s[7]={};float k0=0;std::map<std::string,float> o;float op(const char*k,float d)const{auto i=o.find(k);return i==o.end()?d:i->second;}};
static void at(const std::vector<FK>&K,float t,int n,float*o){if(t<=K[0].t){memcpy(o,K[0].v,n*4);return;}if(t>=K.back().t){memcpy(o,K.back().v,n*4);return;}size_t i=0;while(K[i+1].t<t)i++;const FK&a=K[i],&b=K[i+1];float h=b.t-a.t,u=(t-a.t)/h;for(int j=0;j<n;j++){float d=(b.v[j]-a.v[j])/h,m0=i?(b.v[j]-K[i-1].v[j])/(b.t-K[i-1].t):d,m1=i+2<K.size()?(K[i+2].v[j]-a.v[j])/(K[i+2].t-a.t):d;const float C=.15f;/* trecho curtíssimo é corte: não puxa a curva dos vizinhos */if(h<C)m0=m1=d;else{if(i&&a.t-K[i-1].t<C)m0=0;if(i+2<K.size()&&K[i+2].t-b.t<C)m1=0;}float u2=u*u,u3=u2*u;o[j]=(2*u3-3*u2+1)*a.v[j]+(u3-2*u2+u)*h*m0+(3*u2-2*u3)*b.v[j]+(u3-u2)*h*m1;}}
int film(Gfx&g,Game&gm,const char*script,const char*dir,const char*only,bool still){
 std::vector<FShot> S;{std::ifstream f(script);std::string ln;while(std::getline(f,ln)){std::stringstream ss(ln);std::string k;if(!(ss>>k)||k[0]=='#')continue;if(k=="shot"){S.emplace_back();ss>>S.back().n>>S.back().dur;continue;}if(S.empty())continue;FShot&s=S.back();auto rd=[&](std::vector<FK>&K,int n){FK q{};ss>>q.t;for(int i=0;i<n;i++)if(!(ss>>q.v[i]))q.v[i]=0;K.push_back(q);};if(k=="c")rd(s.c,7);else if(k=="p")rd(s.p,6);else if(k=="l")rd(s.l,1);else if(k=="m")rd(s.m,6);else if(k=="s"){s.show=true;s.s[6]=-1;for(int i=0;i<7;i++){float x;if(ss>>x)s.s[i]=x;}}else if(k=="k"){s.cap=true;ss>>s.k0;}else if(k=="o"){std::string n;float v;ss>>n>>v;s.o[n]=v;}}}
 std::string want=std::string(",")+only+",";FrameU f{};std::vector<uint8_t> px((size_t)g.W*g.H*4);std::vector<uint16_t> acc((size_t)g.W*g.H*3);std::vector<uint8_t> out((size_t)g.W*g.H*3);
 {FILE*h=fopen((std::string(dir)+"/casas.txt").c_str(),"w");if(h){for(size_t i=0;i<gm.w.houses.size();i++){auto&H=gm.w.houses[i];fprintf(h,"casa %zu tipo %d %.1f %.1f guinada %.2f  %.1fx%.1f\n",i,H.kind,H.p.x,H.p.y,H.yaw,H.w,H.d);}for(auto&o:gm.w.ops)fprintf(h,"abertura casa %d %s %.1f %.1f n %.2f %.2f larg %.1f\n",o.b,o.door?"porta":"janela",o.c.x,o.c.z,o.n.x,o.n.y,o.w);for(auto&t:gm.w.trails){fprintf(h,"trilha %d-%d:",t.a,t.b);for(size_t i=0;i<t.p.size();i+=12)fprintf(h," %.0f,%.0f",t.p[i].x,t.p[i].y);fprintf(h,"\n");}fclose(h);}}
 if(*only)S.erase(std::remove_if(S.begin(),S.end(),[&](const FShot&s){return want.find(","+s.n+",")==std::string::npos;}),S.end());
 if(const char*e=still?getenv("STILL"):nullptr){std::vector<FShot> R;for(auto&s:S){std::stringstream q(e);std::string x;int k=0;while(std::getline(q,x,',')){FShot c=s;c.o["still"]=atof(x.c_str());c.n+="_"+std::to_string(k++);R.push_back(c);}}S=R;} // vários instantes por tomada
 for(auto&s:S){const int SUB=(int)s.op("sub",2),USE=SUB>2?SUB*3/4:SUB;const float dt=1.f/(24*SUB); // amostras por quadro: o obturador fica aberto em USE delas
  gm.sim=true;gm.opt.vol=0;gm.start(1,false);gm.god=!s.cap;gm.fade=0;gm.q.clear();gm.objT=0;gm.playT=-999;gm.light=true;gm.film=true;gm.clearing=false;gm.capT=0;gm.gore.clear();gm.strands.clear();gm.mm=M_NONE;gm.st=S_PLAY;gm.blood=gm.burn=gm.statik=gm.sh=gm.bars=0;gm.dof=0;gm.m.planted=false;gm.m.lift=0;gm.T=100+20*(&s-&S[0]);
  float fogv=s.op("fog",1.2f),expo=s.op("expo",1),hand=s.op("hand",.5f),walk=s.op("walk",0);gm.fogK=fogv;Input in;
  if(s.show){gm.forceV=(int)s.s[0];gm.R=Rng((uint32_t)s.s[1]);vec2 q(s.s[3],s.s[4]);gm.yaw=s.s[5];if(s.s[6]>=0){int hb=(int)s.s[6];for(auto&o:gm.w.ops)if(o.b==hb&&(o.door||gm.forceV==10)){vec2 oc(o.c.x,o.c.z),n=o.n;if(dot(oc-gm.w.houses[hb].p,n)<0)n=-n;vec2 e=oc+n*7.f;q=e;vec2 d=oc-e;gm.yaw=atan2(d.x,d.y);break;}}gm.p=gm.w.at(q);gm.pitch=0;float y0=gm.yaw;for(int k=0;k<12&&gm.mm!=M_SHOW;k++){gm.yaw=y0+k*.5236f;gm.cam=gm.eye();gm.camF=gm.fwd();gm.flDir=gm.fwd();gm.beginMode(M_SHOW);}if(gm.mm!=M_SHOW){printf("%s: sem lugar para a atuacao\n",s.n.c_str());continue;}printf("%s: esconderijo %.1f %.1f lado %.0f, jogador %.1f %.1f, dura %.1f\n",s.n.c_str(),gm.sp.c.x,gm.sp.c.y,gm.sp.side,gm.p.x,gm.p.z,gm.ks.back().t);while(gm.mm==M_SHOW&&gm.showT<s.s[2]-.5f){gm.dark=0;gm.lit=0;gm.update(dt,in);gm.batt=1;}}
  if(s.cap){float v[8]={0,-312,1.6f,0,-300,1.6f,1};if(!s.c.empty())at(s.c,0,7,v);gm.p=gm.w.at({v[0],v[1]});gm.yaw=atan2(v[3]-v[0],v[4]-v[1]);gm.pitch=0;gm.cam=gm.eye();gm.camF=gm.fwd();gm.m.pos=gm.p+gm.fwd()*2.f;gm.m.p=poseStalk();gm.st=S_CAPTURE;gm.mm=M_TAKE;gm.capture();while(gm.capT<s.k0-.5f&&gm.st==S_CAPTURE)gm.update(dt,in);}
  FILE*pipe=nullptr;if(!still){char c[512];snprintf(c,512,"ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s %ux%u -r 24 -i - -c:v libx264 -preset veryfast -crf 9 -pix_fmt yuv444p '%s/%s.mkv'",g.W,g.H,dir,s.n.c_str());pipe=popen(c,"w");}
  int nF=(int)roundf(s.dur*24),N=still?1:nF,warm=24;float t0=still?s.dur*s.op("still",.55f):0;f.reset=1;vec3 fl(0);vec3 lastM(0);
  for(int i=-warm;i<N*SUB;i++){float t=t0+max(i,still?0:0)*dt;if(still&&i<0)t=t0;if(!still&&i<0)t=0;
   if(s.show||s.cap){gm.dark=0;gm.lit=0;if(s.show&&still&&i==-warm)while(gm.showT<s.s[2]+t0-.5f&&gm.mm==M_SHOW)gm.update(dt,in);if(s.cap&&still&&i==-warm)while(gm.capT<s.k0+t0-.5f)gm.update(dt,in);gm.update(dt,in);gm.batt=1;gm.flick=1;gm.fade=0;gm.fogK=fogv;}
   else gm.T+=dt;
   if(!s.c.empty()&&!s.cap){float v[8];at(s.c,t,7,v);float wk=walk;if(walk>0&&s.c.size()>2){float u[8];at(s.c,t+.05f,7,u);wk=min(walk,length(vec2(u[0]-v[0],u[1]-v[1]))/.05f);} /* parou, o passo para */ if(wk>.05f){gm.phase+=wk*dt*.72f;gm.vel=vec3(wk,0,0);}else gm.vel=vec3(0);float a=gm.phase*6.283f;vec3 C=gm.w.at({v[0],v[1]},v[2]),A=gm.w.at({v[3],v[4]},v[5]);if(walk>0)C.y-=fabsf(sin(a*.5f))*.045f*min(1.f,wk/walk+.3f);C+=vec3(nz(gm.T*.8f,1),nz(gm.T*.9f,2),nz(gm.T*.7f,3))*.030f*hand;gm.cam=C;gm.camF=normalize(A-C+vec3(nz(gm.T*.6f,4),nz(gm.T*.7f,5),nz(gm.T*.5f,6))*.03f*hand*length(A-C));gm.fov=v[6];if(!s.show)gm.p=vec3(C.x,gm.w.height({C.x,C.z}),C.z);if(i==-warm)gm.flDir=gm.camF;gm.flDir=normalize(mix(gm.flDir,gm.camF,1-expf(-dt*5)));}
   if(!s.m.empty()){float v[8],u[8];at(s.m,t,6,v);at(s.m,t+.02f,6,u);size_t a=0;while(a+1<s.m.size()&&s.m[a+1].t<=t)a++;size_t b=min(a+1,s.m.size()-1);float e=b>a?(t-s.m[a].t)/(s.m[b].t-s.m[a].t):0;e=e*e*(3-2*e);Pose P=lerpP(filmPose((int)s.m[a].v[3]),filmPose((int)s.m[b].v[3]),e);float qd=mix((int)s.m[a].v[3]==9?1.f:0.f,(int)s.m[b].v[3]==9?1.f:0.f,e);gm.mm=M_MENU;vec3 np=gm.w.at({v[0],v[1]},v[5]);gm.m.vel=t<s.m.back().t&&i>=0?vec3(u[0]-v[0],0,u[1]-v[1])/.02f:vec3(0);gm.m.pos=np;gm.m.yaw=v[2];gm.m.lift=v[5];
    vec3 h=np+vec3(0,2.f+P.hip-.4f*P.lean,0),d=gm.cam-h;float w=atan2(d.x,d.z)-v[2];while(w>3.14159f)w-=6.28318f;while(w<-3.14159f)w+=6.28318f;P.headY+=clamp(w,-1.3f,1.3f)*v[4];P.headP+=v[4]*clamp((float)atan2(d.y,length(vec2(d.x,d.z)))*-.85f,-.6f,.9f);
    float T=gm.T,tw=max(0.f,vnoise(vec2(T*.8f,31))-.60f)*2.4f;P.headR+=tw*sin(T*23.f)*.12f+.05f*nz(T*.7f,8);P.side+=.03f*nz(T*.5f,3);for(int q=0;q<2;q++){P.curl[q]+=.18f*nz(T*1.3f,40+q);P.spread[q]+=.10f*nz(T*.9f,44+q);}
    float a0=gm.m.step[0]<1?sinf(gm.m.step[0]*3.14159f):0,a1=gm.m.step[1]<1?sinf(gm.m.step[1]*3.14159f):0;P.side+=.13f*(a1-a0);P.hip-=.035f*fabsf(a1-a0);P.twist+=.10f*(a1-a0);
    if(qd>.01f){float ph=T*(length(gm.m.vel)>3?13.f:7.5f);for(int q=0;q<2;q++){float z=sinf(ph+q*3.14159f);P.hand[q].z+=qd*.36f*z;P.hand[q].y+=qd*.16f*max(0.f,cosf(ph+q*3.14159f));}P.hip+=qd*.05f*sinf(ph*2);P.twist+=qd*.16f*sinf(ph);}
    gm.m.p=P;gm.m.feet(gm.w,dt,i==-warm);gm.m.solve(gm.T);}
   gm.fear=s.op("fear",0);gm.exposure=expo;if(!s.l.empty()){float v;at(s.l,t,1,&v);gm.flick=v;}else if(!s.cap)gm.flick=1;gm.batt=1;gm.dof=s.cap?gm.dof:s.op("dof",0);
   gm.draw(f);if(!s.p.empty()){float v[8];at(s.p,t,6,v);vec3 a=gm.w.at({v[0],v[1]},v[2]),b=gm.w.at({v[3],v[4]},v[5]);f.flPos=a;f.flDir=normalize(b-a);f.flPow=gm.flick*34.f;f.flCos=cos(s.op("cone",.40f));}if(s.o.count("moon"))f.moonPow*=s.op("moon",1);f.blood=0;f.fade=0;if(s.cap){f.statik=0;f.burn=0;}
   g.render(f,gm.draws,gm.lights,gm.splats,gm.jobs);f.reset=0;if(i<0||(still&&i<N*SUB-1))continue;
   if(still){g.shot((std::string(dir)+"/"+s.n+".ppm").c_str());break;}
   if(i%SUB<USE)g.grab(px.data());else std::fill(px.begin(),px.end(),0);if(i%SUB==0)std::fill(acc.begin(),acc.end(),0);size_t M=(size_t)g.W*g.H;
#pragma omp parallel for
   for(size_t k=0;k<M;k++)for(int c=0;c<3;c++)acc[k*3+c]+=px[k*4+c];
   if(i%SUB==SUB-1){
#pragma omp parallel for
    for(size_t k=0;k<M*3;k++)out[k]=(acc[k]+USE/2)/USE;
    fwrite(out.data(),1,out.size(),pipe);}}
  if(pipe)pclose(pipe);g.wait();printf("%s ok, gpu %.0f ms\n",s.n.c_str(),g.gpuMs);fflush(stdout);}
 return 0;}
