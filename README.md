# Pale Timber

Terror psicológico em primeira pessoa. Outubro de 1974: Elias Ward entra na Reserva Blackpine atrás de uma equipe de filmagem desaparecida.
Vozes em inglês, legendas em português. Contém violência extrema e mutilação. Use fones de ouvido.

![A mata à noite](imagens/github-mata.jpg)

## Baixar

O jogo pronto para Windows está em [Releases](https://github.com/venanciokilles/pale-timber/releases/latest): baixe `PaleTimber-Windows.zip`, extraia tudo e abra `PaleTimber.exe`. Precisa de placa com ray tracing (NVIDIA RTX, AMD RX 6000 ou mais nova, ou Intel Arc), de preferência com 8 GB.

No Linux, compile o código (veja "Compilar e testar") e copie a pasta `assets` de dentro desse mesmo zip para a pasta do projeto. Os modelos, texturas e sons são grandes demais para o repositório.

## Jogar

`./jogar.sh` abre em tela cheia. `./jogar.sh --window` abre em janela.

| Tecla | Ação |
|---|---|
| W A S D, mouse | andar, olhar |
| Shift | correr (cansa e faz barulho) |
| Ctrl ou C | abaixar |
| F | lanterna |
| E | pegar, ler, usar |
| Tab ou M | mapa |
| Esc | pausa |
| F11 | alternar tela cheia |
| Espaço | pular a cena de captura |

## Objetivo

1. Encontre os 6 rolos de filme.
2. Ache o fusível e as 3 baterias e leve tudo à torre.
3. Mantenha o rádio ligado até a resposta chegar.
4. Vá até o portão sul. Não olhe para trás.

Há 8 fitas, 12 páginas de diário e 10 achados. Uma das fitas muda o final.

## Dificuldades

Documentário, Longa-metragem, Filme perdido e Um só rolo (uma vida).

## Compilar e testar

Precisa de g++, glslc, GLFW, GLM, Vulkan com ray query e OpenAL. `make -j8` compila.

- `./pale-timber --sim` mede a rota direta com um robô; `--sim --full` mede a exploração completa.
- `./pale-timber --window --bench 20` mede o desempenho.
- `./pale-timber --headless --size 1920 1080 --perf .45 3` mostra quanto cada etapa gráfica custa.

## Desempenho

Em **Opções > Imagem**, a opção escolhida é o teto da resolução interna. Se a cena pesar, a resolução cede sozinha para tentar ficar acima de 60 quadros por segundo; "Automática" mira perto de 90. **Balanço da câmera** (0 a 150%) regula o movimento do corpo.
As árvores têm versões por distância em `assets/lod.pak` e o monstro em `assets/monster_lod.pak`. Se mudar os modelos, refaça com `tools/bake_lod.py` e `tools/bake_monster_lod.py` (instruções no início de cada arquivo).
As malhas atuais de árvores, capim e mudas (com menos polígonos) saem de `tools/bake_fast.py`, que roda depois do `bake_lod.py`; as etapas estão no início do arquivo.
A suavização de bordas fica em `shaders/taa.comp` e o grão, a nitidez e a poeira em `shaders/post.comp`. `./pale-timber --bench 12 --window --q 4 --at X Z` mede quadros num ponto do mapa e mostra quanto cada etapa custa (`--q 0` automática, `4` máxima; `--rain .9` força chuva).
- `./pale-timber --test-save` confere o salvamento.

O progresso fica em `save.dat` e as opções em `options.dat`.

## Trailer

`pale-timber-trailer.mp4` (1080p, em [Releases](https://github.com/venanciokilles/pale-timber/releases/latest)) e `trailer/pale-timber-trailer-leve.mp4` (720p, para compartilhar). Tudo foi filmado no próprio jogo. Para refazer:

- `tools/trailer/tomadas.txt`: câmera, luz e monstro de cada tomada. Grave com `./pale-timber --headless --scale 1 --film tools/trailer/tomadas.txt PASTA [nomes]` (acrescente `--still` para só um quadro de teste).
- `tools/trailer/tempo.py`: ordem dos cortes, falas e legendas.
- `python3 tools/trailer/trilha.py trilha.wav` gera o som e `python3 tools/trailer/montar.py PASTA trilha.wav saida.mp4` monta o vídeo.

## Windows

O zip pronto está em [Releases](https://github.com/venanciokilles/pale-timber/releases/latest). Para gerar o executável de novo: `make win WINLIBS=pasta` (mingw-w64), onde a pasta tem `inc/` (cabeçalhos do GLFW, OpenAL Soft, GLM e Vulkan) e `lib/` (`libglfw3.a`, `libOpenAL32.dll.a`, `libvulkan-1.a`). O que muda entre os sistemas está em `src/plat.cpp`.

## Créditos

- Modelos e texturas da natureza: [Poly Haven](https://polyhaven.com) (CC0).
- Vozes e parte dos sons: [ElevenLabs](https://elevenlabs.io).
- Bibliotecas: GLFW, GLM e OpenAL Soft (LGPL). Os textos das licenças vão na pasta `licencas` do zip.
