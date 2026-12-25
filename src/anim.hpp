#pragma once
#include "world.hpp"
struct Pose{ // tudo no espaço do monstro (z = frente), exceto quando indicado
 float hip=0,hipZ=0,lean=.10f,side=0,twist=0;float headP=0,headY=0,headR=0,jaw=0;
 vec3 hand[2]={{.42f,.78f,.10f},{-.42f,.78f,.10f}};vec3 elbow[2]={{.35f,0,-1},{-.35f,0,-1}};vec3 wrist[2]={vec3(0),vec3(0)};float curl[2]={.35f,.35f},spread[2]={.15f,.15f};
 vec3 foot[2]={{.10f,.085f,0},{-.10f,.085f,0}};
};
Pose lerpP(const Pose&a,const Pose&b,float t);
Pose poseStand(),poseTree(int variant),posePeek(float side),poseStalk(),poseLoom(),poseCrouch();
struct Monster{
 static constexpr float K=.86f; // escala do corpo: cerca de 2,2 m em pé
 vec3 pos{0};float yaw=0;Pose p;std::vector<mat4> bones;mat4 world{1},prevW{1};vec3 plant[2];float step[2]={1,1};vec3 from[2],to[2];bool planted=false;float lift=0;float phase=0;vec3 vel{0};vec3 handW[2],headW;float gw[2]={0,0};vec3 gF[2],gN[2]; // garra: direção dos dedos e da superfície agarrada
 
 const std::vector<Bone>*rest=nullptr;int nb=49;bool footfall=false;vec3 footP;
 void feet(const World&w,float dt,bool snap=false);void solve(float t);int ix(const char*n)const;mat4 handM[2];
};
enum{VP_ARML,VP_ARMR,VP_LEGL,VP_LEGR,VP_TORSO,VP_HEAD,VP_GUTS,VP_N};
struct Victim{ // corpo da vítima: 15 ossos; membros podem estar soltos
 std::vector<mat4> bones;const std::vector<Bone>*rest=nullptr;int off=49;mat4 body{1};float bend=0,headP=0,headY=0,headR=0;vec3 hand[2],foot[2];vec3 hv[2]={},fv[2]={};bool armOff[2]={},legOff[2]={};mat4 armM[2],legM[2];bool headOff=false;mat4 headM{1};mat4 guts{1};float limp=0;
 vec3 shoulder(int s)const;vec3 hip(int s)const;void swing(float dt,float ground);void solve();
};
struct Drop{vec3 p,v;float r,life;bool alive=true;};
struct Gore{std::vector<Drop> d;std::vector<vec4> splats;Rng R{77};void spray(vec3 p,vec3 dir,int n,float sp,float spread,float size);void step(float dt,const World&w);void clear(){d.clear();splats.clear();}};
