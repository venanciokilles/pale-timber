#include "plat.hpp"
#include <cstdio>
#include <stdexcept>
#include <string>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
MapFile::MapFile(const char*path){HANDLE f=CreateFileA(path,GENERIC_READ,FILE_SHARE_READ,0,OPEN_EXISTING,FILE_FLAG_SEQUENTIAL_SCAN,0);LARGE_INTEGER z{};if(f==INVALID_HANDLE_VALUE||!GetFileSizeEx(f,&z)){if(f!=INVALID_HANDLE_VALUE)CloseHandle(f);throw std::runtime_error(std::string("não consegui abrir ")+path);}
 HANDLE m=CreateFileMappingA(f,0,PAGE_READONLY,0,0,0);CloseHandle(f);if(m){p=(const uint8_t*)MapViewOfFile(m,FILE_MAP_READ,0,0,0);CloseHandle(m);}n=(size_t)z.QuadPart;if(!p)throw std::runtime_error(std::string("não consegui ler ")+path);}
MapFile::~MapFile(){if(p)UnmapViewOfFile(p);}
void platFail(const char*m){fprintf(stderr,"%s\n",m);fflush(stderr);if(GetEnvironmentVariableA("PT_SEM_JANELA",0,0))return;std::wstring w(MultiByteToWideChar(CP_UTF8,0,m,-1,0,0),L'\0');MultiByteToWideChar(CP_UTF8,0,m,-1,w.data(),(int)w.size());MessageBoxW(0,w.c_str(),L"Pale Timber",MB_OK|MB_ICONERROR|MB_SETFOREGROUND);}
bool platInit(){std::wstring e(32768,L'\0');DWORD k=GetModuleFileNameW(0,e.data(),(DWORD)e.size());e.resize(k);size_t b=e.find_last_of(L"\\/");if(b!=std::wstring::npos)SetCurrentDirectoryW(e.substr(0,b).c_str());
 if(GetFileAttributesA("assets\\world.pak")==INVALID_FILE_ATTRIBUTES){platFail("Não achei a pasta \"assets\" ao lado do jogo.\n\nExtraia o arquivo zip inteiro para uma pasta e abra o PaleTimber.exe de dentro dela.");return false;}
 if(!LoadLibraryA("vulkan-1.dll")){platFail("O Vulkan não está instalado.\n\nAtualize o driver da sua placa de vídeo no site da NVIDIA, AMD ou Intel e tente de novo.");return false;}
 return true;}
#else
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
MapFile::MapFile(const char*path){int fd=open(path,O_RDONLY);struct stat st;if(fd<0||fstat(fd,&st))throw std::runtime_error(std::string("não consegui abrir ")+path);void*m=mmap(0,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);close(fd);if(m==MAP_FAILED)throw std::runtime_error(std::string("não consegui ler ")+path);p=(const uint8_t*)m;n=st.st_size;}
MapFile::~MapFile(){if(p)munmap((void*)p,n);}
void platFail(const char*m){fprintf(stderr,"%s\n",m);}
bool platInit(){return true;}
#endif
