CXX=g++
CXXFLAGS=-std=c++20 -O2 -march=native -g1 -Wall -Wno-missing-field-initializers -Wno-unused-function -Wno-misleading-indentation -fopenmp -DGLM_ENABLE_EXPERIMENTAL
LIBS=-fopenmp -lglfw -lvulkan -lopenal -lpthread
SH=$(patsubst shaders/%.comp,build/%.spv,$(wildcard shaders/*.comp))
OBJ=$(patsubst src/%.cpp,build/%.o,$(wildcard src/*.cpp))
.PHONY: all win clean
all: pale-timber $(SH)
build/%.spv: shaders/%.comp shaders/common.glsl shaders/ground.glsl shaders/light.glsl shaders/trace.glsl | build
	glslc -O --target-env=vulkan1.3 $< -o $@
build/%.o: src/%.cpp $(wildcard src/*.hpp) | build
	$(CXX) $(CXXFLAGS) -c $< -o $@
pale-timber: $(OBJ)
	$(CXX) $^ -o $@ $(LIBS)
build: ; mkdir -p build
clean: ; rm -rf build pale-timber
# versão Windows (mingw-w64): make win WINLIBS=pasta com inc/ e lib/
WCXX=x86_64-w64-mingw32-g++
WFLAGS=-std=c++20 -O2 -march=x86-64-v3 -mtune=generic -Wa,-muse-unaligned-vector-move -Wall -Wno-missing-field-initializers -Wno-unused-function -Wno-misleading-indentation -Wno-unknown-pragmas -fopenmp -DGLM_ENABLE_EXPERIMENTAL -I$(WINLIBS)/inc
WOBJ=$(patsubst src/%.cpp,build/win/%.o,$(filter-out src/film.cpp,$(wildcard src/*.cpp)))
build/win/%.o: src/%.cpp $(wildcard src/*.hpp)
	@mkdir -p build/win
	$(WCXX) $(WFLAGS) -c $< -o $@
build/win/icone.o: tools/windows/icone.rc tools/windows/icone.ico
	@mkdir -p build/win
	x86_64-w64-mingw32-windres -I tools/windows $< $@
build/win/PaleTimber.exe: $(WOBJ) build/win/icone.o
	$(WCXX) $^ -o $@ -static -fopenmp -mwindows -s -Wl,--stack,33554432 -L$(WINLIBS)/lib -lglfw3 -lvulkan-1 -l:libOpenAL32.dll.a -lgdi32 -luser32 -lshell32
win: build/win/PaleTimber.exe $(SH)
