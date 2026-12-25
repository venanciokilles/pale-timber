#pragma once
#include <cstddef>
#include <cstdint>
// o pouco que muda entre Linux e Windows
struct MapFile{const uint8_t*p=nullptr;size_t n=0;explicit MapFile(const char*path);~MapFile();MapFile(const MapFile&)=delete;MapFile&operator=(const MapFile&)=delete;};
bool platInit();             // vai para a pasta do jogo e confere o driver de vídeo; falso = não dá para jogar
void platFail(const char*m); // mostra o erro ao jogador
