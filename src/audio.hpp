#pragma once
#include <glm/glm.hpp>
#include <string>
#include <unordered_map>
#include <vector>
using namespace glm;
struct Audio{bool on=false;float master=1;std::unordered_map<std::string,std::pair<unsigned,float>> snd;
 bool init(bool enable);void load(const char*dir);float len(const std::string&n)const;
 int play(const std::string&n,vec3 p,float gain=1,float pitch=1,float ref=2.5f,float occl=0); // posicional
 int play2(const std::string&n,float gain=1,float pitch=1);                    // na cabeça do jogador
 int loop(const std::string&n,float gain,bool pos=false,vec3 p=vec3(0),float ref=2.f);void set(int h,float gain,float pitch=1);void move(int h,vec3 p);void stop(int h);bool playing(int h);void stopAll();void pause(bool p);
 void listener(vec3 p,vec3 f,vec3 u,vec3 v);void close();
private:struct Src{unsigned s;int id;bool loop;float g;};std::vector<Src> src;int next=1;Src*get(int h);int start(const std::string&n,float g,float pt,bool loop,bool pos,vec3 p,float ref,float occl);unsigned slot=0,eff=0,filt=0;};
