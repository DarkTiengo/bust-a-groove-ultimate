# Notas de desenvolvimento

Para instalar e jogar, veja o [README](../README.pt-BR.md). As capturas citadas
aqui ficam só na máquina de quem as gerou, pois são imagens do jogo.

Este diretório contém a imagem norte-americana de **Bust A Groove 2** para
PlayStation, não o código-fonte do jogo. O objetivo é criar um port Linux que
preserve o ritmo e a precisão dos comandos. A primeira meta jogável é completar
uma música. A imagem do primeiro jogo também está disponível localmente; a
recompilação isolada e o primeiro experimento com HAMM estão em [bag1/README.md](../bag1/README.md).

## Estado verificado

- Disco `MODE2/2352`, uma trilha, 260.379 setores; SHA-256 da imagem:
  `b0384d6210808da733275f3909947ac990ee13e73748df51cdf8ac7b70814d30`.
- Executável `SLUS_011.59` no formato `PS-X EXE`, entrada `0x80038270`.
- `BUST2.BIN`: 501 entradas `DF2_` válidas, sendo 494 `DFS_`, 5 `DBI_` e
  2 `BPE_`. Os `DFS_` contêm 1.467 recursos indexados; 750 têm assinatura TIM.
- O decodificador de prévia leu 712 imagens TIM desenháveis. As outras 38 são
  blocos de paleta sem pixels. O disco também contém 24 arquivos de áudio XA
  de evento, quatro XA adicionais e um vídeo STR de abertura.

O manifesto [analysis/disc_manifest.json](../analysis/disc_manifest.json) contém
apenas metadados: offsets, tamanhos, assinaturas e nomes do sistema de arquivos.
Nenhum recurso do jogo foi copiado para o projeto.

## Ferramentas locais

```bash
python3 tools/inspect_disc.py 'Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue' \
  scan --output analysis/disc_manifest.json
python3 -m unittest discover -s tests -v
```

Para inspecionar um recurso TIM localmente, sem acrescentá-lo ao projeto:

```bash
python3 tools/inspect_disc.py 'Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue' \
  extract 0 --child 0 --output /tmp/bag2-first.tim
python3 tools/tim_to_png.py /tmp/bag2-first.tim /tmp/bag2-first.png
```

Os formatos `DF2_/DFS_` e `BPE_` estão descritos no
[PSX-SPX](https://psx-spx.consoledev.net/dev/ps1/cdr/cdromfileformats/archives/).
O extrator lê apenas setores ISO Form 1; áudio XA e vídeo STR não são tratados
como arquivos comuns de 2.048 bytes por setor. Os arquivos `BPE_` ainda não
são descomprimidos.

## Port Linux: estado atual

O [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp) está baixado
em `psxrecomp/` e fixado na revisão registrada em
[framework_pins.txt](../framework_pins.txt). O projeto foi configurado em
[game.toml](../game.toml) e [CMakeLists.txt](../CMakeLists.txt), pois o script
`tools/new_project_layout/setup_project.sh` citado na documentação do framework
não existe nesta revisão. O probe do framework encontrou 632 sementes de função
e a geração produziu 79 arquivos C a partir do executável `SLUS_011.59`.

O build Linux terminou e criou `build-release/Bust_A_Groove_2_Recompiled`.
Um teste sem janela avançou além da BIOS até a demonstração de combate: o
contador superou 7.000 quadros e uma captura local mostrou personagens,
cenário e placar. O backend OpenGL também inicializou na GPU local com resolução
interna 4×. Nele, o mixer processou áudio XA e entregou amostras não nulas ao
dispositivo a 44,1 kHz, com zero underruns no trecho observado. Houve 71.366
frames de áudio descartados no início da sessão; o contador não aumentou entre
os quadros 437 e 2.790. É preciso determinar seu
efeito na sincronização antes de afirmar precisão musical.

O roteiro [tests/stage1_smoke.input](../tests/stage1_smoke.input) confirmou
visualmente o caminho `1 Player Game → Heat → Normal → Stage 1`. Rode
`tools/smoke_stage1.sh` em uma sessão gráfica para reproduzir a captura; a
imagem `analysis/stage1_smoke/frame_006550.png` mostra a primeira fase com
Heat e o adversário. O teste encerra no quadro 6.850; ele verifica navegação e
carga da fase. `tools/smoke_stage1.sh --long` executa a música inteira: a
captura do quadro 14.250 mostra a tela “You Lose”, esperada sem comandos de
dança. (Os quadros eram 750 maiores antes do pulo dos logotipos; veja abaixo.)

**Sem logotipos na abertura.** O jogo começa direto no vídeo de abertura: um
`[[recompiler.patch]]` em [game.toml](../game.toml) (`skip-company-logos`) troca
o próximo estado que o boot grava em `0x80060CC0` de 2 (logotipos ENIX, METRO,
Frame Graphics e east west japan) para 4 (vídeo de abertura), que ficam no
mesmo overlay. Isso economiza cerca de 12,5 s (750 quadros). O vídeo de abertura
e a tela título seguem intactos. Para restaurar os logotipos, remova o bloco e
rode `generate` e `rebuild` novamente.

Para reproduzir a preparação em outra máquina Linux com CMake, Ninja,
compilador C/C++ e SDL3:

```bash
git clone --recurse-submodules https://github.com/RetroPortingToolKit/psxrecomp.git psxrecomp
git -C psxrecomp checkout 3b68616cb5ae6cf61b8530edaf317006d41115aa
git -C psxrecomp submodule update --init --recursive
git -C psxrecomp apply ../patches/psxrecomp-ascii-patch.diff
git -C psxrecomp apply ../patches/psxrecomp-hd-menu-upload.diff
git -C psxrecomp apply ../patches/psxrecomp-2d-widescreen-art.diff
git -C psxrecomp apply ../patches/psxrecomp-postfx-lighting.diff
git -C psxrecomp apply ../patches/psxrecomp-hd-composition-cache.diff
git -C psxrecomp apply ../patches/psxrecomp-hd-page-priority.diff
git -C psxrecomp apply ../patches/psxrecomp-couch-launcher.diff
git -C psxrecomp apply ../patches/psxrecomp-postfx-emitters.diff
git -C psxrecomp apply ../patches/psxrecomp-render-thread-exit.diff
git clone https://github.com/RetroPortingToolKit/recomp-ui.git recomp-ui
git -C recomp-ui checkout 5c4af8d103678a9a21ed56abc5351fed6353cfd8
git -C recomp-ui apply ../patches/recomp-ui-couch-launcher.diff
bash psxrecomp/tools/ci/vendor_deps.sh psx_libwebp
python3 psxrecomp/tools/new_project_layout/probe_disc.py \
  'Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue' \
  --write-game-toml game.toml --write-seeds seeds/ghidra_funcs.txt \
  --disc-rel 'Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue' \
  --out-dir disc --players 2 --display-name 'Bust A Groove 2'
python3 psxrecomp/psxrecomp_cli.py generate --config game.toml \
  --project-root . --disc 'Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue'
CMAKE_BUILD_PARALLEL_LEVEL=2 python3 psxrecomp/psxrecomp_cli.py rebuild \
  --config game.toml --project-root . --build-dir build-release \
  --no-pgo --no-toolchain-download
# Menus traduzidos em imagem e teclas do teclado nos ícones
# (requer ImageMagick e Liberation Sans):
python3 tools/translate_images.py
python3 tools/keyboard_prompts.py
```

Para abrir o executável com o disco local:

```bash
./build-release/Bust_A_Groove_2_Recompiled --no-launcher \
  --game "$PWD/game.toml" --renderer opengl \
  --disc 'Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue'
```

O teste sem janela usa `--headless --renderer software`; seu contador de quadros
não mede a cadência da apresentação na janela. O OpenGL apresentou o jogo na
cadência original de 59,94 Hz num monitor de 165 Hz.

## Opções de vídeo, geometria 3D e idioma

O build inclui a interface do [Recomp UI](https://github.com/RetroPortingToolKit/recomp-ui)
(revisão em [framework_pins.txt](../framework_pins.txt)) e o runtime com PGXP.
Sem `--no-launcher`, o executável abre um launcher com resolução interna,
tamanho da janela, tela cheia, filtros e idioma. Durante o jogo, o menu do
runtime oferece resolução interna, escala da janela, **PGXP precision**,
antialiasing, filtro CRT, suavização, filtragem de textura e dithering.

```bash
./build-release/Bust_A_Groove_2_Recompiled \
  --game "$PWD/game.toml" --disc 'Bust A Groove 2 (USA)/Bust A Groove 2 (USA).cue'
```

**Geometria 3D.** `[video] geometry_correction = true` em [game.toml](../game.toml)
ativa o PGXP por padrão: os vértices dos modelos deixam de “tremer” e as
texturas usam correção de perspectiva. `tools/compare_geometry.py --geom 0|1`
captura a mesma fase em 4× com a correção desligada ou ligada. Com ela ligada,
362.401 triângulos saíram com posição precisa, 13 mistos e 2.739 nativos
(>99% corrigidos) naquela fase. A auditoria adicional de Capoeira × Hiro
comparou PGXP ligado,
desligado e
4:3 no mesmo quadro. As
silhuetas dos personagens permanecem equivalentes: trocar PGXP ou widescreen
não repara a malha ou a animação original. Detalhes e próximos passos estão em
analysis/geometry_consistency_audit.md.

**Tela cheia.** `./jogar.sh` abre o jogo direto em tela cheia sem bordas
(`--janela` para janela, `--exclusivo` para tela cheia exclusiva). O executável
aceita `--fullscreen`, `--exclusive-fullscreen` e `--windowed`, que valem só
naquela execução e têm prioridade sobre `settings.toml` e o launcher. A escolha
permanente fica no launcher (Settings › Display › Fullscreen) ou no menu do
jogo; Alt+Enter alterna durante a partida.

**Widescreen 16:9 nativo.** O mod **Widescreen 16:9** (Mods › Visual, ligado
por padrão) desenha as fases 3D numa tela 16:9 de verdade: a câmera mostra
mais cenário dos lados, sem esticar nem cortar a imagem. Os menus 2D em 512
pixels ocupam a largura 16:9 por esticamento em alta resolução. Isso evita
barras e emendas visíveis em imagens laterais geradas. Os vídeos mantêm a
proporção original. O runtime
separa as cenas 2D das fases 3D pelas projeções da GTE (`[widescreen]
gte_game_mode` em [game.toml](../game.toml)). A arte lateral experimental do menu
principal e da seleção de Heat está em
[assets/widescreen/scene_outpaint_atlas.png](../assets/widescreen/scene_outpaint_atlas.png)
e pode ser ativada com `PSX_2D_MENU_OUTPAINT=1`; nesses dois casos o centro
original fica em 4:3. Use `PSX_2D_MENU_STRETCH=0` para preservar as barras
originais nos demais menus. Requer OpenGL. Para voltar ao 4:3 original,
desligue o mod no launcher (abra o executável sem `--no-launcher`). O CMake
copia o atlas para o build; as fontes editáveis ficam em
`assets/widescreen/source/`.
Capturas para comparação: menu esticado,
Heat esticado e
Heat com arte lateral experimental.

O plugin ([src/bag2_widescreen.c](../src/bag2_widescreen.c)) também corrige o
piso: cada cenário desenha o chão como uma grade de ladrilhos e descarta os
que ficam inteiros fora da tela 4:3 (X < 0 ou X ≥ 512), o que deixava faixas
pretas nas bordas da visão larga. Os overlays dos cenários são relocáveis e
carregados em endereços do heap, então o plugin reconhece a sequência exata
de instruções desse teste na RAM (ela aparece uma vez em cada um dos dez
overlays de cenário do `BUST2.BIN`, e em nenhum outro lugar do disco) e
anula os dois desvios de descarte. A GPU recorta o que cai fora da área de
desenho. Validado na fase 1 (1 jogador) e no treino (cenário de Heat). O
placar e as linhas de comando ficam nas posições originais, na área central.

**QHD/4K e texturas.** `./jogar.sh --qhd` renderiza internamente a 1440 linhas
(6× no modo PS1 de 320×240); `./jogar.sh --4k` usa 2160 linhas (9×).
O padrão atual usa texturas sem filtro e sem FXAA; as artes redesenhadas e a
resolução interna alta fornecem a nitidez. Os perfis mantêm a proporção original
4:3 quando o mod widescreen está desligado. Com `--janela`, configure o
tamanho físico da janela no launcher; a resolução interna pode ser maior que
ela. A opção **Texture filtering** no menu Display permite alterar isso.
Escolha uma resolução menor se a cadência da música cair.

**Desempenho da luta.** A thread de renderização OpenGL fica ligada por padrão.
`./jogar.sh` permite apenas um quadro pendente (`PSX_RENDER_THREAD_FRAMES=1`)
para preservar a resposta visual dos comandos. No replay da fase 1, 500 quadros
de emulação passaram de 5,68 s sem a thread para 3,87 s com ela, no mesmo
pacote HD e em 4×. A imagem capturada no quadro 10000 foi idêntica pixel a
pixel. A execução em tempo real até esse quadro manteve cerca de 59,9 Hz na
emulação e cerca de 30 quadros apresentados por segundo na luta. Os detalhes
estão em analysis/performance_render_thread/README.md.
Para desativar a thread apenas em uma execução, use
`PSX_RENDER_THREAD=0 ./jogar.sh`.

O runtime oferece **HD Texture Packs** em Mods. Para criar um pacote local a
partir das texturas realmente utilizadas:

1. Ative **HD Texture Packs**, deixe **Load replacements** desligado e **Dump
   textures** ligado. Abra o jogo, visite as telas/fases desejadas e saia.
2. Em **Texture pack folder › Open folder**, copie/calcule o caminho do pacote
   (normalmente `build-release/mods/texture-packs/SLUS-01159`). Com ImageMagick:

   ```bash
   python3 tools/upscale_texture_pack.py \
     build-release/mods/texture-packs/SLUS-01159/dumps \
     build-release/mods/texture-packs/SLUS-01159/replacements --scale 2
   ```

3. Ligue **Load replacements**, desligue **Dump textures** e reinicie com OpenGL.
   Os arquivos ficam no diretório local de build, ignorado pelo git. Para
   refazer os mesmos arquivos após editar/capturar mais, acrescente `--force`.

Para contornos mais definidos em atlas de letras e textos de menu, use o
filtro xBR 4× com FFmpeg. `--match` limita a alteração a um conjunto de nomes;
os outros arquivos mantêm o redimensionamento anterior:

```bash
python3 tools/upscale_texture_pack.py \
  build-release/mods/texture-packs/SLUS-01159/dumps \
  build-release/mods/texture-packs/SLUS-01159/replacements \
  --scale 4 --filter XBR --force \
  --match 'texupload-P4-0A12DA7F2427B35A-*' \
  --match 'texupload-P4-864A015C1DC36296-*' \
  --match 'texupload-STP4-8DF7706D4D24834C-*' \
  --match 'texupload-STP4-903BC5ED856788FB-*'
```

O script mantém o nome de cada textura e o tipo de transparência usado pelo
PlayStation. O redimensionamento reduz serrilhado e melhora a apresentação
em QHD/4K, mas **não inventa detalhe**: para arte genuinamente nova, edite ou
substitua cada PNG em `replacements`. Cenas ainda não visitadas, vídeos STR,
fundos copiados diretamente à VRAM e qualquer textura sem substituição mantêm
a arte original. É possível desligar o mod a qualquer momento.

Validação local: foram geradas 583 substituições a partir das texturas
capturadas, incluindo 337 peças adicionais de menus, fontes e retratos. Para
reduzir uso de memória em alta resolução, 574 usam 2× e nove atlas de menus e
fontes usam xBR 4× com transparência preservada. O runtime carregou as 583
sem erro em OpenGL, usando 108,7 MiB na pré-carga (o pacote anterior, todo
em 4×, usava 423,7 MiB). Em QHD, seu
diagnóstico registrou 2.880 desenhos que aplicaram substituições durante a
execução, e a captura da seleção de personagem foi concluída a 1920×1440.

**Remaster de arte 2D (primeiro lote).** Nove retratos da seleção foram
redesenhados com o personagem e o recorte originais como referência e
instalados em 6× com transparência. A [documentação do remaster](../assets/remaster/README.md)
explica os arquivos, o manifesto, a instalação e como continuar nas outras
partes do jogo. Depois da nova captura da seleção, o pacote local passou a
596/596 texturas capturadas com substituição: nove retratos novos em 6×, nove
atlas em xBR 4× e 578 texturas em 2×. O runtime carregou 596/596 imagens em
154,7 MiB sem falhas e gerou uma captura QHD da seleção
e uma montagem dos personagens.
A contagem é das cenas visitadas, ainda não da campanha completa.

**Interface remasterizada (segundo lote).** O [manifesto de UI](../assets/remaster/ui_manifest.json)
associa dez desenhos vetoriais em 6× e quatro ampliações originais do menu em 4× a 15 texturas de títulos, opções, ícones, painéis,
ponteiro e marcadores. Os nomes dos personagens usam as letras originais
ampliadas a 6×, inclusive nos sete atlas compartilhados de VRAM. O menu principal foi testado com a
seleção passando por todas as opções. A captura QHD da seleção
mostra o resultado e a montagem da navegação
mostra as variantes clara e escura das opções. O painel de comandos
e o título da tela de opções
também foram validados. Agora são 631/631 texturas capturadas com
substituição; a pré-carga ficou em cerca de 225 MiB sem erros. A
captura QHD da seleção
confirma o nome original ampliado do Capoeira.
As estatísticas usam a página original ampliada a 6×, preservando os recortes
de largura variável do jogo. As opções
internas dessa tela também mantêm a fonte original, pois são desenhadas por
um caminho de VRAM ainda sem substituição em alta resolução.

**Tela inicial remasterizada.** O [logotipo e a arte lateral](../assets/remaster/title_manifest.json)
foram redesenhados a 6× e substituídos nas mesmas regiões do jogo. A
captura da tela inicial
confirma que as duas metades do logotipo se encontram sem emenda e que a
navegação traduzida continua legível. O procedimento de reconstrução está em
[assets/remaster/README.md](../assets/remaster/README.md). Para os futuros cenários,
o remaster prevê parallax em camadas de fundo, sem deslocar os dançarinos ou
alterar a sincronização da música.

**Primeiro lote do cenário.** A discoteca da primeira luta recebeu 43
substituições de textura em 4×. As seis cores dos ladrilhos do piso e as luzes
dos degraus foram redesenhadas; 32 materiais de móveis, plantas, refletores e
painéis foram ampliados por interpolação. A
comparação QHD do piso
mostra a mudança dentro da luta.
O parallax entre piso, móveis e fundo vem das posições 3D originais e da câmera
do jogo, sem shader adicional. As três faixas vetoriais de quatro ladrilhos do
lote anterior não são as texturas do piso visível na luta. Reconstrução e instalação em
[assets/remaster/README.md](../assets/remaster/README.md).

**Objetos e outros palcos.** O lote seguinte reúne 19 texturas em 4×: sofás e
mesas da discoteca, madeira de outro palco e materiais industriais. A
comparação da jaula
confirma a grade do piso e o sinalizador dentro da luta; as barras e os painéis
grandes ainda precisam de mapeamento adicional. Os materiais de madeira e
concreto estão instalados, mas ainda não foram confirmados numa captura de seu
palco. Antes do novo fundo, o pacote mantinha 631 substituições e usava
226,4 MiB pré-carregados.

**Estúdio da Kitty-N.** O fundo de cogumelos era um atlas de 16 partes de
64 × 44 pixels. A arte foi reconstruída como uma cena única em alta resolução e
recortada de volta nas mesmas posições. A
comparação durante a luta
mostra a mudança sem emendas entre as partes. Com esse fundo, o pacote mantém
631 substituições e usa 228,5 MiB pré-carregados. O fundo continua no plano
original do palco, sem alterar a câmera, a geometria ou a sincronização.

**Equipamentos de estúdio e Sushi Planet.** Treze atlas adicionais em 4×
detalham a câmera de TV, o monitor, as estruturas metálicas, as luzes e as
placas do estúdio. A porta de madeira desse lote pertence a outro cenário e
ainda não foi localizada numa luta. A comparação da
câmera e monitor
mostra melhoria discreta, sem deslocamento dos modelos; a máscara alfa das 13
texturas corresponde exatamente à original ampliada em 4×. O Sushi Planet
recebeu oito texturas de cerca, parede, pedra e neon. A arena é acessível pela
rota Heat × Comet em dois jogadores, descrita em
[tests/stage_sushi_probe.input](../tests/stage_sushi_probe.input). O outdoor
do Sushi Boy tem duas variantes novas, iluminada e apagada, a partir de uma
restauração da arte original. A
comparação em jogo
mostra a diferença na tipografia e no mascote sem deslocar a placa 3D.
A textura de pedra capturada não é o piso principal dessa luta; o upload do
piso ainda precisa ser localizado. O teste A/B de 400 quadros no llvmpipe
marcou 9313,6 ms com o lote novo e 9480,1 ms com as versões genéricas. Ambos
os testes chegaram ao último quadro e registraram erro de memória no
encerramento da captura, inclusive sem as dez novas texturas do Sushi Planet.

**Fonte HD do carregamento.** A página de letras usada entre batalhas foi
capturada na VRAM. As letras A–Z e os números agora são redesenhados a 6×,
mantendo os limites originais de cada glifo para que nomes e tradução continuem
dinâmicos. Os símbolos especiais preservam a arte original ampliada. Os pontos
do percurso e os emblemas `I♥ME` e tambor também foram redesenhados a 6×. A
captura QHD da rota Capoeira × Hiro
confirma textos, emblema e caminho alinhados, sem FXAA ou filtro de textura em
tempo de execução. As instruções de reconstrução estão em
[assets/remaster/README.md](../assets/remaster/README.md).

**Placar da luta.** Os rótulos Heat, Kitty-N, Capoeira, Hiro e Strike, o
contorno da barra e seus cristais têm substituições 6×. O
teste QHD do Capoeira confirma
os rótulos e a barra alinhados. A palavra `FASE` usa outro atlas; o teste com
uma cor de diagnóstico confirmou que ele não desenha os dígitos dos pontos,
que ainda mantêm o aspecto original. Pander tem nome de seleção preparado,
mas não foi conferido jogando; os demais personagens secretos ainda exigem
captura e validação das próprias texturas de seleção, carregamento e luta.

**Português — textos.** [translations/bust2_ptbr.toml](../translations/bust2_ptbr.toml)
traduz 68 textos desenhados com a fonte do jogo: 34 no executável
(carregamento, fase, cartão de memória, controle) e 34 nos overlays da seleção
de personagem (HOMEM/MULHER, ALT, PES, B/C/Q), da partida (FASE, CONTINUAR?,
REPETIR, SAIR, PONTOS, PLACAR, COMBO FINAL...) e das opções (OPCOES DE SOM,
VOL. MUSICA, EFEITO, VIBRACAO, SALVAR, CARREGAR, AUTO SALVAR). Cada troca confere o texto
original antes de escrever e é desfeita ao voltar para o inglês. O campo
`room` diz quantos bytes o rótulo ocupa até o próximo; o runtime confere esse
espaço inteiro (texto original + NULs) e só então usa a folga. Por isso, um
overlay que reutiliza o mesmo endereço para outra string não é alterado. A
fonte não tem acentos, então o texto fica sem acento. AGE ficou em inglês:
não há tradução de três letras.

**Português — imagens.** Os menus desenhados como imagens (TIM de 4 bits)
são traduzidos por `python3 tools/translate_images.py`, que lê o disco local
e gera `translations/bust2_ptbr_images.toml` (ignorado pelo git, pois deriva
da arte do jogo). O runtime aplica cada imagem quando o jogo a envia à VRAM,
depois de conferir que os pixels são os originais.

- Menu principal e opções: as palavras em português são montadas com as
  **letras grafite originais**, recortadas das próprias imagens ("1 jogador",
  "treino", "ver danca", "som", "cartao", "ler dados", "salvar"). O "j" foi
  composto do "i" com a cauda do "y". "auto save" virou "salvar", porque uma
  expressão com "auto" não cabe na largura do item.
- Demais telas (as fontes não têm as letras necessárias): o texto é gerado com
  Liberation Sans Bold e pintado com os índices da paleta original, conforme a
  distância até a borda da letra e a linha do preenchimento. Assim contorno,
  degradê e fundo do painel vêm da arte do jogo: "Escolha a fase / o
  personagem" (segunda linha ampliada de 11 para 13 pixels de altura),
  COMANDO / FACIL / MISTO, TIPO DE COMANDO, Jogador 1/2 (o
  vencedor no modo 2 jogadores: "Jogador 1 Venceu"), Fim de Jogo, Empate,
  Venceu, Vai!, Prontos?, Voce Perdeu (e "Voce Venceu", que reaproveita o
  mesmo "Voce"), Pontos,
  CARTAO DE MEMORIA, CANCELAR, SAIR, LIG/DESL/ESTEREO/SIM/NAO.
- Permanecem em inglês, de propósito: nomes de personagens e músicas, logotipos,
  Cool/Chillin'/Freeze/Fever (níveis de dança) e "Fever Time", COMBO,
  Ranking, OK, ON/MONO,
  os nomes de efeitos sonoros (GREAT, SWISH, BLOCK),
  textos de cenário e os textos japoneses que sobraram no disco.
- Cada palavra fica sobre a palavra original (centralizada, ou à esquerda nos
  títulos das opções), porque o jogo desenha o sprite com a largura dela; a
  ferramenta recusa traduções mais largas. "You Lose" e "Win/Go!" são sprites
  separados, por isso cada palavra traduzida fica na área da sua original.
- `--preview DIR` grava PNGs ampliados (EN/PT) para revisão; `--inspect NOME`
  mostra os segmentos de letra de uma imagem.

Escolha o idioma no launcher ou force-o com `PSX_LANG=pt_br`.
`tests/test_translation.py` confere a tabela de textos contra o executável.

**Teclas do teclado nos ícones.** Quando o jogador 1 usa o teclado, os ícones
✕ ○ □ △ viram teclas com a letra atribuída a cada botão em `keybinds.ini`
(padrão: X, S, Z, A), na cor do botão original. Isso vale nos comandos da
partida e nos avisos "✕ OK / △ SAIR" dos menus. As setas continuam iguais,
porque no teclado também são as setas. A troca segue o **último dispositivo
usado**: uma tecla mostra as teclas, um botão do controle traz de volta os
símbolos do PlayStation. A mudança é imediata, inclusive na tela aberta, e
independe do idioma. Para fixar um modo: `PSX_PROMPTS=keyboard` ou
`PSX_PROMPTS=controller`. Só teclas de uma letra ou dígito cabem num ícone; um
botão ligado a outra tecla (Return, Shift...) mantém o símbolo.

As teclas são geradas por `python3 tools/keyboard_prompts.py` a partir do disco
local, em `translations/keyboard_prompts.toml` (ignorado pelo git). São uma
variante por letra e dígito, desenhada com os índices de paleta do próprio
ícone; o runtime escolhe a variante da tecla atribuída no momento. Os pequenos
símbolos ✕○△□ da fonte do sistema não foram trocados, porque nenhum texto
visto no jogo os usa.

As fontes azuis do carregamento e laranjas da seleção, os nomes dos personagens
e seus rótulos no placar usam as texturas originais ampliadas a 6×. Os comandos
da luta usam dez páginas originais ampliadas a 6×: setas, círculo e o atlas
dos quatro botões. Os builders e as capturas QHD estão documentados em
[assets/remaster/README.md](../assets/remaster/README.md). As variantes geradas
para teclas personalizadas dependem de capturas adicionais de suas texturas.

## Medição dos comandos e da música

O [relatório de temporização](../TIMING_REPORT.md) registra uma varredura
reproduzível na primeira fase. Um pulso de CIRCLE de apenas um quadro pontuou
em todos os quadros 58 a 68 da mesma batida; 62 a 64 deram a maior pontuação
(330, contra 300 nas bordas). O primeiro quadro visual modificado apareceu
11 quadros depois do pulso central, por causa da animação de pontuação do jogo.
Uma captura PCM de 20,017 s ficou a 3,3 ms da duração nominal dos 1.200
quadros correspondentes, sem blocos de silêncio de 100 ms.

O buffer padrão do framework era 180 ms. Com `[audio] buffer_ms = 60` em
[game.toml](../game.toml), a reprodução ao vivo ficou entre 38 e 69 ms em 4×,
sem underruns ou descartes nos dez segundos medidos. O teste de áudio usou
`--hidden-window`, portanto não exibiu imagem no monitor. Para jogar com a
janela visível, use o comando acima sem essa opção. Se outra máquina tiver
estalos de áudio, aumente `buffer_ms` em passos de 10–20 ms e repita a medição.

O próximo marco é vencer uma música com controle real e comparar a
sincronização acústica com a execução original. Só depois faz sentido elevar
a taxa de apresentação sem acelerar a lógica musical.

As imagens e recursos dos jogos são insumos locais do usuário e não devem ser
incluídos em uma distribuição do port. O PSXRecomp usa licença
[PolyForm Noncommercial](https://github.com/RetroPortingToolKit/psxrecomp/blob/master/LICENSE),
o que deve ser considerado antes de qualquer publicação.

## Iluminação moderna (OpenGL)

O jogo liga por padrão um pós-processamento próprio, em
[postfx/modern/bag2_modern.pfx](../postfx/modern/bag2_modern.pfx). No launcher,
**Iluminação moderna** escolhe Desligada, Leve ou Completa; no `jogar.sh`, `--classico`
desliga e `--leve` usa [bag2_modern_leve.pfx](../postfx/modern/bag2_modern_leve.pfx). Por padrão,
`./jogar.sh` usa 4× sem filtros; `--qhd` e `--4k` elevam a resolução interna.
O efeito moderno mexe só nos pixels 3D: HUD, menus, textos e vídeos
saem idênticos ao original.

- **Fogo, faíscas, explosões e fachos de luz** (primitivas aditivas do PS1) ganham
  brilho HDR próprio, halo em três raios e distorção de ar quente nos efeitos quentes.
- **Luz dos efeitos no cenário**: o brilho largo dos efeitos ilumina piso e dançarinos.
- **Sombra de contato** (oclusão de ambiente) pela profundidade PGXP da GTE;
  por isso a iluminação liga `PSX_PGXP_DEPTH=1` (só polígonos 3D opacos são testados).
- **Volume e contorno**: a direção das superfícies sai da profundidade; uma luz principal
  do alto multiplica a cor original (a luz por vértice do jogo continua lá) e um fio de luz
  separa os dançarinos do fundo. A cor média do lugar tinge os modelos.
- **Objetos que emitem luz**: letreiros, luminárias, telões, faróis e o piso aceso ganham halo
  e iluminam de verdade o que está perto, com posição e distância no espaço 3D.
- **Sombras do jogo**: o original as desenha em dezenas de triângulos sobrepostos, com manchas
  que escurecem em dobro. Agora são uma forma só, com borda suave.
- **Reflexos no piso**, com força por fase (zero em pedra, grade e madeira fosca).
- **Gradação de cor**: vibrance, curva S suave e sombras frias / luzes quentes.

Os ajustes ficam nas linhas `uniform` do `.pfx` (comentadas); os marcados "por fase" vêm de
[src/bag2_stage_lights.h](../src/bag2_stage_lights.h), com as 13 fases. Cada material do
cenário tem uma paleta (CLUT) própria, nas linhas 32 a 63 da VRAM, e é por ela que a tabela diz
o que emite luz; os dançarinos usam as linhas 0 a 31. A fase é o número em `0x8005FB56`
(0 Heat, 1 Strike, 2 Comet, 3 Tsutomu, 4 Kelly, 5 Shorty, 6 Pander, 7 Kitty-N, 8 Hiro, 9 Bi-O,
10 Capoeira, 11 Robo-Z, 12 Columbo); gravar esse valor e o do adversário (`0x8005FB94`) entre a
seleção e o carregamento abre qualquer fase para teste. As sombras são polígonos 3D sem textura,
subtrativos, de cor (48, 48, 48).

A versão Leve tira os reflexos, a luz projetada pelos objetos acesos e a sombra curta, e
calcula o resto em 1/4 da resolução. `tools/capture_lighting.sh`
gera capturas A/B da fase 1 (`off`, `on` e `mask`, a máscara de depuração:
vermelho = 3D, verde = efeito aditivo, azul = profundidade).

Isso depende de mudanças no renderer do psxrecomp, em
[patches/psxrecomp-postfx-lighting.diff](../patches/psxrecomp-postfx-lighting.diff):
o bit 2 do stencil marca os efeitos aditivos (canal verde da entrada `mask`), e dois
bugs antigos que acendiam a máscara na tela inteira foram corrigidos. Um era o lote
texturizado misto (`semi = 4`), que nunca limpava a marca sob sprites 2D opacos. O outro
eram retângulos 2D herdando o estado PGXP pendente de um polígono 3D. O bloom embutido
do runtime também se beneficia.
[patches/psxrecomp-postfx-emitters.diff](../patches/psxrecomp-postfx-emitters.diff) acrescenta
a entrada `marks` (emissores e sombras do jogo, bits 3 e 4 do stencil) e copia só a parte visível
da profundidade.
[patches/psxrecomp-render-thread-exit.diff](../patches/psxrecomp-render-thread-exit.diff) para a
thread de vídeo antes de o processo terminar; sem isso, fechar o jogo às vezes caía no driver.
O executável lê `postfx/` ao lado do `game.toml`; o CMake
copia a pasta para o build.
