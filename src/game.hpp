#pragma once
#include "anim.hpp"
#include "audio.hpp"
#include "ui.hpp"
#include <deque>
#include <map>
#include <set>
struct Input{vec2 move{0},look{0};bool run=false,crouch=false,light=false,use=false,map=false,esc=false,up=false,down=false,left=false,right=false,enter=false,skip=false;};
enum State{S_MENU,S_PLAY,S_PAUSE,S_CAPTURE,S_DEAD,S_END};
enum MMode{M_NONE,M_POSE,M_PEEK,M_FOLLOW,M_WATCH,M_HUNT,M_TAKE,M_MENU,M_SHOW,M_FLEE};
struct Key{float t,x,z,y,yo,look,quad;float g[2];vec3 h[2];Pose p;}; // x lateral, z na direção do jogador, a partir do esconderijo
struct Spot{vec2 tl{0}; /*inclinação do tronco por metro*/int kind;vec2 c,f,c2;float r,r2,side,w,y0,gy;int tree,tree2,b;bool indoor;};
struct Diff{const char*name;const char*desc;float aggro,lit,speed,drain,huntT;int looks;bool gps,marks;bool oneLife;};
extern const Diff DIFFS[4];
struct Options{float vol=.9f,sens=1;int quality=0,subs=0;float sway=1;bool operator==(const Options&)const=default;}; // legendas: 0 PT, 1 EN+PT, 2 desligadas
struct Line{std::string who,en,pt;};
struct Say{std::string id;int mode;vec3 p;float delay;}; // modo 0 elias, 1 rádio, 2 fita, 3 posicional
struct Game{
 Gfx*g=nullptr;World w;Audio au;UI ui;Monster m;Victim v;Gore gore;Options opt;std::vector<Bone> bones;int skL=0,skM=-1,skV[VP_N];Rng R{4242};
 State st=S_MENU;int diff=1;bool quit=false,god=false;float T=0,playT=0; // tempo total e de partida
 vec3 p{0},vel{0};float eyeH=1.68f,yaw=0,pitch=0,stam=1,phase=0,bob=0;bool light=true,crouch=false;float batt=1,flick=1,flTarget=1,dark=0;vec3 flDir{0,0,1};
 int reels=0,tapes=0,cells=0,pages=0,secrets=0,act=1,deaths=0;bool fuse=false,lastTape=false;int batts=0;float hold=0,holdNeed=0;int dips=0;bool powered=true;float useHold=0;int looks=0;float lookT=0;
 MMode mm=M_NONE;float mt=0,aggro=0,lit=0,unseen=0,seenT=0,cool=0,nextEv=25,huntCool=0,hide=0;int mTree=-1,variant=0;Pose base,target;float blend=1;bool mSeen=false,mVis=false;float side=1;bool wasSeen=false;float fear=0,hideQ=0;
 std::deque<Say> q;float talk=0;int voice=0;std::string sub,subEn,subWho;float subT=0;std::map<std::string,Line> lines;std::set<std::string> said;std::string note,saveFile="save.dat";int page=-1;float pageT=0;float noteT=0;std::string obj;float objT=0;
 bool map=false;float mapA=0;int menu=0,sel=0;float capT=0;mat4 S{1};vec3 capC;int capEv=0;float sh=0,blood=0,burn=0,fade=1,bars=0,statik=0,endT=0;bool trueEnd=false;float still=0;std::vector<vec3> stepDelay;float stepQ[4]={0};int stepN=0;
 vec3 cam{0},camF{0,0,1};float fov=1.12f,exposure=1,dof=0;bool clearing=false;struct Loose{mat4 m;vec3 v,w;float gy;bool act=false;} loose[3];mat4 looseM[3];
 int hWind=0,hDrone=0,hHeart=0,hBreath=0,hStatic=0,hMus=0,hMB=0,hFlies=0,hProj=0,hSquelch=0;float gMus=0,gHeart=0,gDrone=0;float wet=0,fogK=1;bool foundOnce=false;
 struct Strand{vec3 a,b;float r;};std::vector<Strand> strands;Pose capFrom;vec3 capCam,capCF,capFl{0},capFd{0,0,1},gutP,gutV;mat3 armRot{1},legRot{1};mat4 headL{1};int pool=-1;
 std::vector<Key> ks;Spot sp{};int showV=0,forceV=-1;float showT=0,showD=1,showWait=0,showSeen=0,showYaw=0,zoom=0,zoomT=0,fleeT=0,fleeH=0,navT=0,restT=0;Pose showP,sprP,sprV;int hCover=-1;float hWait=0,hSeen=0;std::deque<vec2> recent;std::deque<int> recentV;std::vector<vec2> fleeP;size_t fleeI=0;
 // corpo de quem carrega a câmera: molas de impacto, fôlego, coração, tremor
 struct Rig{float y=0,yv=0,pi=0,pv=0,ro=0,rv=0,yr=0,yaw=0,br=0,hb=0,pulse=0,vapor=0,gain=1,rain=0,wet=0,lens=0,reach=0,hush=0,near_=0;vec2 acc{0};vec3 fv{0},rp{0};bool on=false;} rig;Victim me;int flProto=-1,glProto=-1;float rainK=-1;
 void body(float dt,const Input&in,vec3 wish,float mk);void selfBody(float dt,vec3 F,vec3 hand,vec3 hd);
 float simSpeed=1;bool started=false;std::vector<std::string> log;bool sim=false;
 void init(Gfx*g,bool audio);void start(int diff,bool cont);void update(float dt,const Input&i);void draw(FrameU&f);void drawUI();
 void capture();bool mFar=false,film=false;std::vector<Draw> draws;std::vector<Light> lights;std::vector<vec4> splats;std::vector<Gfx::SkinJob> jobs;
 void beginMode(MMode k);bool hasSave()const;void save();bool loadSave();void saveOpt();void loadOpt();
 vec3 eye()const{return p+vec3(0,eyeH+bob,0);}vec3 fwd()const{return vec3(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch));}
 std::vector<int> goals()const;int objectiveLm()const;
 void script(int v);bool findShow(int want=-1);void startShow();void poseShow(float dt);void leave();void flee(float dt);vec2 huntDir(float dt);float doorNear(vec2 q)const;float base0(vec2 q)const;
private:
 void play(float dt,const Input&i);void monster(float dt);void director(float dt);void voices(float dt);void say(const char*id,int mode=0,vec3 p=vec3(0),float delay=0,bool once=true);void items(float dt,const Input&i);void audio(float dt);void capUpdate(float dt);void menuUpdate(const Input&i);void setObj(const std::string&s);void ev(const char*s);public:bool sees(vec3 t,float cone)const;bool spot(float a0,float a1,float d0,float d1,float&side);void gone();void end();void toBase();
 std::vector<std::string> menuItems()const;void menuPick();
};
