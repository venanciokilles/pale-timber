#pragma once
#include <cstdint>
#include <string>
#include <vector>
#include <glm/glm.hpp>
using namespace glm;
enum{FT_SUB,FT_MONO,FT_TITLE,FT_SERIF};
struct UI{uint32_t*b=nullptr;int W=0,H=0;std::vector<uint8_t> f;bool load(const char*p);void begin(uint32_t*buf,int w,int h);
 float k()const{return H/1080.f;}float width(const std::string&s,int font,float sc=1)const;float text(float x,float y,const std::string&s,int font,vec4 c,float sc=1,int al=0,bool shadow=true); // al 0 esq,1 centro,2 dir; coordenadas em 1080p
 void rect(float x,float y,float w,float h,vec4 c);void line(vec2 a,vec2 b,float r,vec4 c);void dot(vec2 p,float r,vec4 c);std::vector<std::string> wrap(const std::string&s,int font,float w,float sc=1)const;float cx()const{return W/k()*.5f;}
private:void px(int x,int y,vec4 c);struct Gl{int16_t x,y,w,h,ox,oy,adv;};const Gl*gl(int font)const;const uint8_t*atlas=nullptr;int aw=0,ah=0,nf=0;int size(int font)const;};
