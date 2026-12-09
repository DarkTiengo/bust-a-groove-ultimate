# Primeiro jogo e experimento HAMM

Este diretório isola a recompilação de **Bust A Groove (USA)** da build estável
de **Bust A Groove 2**. O disco original fica na raiz do projeto e não deve ser
publicado. A imagem fornecida contém uma trilha `MODE2/2352` com 221.121 setores,
serial `SCUS-94263`, executável `SCUS_942.63` e a pasta `PLAYER1E` com os
recursos do HAMM. O CUE local foi criado para que o framework leia o BIN.

## Recompilação do primeiro jogo

O probe do PSXRecomp encontrou 610 sementes. A geração produziu 77 arquivos C
de código e um dispatch com 1.036 entradas. A build Release em
`bag1/build-release/Bust_A_Groove_Recompiled` terminou com sucesso usando:

```bash
cd bag1
python3 ../psxrecomp/psxrecomp_cli.py generate --config game.toml \
  --project-root . --disc '../Bust A Groove (USA).cue'
cmake -S . -B build-release -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DPSX_DEBUG_TOOLS=ON
cmake --build build-release --target psx-runtime -j 2
```

Isso comprova a recompilação do executável, mas **ainda não comprova que o
primeiro jogo é jogável**. O teste visual passou da BIOS no quadro 117,
mostrou a [escolha de idioma](analysis/boot/frame_000500.png) no quadro 500
e o [logotipo da 989 Studios](analysis/boot/frame_002500.png) no quadro 2.500.
O jogo abriu sem erro até esse ponto; seleção de personagem, fase, áudio e
comandos ainda precisam de validação. A imagem disponível tem apenas uma
trilha no CUE; validar áudio completo exigirá confirmar se o dump original
incluía outras trilhas.

Para abrir a build do primeiro jogo manualmente:

```bash
cd bag1
./build-release/Bust_A_Groove_Recompiled --no-launcher \
  --game game.toml --renderer opengl --disc '../Bust A Groove (USA).cue'
```

## Primeiro teste de HAMM dentro do segundo jogo

`tools/hamm_trial.py` lê o HAMM em `PLAYER1E/P_HAM_A1.DFS;1` e cria, **apenas
localmente**, uma cópia do disco de BAG2 em `bag1/trial/`. O alvo experimental é
o slot de batalha de **Bi-O**, entradas `87`, `88`, `159` e `160` do arquivo
`BUST2.BIN`. A entrada ímpar contém um TIM de interface que é preservado; as
demais posições recebem `DBI_`, dois TIM de textura e dois blocos `SEDT` do
HAMM. Os dados são empacotados em novos `DFS_` sem mudar o tamanho das entradas
do `DF2_`. O arquivo original de BAG2 nunca é modificado.

```bash
python3 tools/hamm_trial.py --dry-run
python3 tools/hamm_trial.py
python3 tools/hamm_trial.py --relocate-dbi --output-dir bag1/trial/relocated
python3 tools/hamm_trial.py --textures-only --output-dir bag1/trial/textures
```

O resultado é `bag1/trial/hamm-in-bag2.cue`; ele é ignorado pelo Git por conter
dados dos jogos. O manifesto local lista tamanhos e offsets. O script recusa
sobrescrever um teste anterior: para repetir, mova ou exclua somente a pasta
`bag1/trial` depois de guardar as capturas necessárias. A cópia altera bytes
de setores `MODE2` sem recalcular EDC/ECC; ela serve ao runtime PC atual e não
é uma imagem de CD preparada para gravação em mídia física.

Esta é uma **experiência de compatibilidade**, não um personagem novo já
integrado. Os formatos `DBI_` e `SEDT` têm assinaturas em comum, porém o modelo
de HAMM tem 5.976 bytes e o modelo do slot Bi-O tem 24.000 bytes. O teste de
troca completa selecionou Bi-O no quadro 5.800, chegou à tela de carregamento
da fase no quadro 6.400 e terminou a execução no quadro 6.483 (PC `0`). A
variante que ajusta os dez ponteiros absolutos conhecidos do `DBI_` terminou
no mesmo ponto. Portanto, **o HAMM ainda não é jogável no segundo jogo**.
O diagnóstico local `analysis/hamm_exit_trace.json` registra `final_pc=0` e
`final_ra=0x80030C58` para orientar a análise do carregador.

O modo `--textures-only` preserva modelo e animação de Bi-O e troca somente
os dois atlas TIM do HAMM. **Esse teste chegou ao quadro 8.202**, com cenário,
personagens e comandos visíveis. No quadro 7.400, compare
[`Bi-O original`](analysis/bio_baseline_stage/frame_007400.png) e
[`texturas do HAMM em Bi-O`](analysis/hamm_textures_stage/frame_007400.png):
roupa, rosto e detalhes do personagem à esquerda mudam, mas a silhueta e a
animação continuam sendo de Bi-O. É uma prova visual da leitura dos atlas do
HAMM pelo segundo jogo, **não** de integração do personagem completo. Ainda
faltam geometria convertida, animações,
retrato, nome, lista de golpes, lógica de seleção, sons e ajuste de escala. O
teste reutiliza o slot Bi-O; não adiciona um slot à seleção.

Para reproduzir uma captura de fase, use um dos CUEs locais com a build de BAG2
e **não** acrescente `--headless`, pois ele desliga o apresentador da captura:

```bash
PSX_INTERNAL_RESOLUTION=1x ./build-release/Bust_A_Groove_2_Recompiled \
  --no-launcher --renderer software --game game.toml \
  --disc bag1/trial/relocated/hamm-in-bag2.cue \
  --input-script bag1/hamm_stage.input \
  --capture-out bag1/analysis/hamm_relocated_stage \
  --capture-size 320x240 --capture-from 5800 --capture-to 8200 \
  --capture-every 200 --exit-at-frame 8300
```

Troque o argumento `--disc` para `bag1/trial/textures/hamm-in-bag2.cue` e o
destino de `--capture-out` para `bag1/analysis/hamm_textures_stage` para
reproduzir o teste visual estável. Com o disco original de BAG2 e o mesmo
`hamm_stage.input`, o quadro 7.400 serve como controle.

## Continuação por outra IA

1. Reproduza a build de BAG1 e o teste local acima; registre captura, quadro,
   logs e resultado antes de alterar outros personagens.
2. Identifique o slot e as variantes de cada personagem de BAG2 a partir dos
   TIMs e da leitura real do `DF2_`. Nunca presuma que índices adjacentes têm
   o mesmo papel. O catálogo de setores está em `analysis/disc_manifest.json`.
3. Use `PLAYER1E` como ponto de partida: há pares `A1/B1` com códigos `FRIE`,
   `GAS`, `HAM`, `HEAT`, `HIRO`, `KAPO`, `KERY`, `KITY`, `PET`, `PINK`, `ROBO`,
   `SHOP`, `STRI` e `SYOW`. Alguns nomes têm `_` antes de `A1`, outros não.
   As pastas `PLAYER1F/G/I/S` trazem variantes de idioma. Para cada personagem,
   compare contagem, ordem e assinaturas dos filhos `TIM`, `DBI_` e `SEDT` com
   o slot-alvo. Valide limites e mantenha toda saída binária em pasta ignorada.
4. Se o transplante cru falhar, investigue os ponteiros internos do `DBI_`, a
   estrutura de esqueleto e os comandos de animação `SEDT` antes de propor
   conversão. Preserve um baseline visual do jogo original e do BAG2.
5. Só depois de modelo/animação estáveis, integre menu, retrato, nome, golpes,
   cenário, áudio e sincronização. Não declare o personagem jogável com base
   apenas em um TIM ou em um parser estrutural.

O código-fonte de BAG1 e BAG2 não está disponível; a recompilação converte o
executável MIPS, e a união dos jogos ainda exige adaptação de dados e lógica.

## HAMM body trials (`--body`, `--node-map`, `--compact-anim`)

Findings (BAG2 USA, Bi-O's slot; format notes cross-checked with the
OpenGroove documentation of the first game):

- `DBI_` is the dancer's MIPS overlay and `SEDT` its sound banks; the body
  (model, clip stream, extra mesh) is `PLAYER2/P_HAM_A2.DFS` in BAG1 and the
  pair 123/124 (copy 195/196) in BAG2's `BUST2.BIN`.
- Node map: Bi-O's overlay init writes the 30-byte node -> clip-group map at
  CharStruct + 0x7cc and the shadow list at + 0x7ea (BAG1: + 0x36b4 / + 0x36d2).
  `--node-map` rewrites that init with HAMM's identity map.
- Clip stream: the same format in both games (header 0x1c, 19 groups, same
  delta coding). `tools/hamm_anim.py` round-trips all 183 clips byte for byte.
  BAG2 dancers have 101 clips (BAG1: 84); `--compact-anim` halves HAMM's keys
  (rate x 2, events kept) and fills the extra slots: 296 KB -> 203 KB, the
  body 344 KB -> 251 KB (Bi-O: 300 KB).
- Memory: BAG2 leaves only ~18 KB free at the top of the 2 MB at the stage.
- **Blocker: the model format differs.** BAG2's type-1 node header is larger:
  the primitive slot counts sit 0x20 bytes later (HAMM node 0: +0x74/+0x7c/
  +0x84/+0x98; Bi-O: +0x94/+0x9c/+0xa4/+0xb8) and the vertex data starts at
  +0xe8 instead of +0xc0. BAG2 reads HAMM's nodes at its own offsets, takes
  garbage counts, and its packet builder (loop at 0x800217e0..0x80021980,
  node fields +0x84/+0x88/+0xe2..+0xe6) runs past the end of RAM, which wraps
  into the EXE: every body trial stops at the stage load (fail-fast jump to
  0x04000000 / 0x84026084).
- Next step: a BAG1 -> BAG2 node converter, which needs BAG2's node layout
  builder (BAG1's is `node_layout_build` 0x800296f4) reversed.
