#pragma once
#include <array>
#include <climits>
#define GLM_FORCE_DEPTH_ZERO_TO_ONE
#include <glm/glm.hpp>
#include <glm/gtc/quaternion.hpp>
#include <glm/gtc/matrix_transform.hpp>
#include <vulkan/vulkan.h>
#include <stdexcept>
#include <string>
#include <vector>
#include <cstdint>
#include <unordered_map>
using namespace glm;
struct GLFWwindow;
struct Vtx{vec3 p;uint32_t n,uv,c;};
struct Light{vec3 p;float r;vec3 c;float pad=0;};
struct Bone{char name[24];int parent;vec3 pos;};
// espelha o bloco Frame de shaders/common.glsl (layout scalar)
struct FrameU{
 vec3 pos;float tanF;vec3 right;float aspect;vec3 up;float time;vec3 fwd;uint32_t frame;
 vec3 ppos;float ptan;vec3 pright;float dt;vec3 pup;float exposure;vec3 pfwd;float fog;
 vec2 jit,pjit;ivec2 rres,ores;
 vec3 flPos;float flPow;vec3 flDir;float flCos;vec3 moonDir;float moonPow;vec3 moonCol;float amb;
 uint64_t geoms,insts,mats,lights,splats;uint32_t nLights,nSplats;
 float fear,statik,burn,fade,blood,bars,desat,weave;int ground,sky;float uiA;uint32_t reset;float projector,dof;uint64_t canopy;
 vec4 water{0};float rain=0,wetG=0,breath=0,pulse=0;vec3 wind{0};float lens=0;ivec2 prres{0}; // resolução interna do quadro anterior
};
static_assert(sizeof(FrameU)==392);
struct Proto{std::string name;uint32_t geom,count;vec3 lo,hi;VkDeviceAddress blas=0;float area=0;};
struct InstG{uint32_t geom,flags;float prev[12];};
struct Draw{int proto;mat4 m,prev;uint32_t flags=0;uint8_t mask=1;}; // flags: 1 dinâmico
struct Buf{VkBuffer b{};VkDeviceMemory m{};VkDeviceAddress a=0;uint8_t*p=nullptr;VkDeviceSize n=0;};
struct Img{VkImage i{};VkDeviceMemory m{};VkImageView v{};uint32_t w=0,h=0,mips=1;};
struct SkinSet{ // malha com ossos: saída em dois buffers alternados + BLAS atualizável
 int src;int proto;uint32_t nv;Buf out[2];Buf as,scratch;VkAccelerationStructureKHR h{};VkDeviceAddress addr=0;int cur=0;int built=0;VkDeviceAddress skin=0;uint32_t v0=0;};
struct Gfx{
 GLFWwindow*win=nullptr;VkInstance inst{};VkPhysicalDevice pd{};VkDevice dev{};VkQueue q{};uint32_t qf=0;VkSurfaceKHR surf{};VkSwapchainKHR sc{};std::vector<VkImage> scImg;std::vector<VkSemaphore> scSem;
 std::string gpuName;uint32_t W=1920,H=1080,iw=0,ih=0;float scale=.5f;void inner();bool vsync=true;float gpuMs=0,passMs[16]={};int nq[2]={0,0};
 std::vector<Proto> protos;std::vector<std::array<int,10>> lodp;Buf canB;void canopy(const std::vector<vec3>&c);std::vector<int> far;/* versão leve de capim e mudas */std::vector<int> lod;/* índice do modelo ~0 (perto); ~1 meia distância, ~2 longe */std::unordered_map<std::string,int> byName;std::vector<Bone> bones;
 bool init(GLFWwindow*w,uint32_t W,uint32_t H,bool vs);
 void loadPak(const char*path);
 int addMesh(const char*name,const std::vector<Vtx>&v,const std::vector<uint32_t>&i,int mat,uint32_t gflags);
 void loadSky(const char*path);
 int addSkin(int proto);
 void finalize();
 void setScale(float s);void resize(uint32_t w,uint32_t h);
 int proto(const std::string&n)const{auto i=byName.find(n);if(i==byName.end())throw std::runtime_error("modelo ausente: "+n);return i->second;}
 // ossos: matrizes 3x4 em linhas, por conjunto de pele; rebuild força reconstrução
 struct SkinJob{int set;const std::vector<mat4>*bones;};
 void render(FrameU&f,const std::vector<Draw>&d,const std::vector<Light>&l,const std::vector<vec4>&s,const std::vector<SkinJob>&jobs);
 uint32_t*ui=nullptr;bool uiDirty=true; // RGBA8 pré-multiplicado, W*H
 bool cachedHost=false;void grab(uint8_t*rgba);bool shot(const char*path);void wait(){vkDeviceWaitIdle(dev);}
 // solo com relevo real: ladrilhos gerados na GPU em volta da câmera
 static const int RN=160,RT=7;struct Tile{int proto=-1;Buf as;VkAccelerationStructureKHR h{};ivec2 key{INT32_MIN};};std::vector<Tile> tiles;Buf tileScr;int terrain=-1,terrainN=0;void addRelief(int terrain,int n,int mat);void relief(VkCommandBuffer c,vec3 pos,int budget);
 int ground=0; // primeiro material de solo; +4 é a casca; os das criaturas começam em +5
 int addMat(int like,uint32_t flags,float rough){Mat m=mats[like];m.flags=flags;m.rough=rough;mats.push_back(m);return mats.size()-1;}
 int skyTex=0;std::vector<SkinSet> skins;
public:
 struct Geom{uint64_t v,i,pv,rv;uint32_t mat,flags;};struct Mat{int alb,nrm;uint32_t flags;float rough,scale;};
 struct GInfo{uint32_t nv,ni;bool opaque;};
 std::vector<Geom> geoms;std::vector<GInfo> ginfo;std::vector<Mat> mats;std::vector<Img> texs;std::vector<Buf> bufs;std::vector<std::pair<VkDeviceAddress,uint32_t>> skinSrc; // por geom
 Buf geomB[2],matB,stage;VkCommandPool pool{};VkCommandBuffer cmd[2]{},once{};VkFence fence[2]{};VkSemaphore acq[2]{};uint32_t fi=0,frameNo=0;
 VkDescriptorSetLayout dsl{};VkDescriptorPool dp{};VkDescriptorSet ds[2]{};VkPipelineLayout pl{},plS{};std::unordered_map<std::string,VkPipeline> pipe;VkSampler smR{},smC{};
 Buf frB[2],inB[2],asB[2],ltB[2],spB[2],bnB[2],uiB[2],tlB[4],tlS[4];VkAccelerationStructureKHR tl[4]{};Img im[24];VkQueryPool qp{};float tsPeriod=1;bool scBad=false;int uiPend=0;
 static const uint32_t MAXI=60000;
 Buf mk(VkDeviceSize n,VkBufferUsageFlags u,bool host);void freeB(Buf&);Img mkImg(uint32_t w,uint32_t h,VkFormat f,uint32_t mips,VkImageUsageFlags u);void freeI(Img&);
 void begin1();void end1();void up(Buf&dst,VkDeviceSize off,const void*p,VkDeviceSize n);int texture(const void*p,uint32_t w,uint32_t h,VkFormat f,uint32_t bpp);
 void makeImages();void makeSwap();VkPipeline comp(const char*n,VkPipelineLayout l);void barrier(VkCommandBuffer c);uint32_t memType(uint32_t bits,VkMemoryPropertyFlags f);void blasInfo(int proto,std::vector<VkAccelerationStructureGeometryKHR>&g,std::vector<VkAccelerationStructureBuildRangeInfoKHR>&r,VkDeviceAddress vOverride);
};
