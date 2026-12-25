#pragma once
#include "world.hpp"
// malhas geradas em código: construções e objetos. uv guarda a direção do veio (0 y, 1 x, 2 z)
enum MT{MT_WOOD,MT_STONE,MT_METAL,MT_CLOTH,MT_STRAW,MT_N};
struct MB{std::vector<Vtx> v;std::vector<uint32_t> i;
 void quad(vec3 a,vec3 b,vec3 c,vec3 d,uint32_t col,uint32_t uv);
 void box(vec3 c,vec3 h,vec3 rgb,const mat3&r=mat3(1),float wet=0);
 void cyl(vec3 a,vec3 b,float r0,float r1,vec3 rgb,int n=12);};
struct Kit{MB m[MT_N];};
struct HouseOut{Kit k;std::vector<Opening> op;std::vector<Wall> walls;std::vector<vec3> cols;}; // coordenadas locais
void makeHouse(const House&h,uint32_t seed,HouseOut&o);
void makeProp(const char*name,Kit&k);
mat3 rotY(float a);
void makeGlove(MB&m);
