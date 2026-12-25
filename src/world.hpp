#pragma once
#include <unordered_map>
#include "gfx.hpp"
#include <functional>
// Mapa: x leste, z sul (norte = -z). ~704 m de lado.
struct Rng{uint32_t s;explicit Rng(uint32_t v=1):s(v*747796405u+2891336453u){}uint32_t u(){s=s*747796405u+2891336453u;uint32_t w=((s>>((s>>28)+4))^s)*277803737u;return (w>>22)^w;}float f(){return (u()>>8)*(1.f/16777216);}float r(float a,float b){return a+(b-a)*f();}int i(int n){return n?u()%n:0;}};
float vnoise(vec2 p);float fbm2(vec2 p,int o);
struct Landmark{const char*id;const char*name;vec2 p;float clear;};
enum LM{L_START,L_CAMP,L_CREEK,L_EFFIGY,L_GRAVES,L_HANG,L_STONES,L_TOWER,L_FUSE,L_BATT1,L_BATT2,L_BATT3,L_GATE,L_COUNT};
extern const Landmark LMS[L_COUNT];
struct Trail{int a,b;std::vector<vec2> p;};
struct Static{int proto;mat4 m;vec3 p;float rad;uint8_t cls;}; // cls 0 árvore,1 grande,2 chão
struct Tree{vec2 p;float r,h;int idx;};
enum ItemKind{I_REEL,I_TAPE,I_LAST,I_FUSE,I_BATT,I_CELL,I_BENCH,I_PAGE};
struct Item{ItemKind k;int n;vec3 p;bool taken=false;mat4 m;int proto;};
struct Scene{const char*tag;vec3 p;float r;bool seen=false;}; // cenas escondidas que geram reação
enum HK{H_COT,H_FARM,H_BARN,H_CHAPEL,H_SHED,H_OUT,H_RUIN,H_RANGER};
struct House{vec2 p;float yaw;int kind;float w=0,d=0,h=0,rh=0,y=0;};
struct Opening{vec3 c;vec2 n;float w,y0,y1;int b;bool door;}; // n aponta para fora
struct Wall{vec2 a,b;float top;};
enum RK{RG_FIELD,RG_BURNT,RG_THICK,RG_GROVE,RG_ROCKS,RG_POND};
struct Region{int k;vec2 p;float r;};
extern const std::vector<Region> REGS;
struct Restless{int stat;vec2 p;float yaw,s,up;}; // muda de lado quando ninguém olha
struct World{
 static constexpr float HALF=352;std::vector<float> hgt;int GN=0;float gs=0;
 std::vector<Trail> trails;std::vector<Static> stat;std::vector<std::vector<uint32_t>> cells[3];std::vector<Tree> trees;std::vector<std::vector<uint32_t>> treeCell;std::vector<Item> items;std::vector<Scene> scenes;std::vector<Light> lights;std::vector<vec4> splats;std::vector<vec3> flies;
 std::vector<float> trailD;std::vector<House> houses;std::vector<Opening> ops;std::vector<Wall> walls;std::vector<Restless> restless;struct Shy{int light;vec3 p;bool off=false;};std::vector<Shy> shy;float pondY=0;
 float reg(int k,vec2 p)const; // 0..1 com borda irregular
 std::unordered_map<int,std::vector<vec4>> occ;static int ock(vec2 p){return (int)floorf(p.x/6)*4096+(int)floorf(p.y/6);}void addOcc(vec2 p,float r,float h){occ[ock(p)].push_back(vec4(p.x,p.y,r,h));} // mudas, pedras e objetos que tapam a vista
 bool screened(vec3 a,vec3 b)const;
 int inside(vec2 p,float m=0)const; // índice da construção ou -1
 std::vector<vec2> path(vec2 a,vec2 b,float r,float cell=.25f,int H=120)const;
 int terrainProto=-1;
 void build(Gfx*g); // g nulo = só simulação
 float height(vec2 p)const;vec3 normal(vec2 p)const;vec3 at(vec2 p,float up=0)const{return {p.x,height(p)+up,p.y};}
 float trail(vec2 p)const;
 std::vector<vec3> canopyMap(Gfx&g)const; // densidade das copas por m² (x), base e topo em altura absoluta (y,z)
 void gather(vec3 eye,vec3 fwd,std::vector<Draw>&out)const;
 void nearTrees(vec2 p,float r,std::vector<int>&o)const;
 bool blocked(vec3 a,vec3 b,int ignore=-1)const; // tronco ou relevo entre dois pontos
 vec2 collide(vec2 p,float r)const;
 std::vector<vec2> route(int a,int b)const;
private:
 std::vector<vec3> col;std::vector<std::vector<uint32_t>> colCell;float raw(vec2 p,bool pads=true)const;void placeHouses();float distTrail(vec2 p)const;void addCol(vec2 p,float r);
};
mat4 place(vec3 p,float yaw,float s=1,vec3 n=vec3(0,1,0));
