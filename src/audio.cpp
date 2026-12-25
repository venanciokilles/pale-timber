#include "audio.hpp"
#define AL_ALEXT_PROTOTYPES
#include <AL/al.h>
#include <AL/alc.h>
#include <AL/alext.h>
#include <AL/efx.h>
#include <filesystem>
#include <fstream>
#include <cstring>
static ALCdevice*dev;static ALCcontext*ctx;
bool Audio::init(bool e){if(!e)return false;dev=alcOpenDevice(0);if(!dev)return false;ALCint at[]={ALC_HRTF_SOFT,ALC_TRUE,ALC_MAX_AUXILIARY_SENDS,1,0};ctx=alcCreateContext(dev,at);if(!ctx||!alcMakeContextCurrent(ctx))return false;on=true;alDistanceModel(AL_INVERSE_DISTANCE_CLAMPED);
 if(alcIsExtensionPresent(dev,"ALC_EXT_EFX")){alGenAuxiliaryEffectSlots(1,&slot);alGenEffects(1,&eff);alEffecti(eff,AL_EFFECT_TYPE,AL_EFFECT_REVERB);alEffectf(eff,AL_REVERB_DENSITY,.9f);alEffectf(eff,AL_REVERB_DIFFUSION,.35f);alEffectf(eff,AL_REVERB_GAIN,.22f);alEffectf(eff,AL_REVERB_GAINHF,.25f);alEffectf(eff,AL_REVERB_DECAY_TIME,1.9f);alEffectf(eff,AL_REVERB_REFLECTIONS_GAIN,.06f);alEffectf(eff,AL_REVERB_REFLECTIONS_DELAY,.16f);alEffectf(eff,AL_REVERB_LATE_REVERB_GAIN,.7f);alEffectf(eff,AL_REVERB_LATE_REVERB_DELAY,.08f);alAuxiliaryEffectSloti(slot,AL_EFFECTSLOT_EFFECT,eff);alGenFilters(1,&filt);alFilteri(filt,AL_FILTER_TYPE,AL_FILTER_LOWPASS);}
 for(int i=0;i<56;i++){ALuint s;alGenSources(1,&s);if(alGetError())break;src.push_back({s,0,false,0});}return true;}
void Audio::load(const char*dir){for(auto&e:std::filesystem::directory_iterator(dir)){if(e.path().extension()!=".wav")continue;std::ifstream f(e.path(),std::ios::binary);std::vector<char> b((std::istreambuf_iterator<char>(f)),{});if(b.size()<44||memcmp(b.data(),"RIFF",4))continue;uint16_t ch=1;uint32_t sr=44100;size_t o=12;const char*d=0;uint32_t n=0;while(o+8<=b.size()){uint32_t z;memcpy(&z,&b[o+4],4);if(!memcmp(&b[o],"fmt ",4)){memcpy(&ch,&b[o+10],2);memcpy(&sr,&b[o+12],4);}else if(!memcmp(&b[o],"data",4)){d=&b[o+8];n=std::min<size_t>(z,b.size()-o-8);break;}o+=8+z+(z&1);}if(!d)continue;unsigned al=0;if(on){alGenBuffers(1,&al);alBufferData(al,ch==2?AL_FORMAT_STEREO16:AL_FORMAT_MONO16,d,n/(2*ch)*(2*ch),sr);}snd[e.path().stem().string()]={al,(float)n/(2*ch)/sr};}}
float Audio::len(const std::string&n)const{auto i=snd.find(n);return i==snd.end()?0:i->second.second;}
Audio::Src*Audio::get(int h){for(auto&s:src)if(s.id==h&&h)return &s;return nullptr;}
int Audio::start(const std::string&n,float g,float pt,bool lp,bool ps,vec3 p,float ref,float occ){auto it=snd.find(n);if(!on||it==snd.end()||!it->second.first)return 0;for(auto&s:src){ALint st;alGetSourcei(s.s,AL_SOURCE_STATE,&st);if(st==AL_PLAYING||st==AL_PAUSED)continue;s.id=next++;s.loop=lp;s.g=g;alSourcei(s.s,AL_BUFFER,it->second.first);alSourcei(s.s,AL_LOOPING,lp);alSourcef(s.s,AL_GAIN,g);alSourcef(s.s,AL_MAX_GAIN,1.5f);alSourcef(s.s,AL_PITCH,pt);alSourcei(s.s,AL_SOURCE_RELATIVE,!ps);if(!ps)p=vec3(0);alSource3f(s.s,AL_POSITION,p.x,p.y,p.z);alSourcef(s.s,AL_REFERENCE_DISTANCE,ref);alSourcef(s.s,AL_ROLLOFF_FACTOR,ps?1.1f:0.f);
  if(slot){if(ps){alFilterf(filt,AL_LOWPASS_GAIN,1.f);alFilterf(filt,AL_LOWPASS_GAINHF,1.f-.8f*occ);alSourcei(s.s,AL_DIRECT_FILTER,filt);alSource3i(s.s,AL_AUXILIARY_SEND_FILTER,slot,0,AL_FILTER_NULL);}else{alSourcei(s.s,AL_DIRECT_FILTER,AL_FILTER_NULL);alSource3i(s.s,AL_AUXILIARY_SEND_FILTER,AL_EFFECTSLOT_NULL,0,AL_FILTER_NULL);}}alSourcePlay(s.s);return s.id;}return 0;}
int Audio::play(const std::string&n,vec3 p,float g,float pt,float ref,float occ){return start(n,g,pt,false,true,p,ref,occ);}
int Audio::play2(const std::string&n,float g,float pt){return start(n,g,pt,false,false,vec3(0),1,0);}
int Audio::loop(const std::string&n,float g,bool ps,vec3 p,float ref){return start(n,g,1,true,ps,p,ref,0);}
void Audio::set(int h,float g,float pt){if(auto*s=get(h)){alSourcef(s->s,AL_GAIN,g);alSourcef(s->s,AL_PITCH,pt);}}
void Audio::move(int h,vec3 p){if(auto*s=get(h))alSource3f(s->s,AL_POSITION,p.x,p.y,p.z);}
void Audio::stop(int h){if(auto*s=get(h)){alSourceStop(s->s);s->id=0;}}
bool Audio::playing(int h){if(auto*s=get(h)){ALint st;alGetSourcei(s->s,AL_SOURCE_STATE,&st);return st==AL_PLAYING;}return false;}
void Audio::stopAll(){for(auto&s:src){alSourceStop(s.s);s.id=0;}}
void Audio::pause(bool p){for(auto&s:src){ALint st;alGetSourcei(s.s,AL_SOURCE_STATE,&st);if(p&&st==AL_PLAYING)alSourcePause(s.s);else if(!p&&st==AL_PAUSED)alSourcePlay(s.s);}}
void Audio::listener(vec3 p,vec3 f,vec3 u,vec3 v){if(!on)return;float o[6]={f.x,f.y,f.z,u.x,u.y,u.z};alListener3f(AL_POSITION,p.x,p.y,p.z);alListener3f(AL_VELOCITY,v.x*0,0,0);alListenerfv(AL_ORIENTATION,o);alListenerf(AL_GAIN,master);}
void Audio::close(){if(on){stopAll();alcMakeContextCurrent(0);alcDestroyContext(ctx);alcCloseDevice(dev);on=false;}}
