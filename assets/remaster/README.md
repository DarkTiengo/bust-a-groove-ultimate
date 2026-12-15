# Remaster gráfico de Bust A Groove 2

O alvo é uma remasterização visual progressiva do jogo todo. A primeira entrega
refaz **nove retratos 2D da seleção de personagens** em vez de apenas ampliar
os pixels do PlayStation. Eles são PNGs transparentes de 912 × 1440 (6× os
originais de 152 × 240), em `portraits/`. Os PNGs maiores retornados pelo
gerador estão em `source/`. `manifest.json` associa cada arte ao identificador
exato da textura capturada pelo runtime.

O pacote inicial cobria 661 texturas capturadas. Além dos retratos,
o segundo lote substitui 15 texturas de títulos, opções, ícones e painéis com
dez desenhos SVG renderizados a 6× e quatro páginas originais do menu ampliadas
a 4× (`ui/`); os nomes da seleção agora usam
as páginas originais ampliadas a 6×, inclusive Kelly e Pander nos atlas
compartilhados. Os rótulos dos personagens durante a luta e as duas páginas
de fonte também preservam os desenhos originais.
Três fundos 2D independentes também têm versões redesenhadas a 6× em
`backgrounds/`: chamas quentes, chamas azuis e céu de tempestade. O manifesto
`background_manifest.json` associa as artes às texturas originais. As imagens
geradas sem corte ficam em `source/` para revisão. O fundo azul liso da seleção
é desenhado pelo jogo, não é uma dessas imagens; sua substituição exige um
caminho específico no renderizador.
O título principal agora usa o logotipo e as duas laterais redesenhados a 6×.
O logotipo gerado é recortado em duas partes exatamente na divisão das
texturas originais; o jogo espelha a arte lateral. As fontes do menu já usam o
pacote de interface em alta resolução. A captura de referência está em
`analysis/title_remaster_test/frame_004600.png`.
O primeiro lote do cenário da discoteca contém 43 materiais em 4×: piso
luminoso, degraus, painéis, sofás, plantas e luzes. As seis variações de cor
dos ladrilhos usados durante a luta foram redesenhadas com moldura e três
lentes por peça. Os degraus luminosos também foram redesenhados com lentes
LED. Outros 32 materiais usam interpolação RobidouxSharp do desenho original,
que aumenta as dimensões do PNG mas não cria detalhes novos. Três faixas de
quatro ladrilhos também foram redesenhadas em vetor, mas não são as texturas
do piso visíveis na captura da luta. O arquivo
`stage_disco_manifest.json` guarda as dimensões e os identificadores exatos.
Uma comparação do piso em jogo está em `analysis/stage_floor_remaster_final/`.
As três variantes 128 × 32 desse piso também aparecem no renderizador como
páginas de textura. `tools/build_stage_disco_pages.py` copia a arte 6× do upload
correspondente para `stage_disco_pages/`, após conferir que os dois originais
têm os mesmos pixels. `stage_disco_pages_manifest.json` instala essas três
identidades adicionais, evitando o retorno ao piso original nesse caminho.
As seis variações de ladrilho e as três faixas vetoriais do piso são agora
renderizadas diretamente em 6×; os demais uploads desse lote permanecem em 4×.
Os seis uploads de sofá e mesa repetidos em `stage_disco_manifest.json` foram
substituídos pelas versões mais detalhadas de `stage_objects_manifest.json`;
ao verificar o pacote inicial, essas seis entradas aparecem como pendentes por
esse motivo e não devem sobrescrever o lote mais novo.
Esses elementos já ocupam planos 3D distintos, então acompanham a câmera com
parallax geométrico sem pós-processamento. O lote não altera modelos,
animação, HUD ou relógio da música.
O lote seguinte, `stage_objects_manifest.json`, adiciona detalhe de superfície
em 19 texturas capturadas: cinco partes dos sofás e uma mesa da discoteca,
duas superfícies de madeira de outro palco e 11 materiais industriais
(grade, parede, três tonalidades de concreto, três painéis da jaula, duas
travessas e um sinalizador). Todas mantêm a máscara alfa,
o recorte e as coordenadas UV originais. Os materiais de madeira e concreto
ainda precisam de conferência dentro de suas respectivas lutas. As três
variantes de concreto compartilhadas com o piso Kitty-N acompanham esse piso
em 6×; os demais objetos continuam em 4×.
O estúdio da Kitty-N recebeu um fundo 2D novo, pintado como uma cena única e
recortado nas mesmas 16 peças de 64 × 44 pixels do atlas original. A arte-base
está em `source/kitty_studio_backdrop_generated.png`; o jogo usa as 16 imagens
de `stage_kitty/` em 16× (atlas final de 4096 × 2816). A
comparação anterior em jogo está em
`analysis/stage_kitty_final/fundo_antes_depois.png`. Esse lote não modifica a
geometria do palco nem acrescenta parallax artificial ao fundo.
Treze atlas adicionais em `stage_studio_props/` detalham câmera, monitor,
estruturas de metal, iluminação, letreiro ON AIR e placa de saída do estúdio.
Um deles é uma porta de madeira capturada, ainda sem palco mapeado; ela não é a
porta bege visível no estúdio. As capturas da luta Shorty × Kitty-N em
`analysis/stage_studio_props_final/` confirmam os equipamentos no jogo. O
efeito é discreto na câmera e no monitor por causa do tamanho deles na tela;
o lote não altera a malha 3D. As 13 máscaras alfa foram conferidas exatamente
contra os uploads originais ampliados em 4×.
Uma auditoria do mesmo atlas de upload encontrou 11 recortes do estúdio ainda
sem substituição. `tools/build_stage_studio_remaining.py` completa suportes
metálicos, porta, dois atlas de equipamento, detalhes do monitor e os números
de contagem regressiva em 4×. Os recortes menores vêm do mesmo atlas maior;
as 11 máscaras alfa foram comparadas com os originais ampliados por vizinho
mais próximo, sem diferenças. O roteiro de teste da fase é
`tests/stage_kitty_probe.input`.
O piso bege da Kitty-N também tinha três paletas de 56 × 56 que apareciam como
`texpage` e `texupload`. Um teste com cores diagnósticas confirmou que elas
desenham as placas do chão. `tools/build_stage_kitty_floor.py` gera seis
substituições em 6×. A arte de pedra detalhada em
`source/kitty_floor_generated.png` fornece as fissuras e a granulação, enquanto
o construtor conserva o contorno escuro, as três tonalidades originais e o
alfa exato. O piso anterior em 4× apenas interpolava a baixa resolução; a
revisão com arte nova manteve esse tamanho, e a passagem atual o elevou a 6×
sem criar novas identidades de textura. A captura antiga está em
`analysis/stage_kitty_floor_final/floor_comparison.png`; a comparação desta
revisão está em `analysis/stage_kitty_floor_detail_final/floor_before_after.png`
(antes em cima, depois embaixo). O replay Shorty × Kitty-N encerrou sem erro e
capturou `analysis/stage_kitty_floor_detail_final/frame_006500.png`.
Além disso, 33 partes do fundo e dos equipamentos já refeitas como uploads
também aparecem como páginas. `tools/build_stage_kitty_pages.py` valida que
cada original tem os mesmos pixels do upload e copia a mesma arte para as
páginas listadas em `stage_kitty_pages_manifest.json`. Assim, a alternância
entre os dois caminhos de renderização não reintroduz a imagem antiga. As 16
páginas do fundo acompanham os uploads em 16×; as outras 17 seguem em 4×.
Uma folha de contato das páginas capturadas revelou ainda 19 recortes de
painéis, treliças, cortinas, TV, emblema e equipamentos do estúdio que
permaneciam em 2×.
`tools/build_stage_kitty_environment.py` recompõe esses recortes a partir de
seus atlas compartilhados em 4×, incluindo 22 uploads correspondentes. As 41
máscaras alfa foram verificadas pixel a pixel. O lote preserva o desenho e a
geometria originais, sem acrescentar filtro em tempo de execução.
A captura Shorty × Kitty-N após esse lote está em
`analysis/stage_kitty_environment_complete/frame_006500.png`; o replay
encerrou normalmente com 716/716 imagens carregadas e 293,5 MiB
pré-carregados. Esta captura valida a composição, não mede FPS na GPU do PC.

Na passagem 6×, a discoteca ganhou os seis ladrilhos vetoriais, três faixas de
piso e as três páginas correspondentes nessa resolução. O Kitty-In ganhou 16
peças do fundo pintado, suas 16 páginas correspondentes e as seis variantes do
piso de pedra em 6×. São 50 arquivos distintos alterados; três uploads do piso
também constam no manifesto `stage_objects` e devem manter a mesma arte. A
pintura-base do fundo tem 1512 × 1040 pixels, próxima ao atlas final de
1536 × 1056. Os 53 registros de manifesto em 6× preservaram o alfa capturado.
O pacote completo passou de 448,0 para 459,6 MiB RGBA e pré-carregou 984/984
texturas, com 52,4 MiB de margem até o limite. Em janelas de 600 quadros no
llvmpipe, a discoteca levou 9.380 ms antes e 9.392 ms depois; Kitty-In,
9.911 ms e 9.944 ms. A variação ficou abaixo de 0,4% em cada cenário e não
indica regressão mensurável nesse teste. Os quadros e logs ficam em
`analysis/stage_disco_kitty_6x/`.
Uma revisão do Kitty-In localizou o piso branco com o emblema em outro atlas,
separado das seis placas laterais. `tools/build_stage_kitty_environment.py`
agora refaz esse atlas e seus dois uploads em 8×, acrescentando granulação
leve e juntas discretas à superfície clara. As demais 38 imagens do lote
continuam em 4×. O teste A/B isolado em `analysis/kitty_floor_diag/` usou a
mesma luta e o mesmo executável com teto de pré-carregamento de 2048 MiB:
984/984 imagens, 459,6 MiB antes e 472,4 MiB depois. A janela de 600 quadros
no llvmpipe levou 9966,5 ms antes e 9797,4 ms depois. Esse teto é um limite,
não uma reserva automática de memória; o teste não mede FPS numa GPU física.
O primeiro lote do Sushi Planet está em `stage_sushi_props/`: oito texturas de
cerca, parede de madeira, pedra e placas de neon, todas em 4×. Os recortes
sobrepostos preservam as posições do atlas; as oito máscaras alfa também
foram conferidas. O cenário é acessível pelo teste de dois jogadores
`tests/stage_sushi_probe.input` (Heat × Comet, fase Comet). A seta e o letreiro
vertical foram conferidos no jogo; o detalhe extra é sutil na distância da
câmera. A textura de pedra deste lote corresponde às faixas laterais, não ao
piso central da dança.
O balcão de pedra e os dois painéis iluminados atrás dele agora têm materiais
próprios em `stage_sushi_main/`, produzidos por
`tools/build_stage_sushi_main.py`. São três substituições em 4× com veios de
pedra e detalhes finos na madeira, sem alterar a composição original. A
comparação do quadro 7600 em `analysis/stage_sushi_main_final/` confirma a
mudança na região central do cenário; as três máscaras alfa são idênticas aos
uploads originais ampliados. Um teste com cores diagnósticas mostrou que a
textura de pedra candidata aparece nas bordas laterais. Mesmo marcando todos
os 123 uploads capturados até a luta, uma amostra vazia do piso central não
mudou; portanto nenhum desses uploads é o piso visível nessa captura. A
captura seguinte em modo **texture pages** identificou a página correta: o
piso central agora está em `stage_sushi_floor/`, produzido por
`tools/build_stage_sushi_floor.py` a partir de
`source/sushi_floor_page_original.png` e
`source/sushi_floor_generated.png`. A arte nova acrescenta grão mineral e
pequenas marcas de desgaste. O construtor mantém o cinza escuro, ajusta as
bordas para repetição contínua e conserva o alfa original. A textura segue em
240 × 224 (4×), sem nova identidade nem memória adicional no pacote. A
comparação anterior em jogo está em
`analysis/stage_sushi_floor_final/piso_antes_depois.png`; a comparação dos
materiais da revisão está em
`analysis/stage_sushi_floor_detail_verified/tile_before_after.png` e a cena
capturada em `analysis/stage_sushi_floor_detail_verified/floor_scene_before_after.png`
(antes à esquerda, depois à direita). O replay Heat × Comet terminou sem erro
com 716/716 texturas pré-carregadas e 293,5 MiB estimados.
As páginas de textura restantes identificadas no Sushi Planet estão em
`stage_sushi_pages/`: 26 substituições originalmente em 4× para piso lateral, fundo e painel
do balcão, alimentos, cobertura, detalhes verdes, panorama, barracas,
guarda-sóis, letreiros acesos/apagados e miniatura da fase na seleção.
`tools/build_stage_sushi_pages.py` usa os originais
capturados em `source/sushi_pages/`. Recortes compartilhados e três materiais já
tratados em `stage_sushi_main/` são reaproveitados pixel a pixel, evitando
costuras quando o runtime alterna entre página e upload. Na primeira passagem,
as 26 máscaras alfa foram comparadas às originais ampliadas por vizinho mais
próximo; os quatro letreiros ampliados depois usam bordas suavizadas.
As superfícies verdes de cor sólida são parte da malha 3D e não ganham detalhe
apenas com a substituição de texturas.
O replay Heat × Comet encerrou sem erro com 658/658 substituições carregadas.
Na janela de 200 quadros, o A/B sequencial do primeiro lote de 17 páginas no
llvmpipe marcou 5.037,4 ms sem elas e 5.137,9 ms com elas (cerca de 2%).
O complemento de nove páginas marcou 5.377,1 ms sem ele e 5.362,0 ms com ele:
nenhuma regressão reproduzível nesse teste. Uma execução anterior com duas
capturas marcou 5.801,3 ms, valor que não se repetiu. Compare o palco e a
miniatura em `analysis/stage_sushi_pages_final/` e o panorama em
`analysis/stage_sushi_full_final/edges_comparison.png`. O A/B não mede a GPU
física.

Jungle Tours, da Shorty, é a primeira fase tratada após Hiro, Comet e Kitty-N.
`tools/build_stage_shorty_pages.py` usa 32 páginas capturadas para gerar
13 variantes da grama, quatro da placa da fase, o piso de madeira, a
faixa de floresta ao fundo, bordas de grama, árvores, cerca, folhagem e flores.
A grama incorpora detalhe novo de
`source/shorty_grass_generated.png`, enquanto os recortes repetidos são
extraídos de um único atlas ampliado; as máscaras alfa continuam idênticas às
originais na escala de cada página. O replay determinístico usa
`tests/stage_next_probe.input` (Heat × Comet, fase Shorty). O primeiro lote de
19 arquivos passou no replay com 735/735 imagens pré-carregadas (324,5 MiB).
Os 13 detalhes complementares elevam o total calculado para 748 imagens e
335,1 MiB RGBA. O replay final com os dois novos cenários terminou sem erro:
796/796 imagens pré-carregadas, 366,8 MiB, abaixo do limite de 512 MiB.
Compare `analysis/stage_shorty_complete/before_after.png`; os detalhes
complementares são discretos nesse enquadramento. A água animada foi tratada
separadamente no lote de líquidos abaixo.
As duas páginas da árvore principal e a faixa panorâmica da floresta agora
recebem detalhe fino de `source/shorty_foliage_generated.png` em 24× e 15×,
respectivamente: cada uma alcança 3840 pixels de largura. As cores, silhuetas
e máscaras originais permanecem; as outras 29 páginas continuam em 4×.
A comparação anterior dos PNGs em 4× está em
`analysis/foliage_tree_before_after.png` e
`analysis/foliage_forest_before_after.png`; a comparação da região superior
no jogo está em `analysis/stage_visual_shorty_final/foliage_before_after.png`.

No cenário industrial do Heat, `tools/build_stage_heat_pages.py` recompõe 48
páginas estáticas: paredes alaranjadas, travessas, grades, painéis de
metal, piso e poste de sinalização. Os recortes comprovadamente idênticos
partilham um atlas ampliado; os demais são ampliados individualmente. Cada
substituição conserva o alfa original com vizinho mais próximo. O roteiro
`tests/stage_heat_probe.input` seleciona a fase padrão do Heat. Fumaça e
labaredas animadas ficaram fora deste lote. As 48 páginas acrescentam
31,8 MiB RGBA; o pacote naquele momento somava 796 substituições e 366,8 MiB
calculados, abaixo do teto de 512 MiB. A comparação da luta no quadro 7600
está em `analysis/stage_heat_final/before_after.png`; o replay encerrou sem
erro e pré-carregou 796/796 imagens em 308 ms. A diferença visual fica
concentrada nas peças texturizadas, não nos painéis de cor plana da malha.
Uma segunda passagem usa `source/heat_rust_generated.png` para acrescentar
grão e riscos a 29 páginas das paredes e travessas mais aparentes. Essas
29 páginas passam a 6×; as 19 restantes ficam em 4×. A amostra anterior das
peças está
em `analysis/heat_wall_detail_before_after.png` e
`analysis/heat_brace_detail_before_after.png`; a comparação no jogo está em
`analysis/stage_visual_heat_final/scene_before_after.png`.

Na passagem de maior resolução, 32 páginas de destaque passaram de 4× a 6×:
três da floresta/árvore de Shorty e 29 das paredes/travessas de Heat. O detalhe
novo já presente nas artes geradas é aplicado diretamente na resolução final;
os recortes continuam sincronizados e as 32 máscaras alfa foram comparadas
pixel a pixel com os originais ampliados. O pacote passou de 416,9 a 448,0 MiB
RGBA, com 984/984 texturas pré-carregadas e 64,0 MiB abaixo do teto de 512 MiB.
No llvmpipe, a janela de 600 quadros em Shorty levou 12.383 ms antes e 12.359 ms
depois; em Heat, 11.546 ms antes e 11.584 ms depois. A diferença de menos de
0,4% em cada cena não indica regressão mensurável nesse teste, mas não substitui
uma medição na GPU física. Capturas e logs completos ficam em
`analysis/texture_highres_benchmark/`.

A madeira da barraca central do Sushi Planet recebeu detalhe de veios em
quatro uploads já existentes: dois de `stage_sushi_main/` e dois de
`stage_objects/`. As duas páginas correspondentes em `stage_sushi_pages/`
também foram reconstruídas, pois o cenário usa esse caminho para desenhar
a barraca. `source/sushi_wood_generated.png` fornece só a textura fina;
as cores, pilares e recortes continuam os mesmos. As seis máscaras alfa
foram comparadas pixel a pixel com as originais ampliadas, sem diferenças.
Compare `analysis/sushi_wall_detail_before_after.png` e
`analysis/stage_visual_sushi_page_final/booth_before_after.png` (antes em cima,
depois embaixo). A diferença dentro da luta é discreta pela distância da
câmera, embora os veios estejam presentes nos arquivos em 4×. O replay final
encerrou sem erro e pré-carregou 984/984 imagens, 416,9 MiB. Antes de reconstruir
`stage_objects/`, gere o piso da Kitty-N: três identificadores de concreto são
compartilhados, e o construtor agora reutiliza a versão mais recente do piso
em vez de restaurar o material antigo.
Os prompts das três artes geradas e a ordem de reconstrução estão em
`IMAGEGEN_STAGE_MATERIALS.md`.

Os líquidos animados têm um pacote próprio em `stage_liquids/`. O construtor
`tools/build_stage_liquids.py` trata as 149 imagens da correnteza e 32 imagens
da borda do rio da Jungle Tours em 3× com Mitchell, além das sete imagens da
lava do Heat em 4× com RobidouxSharp. O mesmo método é aplicado a todas as
imagens de cada ciclo; os IDs e a cadência do jogo permanecem iguais. Cada
máscara alfa foi comparada ao original ampliado por vizinho mais próximo.
Esse lote acrescenta 50,1 MiB RGBA: o pacote completo pré-carrega 984/984
imagens, 416,9 MiB em 356 ms, ainda abaixo do teto de 512 MiB. Não há filtro
novo em tempo de execução.
O outdoor quadrado do Sushi Boy recebeu uma restauração visual mais forte:
`source/comet_sushi_billboard_generated.png` conserva a composição da placa
original, e `stage_comet_billboard/` contém as variantes iluminada e apagada
em 32× (3584 × 3552), com alfa idêntico aos uploads originais. A
comparação dentro do jogo está em
`analysis/stage_comet_billboard_final/outdoor_antes_depois.jpg`.
O teste de 400 quadros durante Heat × Comet não indicou regressão do lote:
9313,6 ms com as dez novas texturas contra 9480,1 ms com os dez uploads
genéricos em 4×, ambos no llvmpipe. Esses números não representam FPS na GPU
física. Nos dois casos, o runtime registrou um erro de memória ao encerrar o
teste após salvar as capturas; o defeito não foi causado por estas texturas.

Na passagem de superfícies em destaque, `tools/build_stage_comet_neon_4k.py`
redesenha os letreiros SUSHI PLANET e SUSHI da Comet com letras nítidas e o
mesmo esquema de cores neon. O painel frontal usa um atlas de 2380 × 3757,
com o recorte sobreposto correspondente, e a placa vertical da torre usa
1280 × 3712; as variantes acesa e apagada conservam o alfa capturado.
`tools/build_stage_kitty_backdrop.py` amplia o fundo inteiro para 4096 × 2816
antes de recortar as 16 peças, que são espelhadas nas respectivas páginas por
`tools/build_stage_kitty_pages.py`. Em Jungle Tours, a faixa da floresta e as
duas árvores principais chegam a 3840 pixels de largura; no Heat, as seis
variantes da parede alta do grupo `D093735324A304FC` chegam a 3735 pixels de
altura. As placas pequenas e os ladrilhos repetidos da discoteca permanecem
na escala anterior: no replay a 1280 × 720, já excedem o tamanho dos polígonos
em tela. A ampliação do fundo Kitty-N e do outdoor parte das pinturas-base
existentes; ela aumenta a amostragem, sem inventar detalhe ausente na fonte.
No pacote de teste, os 984 arquivos ocuparam 906,3 MiB decodificados em RGBA,
abaixo do teto de pré-carregamento de 2 GiB; os quatro replays terminaram sem
falhas de substituição. Em 200 quadros com OpenGL na RTX 4060, Kitty-N passou
de 3350 para 3192 ms. Comet passou de 1852/1811 ms em duas amostras anteriores
para 2139 ms com todos os novos painéis. Isso mostra custo nessa janela de
replay. A perda de desempenho percebida antes deste lote
precisa ser investigada separadamente, pois estes números não identificam sua
causa. Os logs registram OpenGL na RTX 4060; a amostra curta não substitui uma
medição na sessão interativa. Capturas e logs estão em
`analysis/stage_highlights_4k/`.
O letreiro em forma de guitarra que domina a abertura de Sushi Planet usa
outra textura. `tools/build_stage_comet_guitar_neon.py` recompõe as variantes
acesa e apagada do upload completo de 160 × 254 em 2560 × 4064, redesenhando
as letras do cardápio e de SUSHI PLANET na variante acesa. O desenho da
dançarina e o contorno seguem a arte original. O upload superior de 160 × 191
e a página de 160 × 187 são recortes do mesmo arquivo ampliado, para que não
haja deslocamento ao mudar a câmera. A placa vermelha SUSHI em segundo plano foi
ampliada de 100 × 110 para 2400 × 2640; as páginas correspondentes são
reconstruídas por `tools/build_stage_sushi_pages.py`. A captura da abertura
está em `analysis/stage_comet_guitar_neon_final/frame_006750.png`. Com esse
lote, o pacote completo ocupa 1193,0 MiB RGBA e pré-carrega 984/984 imagens.
Na mesma janela de 50 quadros da abertura, com o mesmo executável, a RTX 4060
marcou 350,3 ms antes e 398,8 ms depois (7,01 e 7,98 ms/quadro). O custo é
mensurável nesse trecho,
embora ambas as amostras fiquem abaixo do orçamento de 16,68 ms para 60 fps;
isso não mede todos os momentos da partida. Os logs estão em
`analysis/stage_comet_guitar_neon_bench/`.
Essa contagem não representa todas as cenas do jogo. Personagens secretos,
fases, finais, vídeos STR e imagens transferidas diretamente para a VRAM podem
exigir outras capturas ou um método de substituição próprio. A melhoria dos
modelos 3D e dos cenários exige preservar UVs, atlas e transparência; uma
reinterpretação generativa indiscriminada pode produzir costuras ou mudar a
identidade dos personagens.

## Instalação e teste

Depois de compilar o runtime e capturar a seleção pelo menos uma vez:

```sh
python3 tools/install_remaster_portraits.py --check
python3 tools/install_remaster_portraits.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/ui_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/ui_manifest.json
python3 tools/install_remaster_portraits.py --manifest assets/remaster/background_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/background_manifest.json
python3 tools/build_remaster_title.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/title_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/title_manifest.json
python3 tools/build_stage_disco_textures.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_disco_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_disco_manifest.json
python3 tools/build_stage_disco_pages.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_disco_pages_manifest.json
python3 tools/build_stage_object_textures.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_objects_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_objects_manifest.json
python3 tools/build_stage_kitty_backdrop.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_kitty_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_kitty_manifest.json
python3 tools/build_stage_studio_props.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_studio_props_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_studio_props_manifest.json
python3 tools/build_stage_studio_remaining.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_studio_remaining_manifest.json
python3 tools/build_stage_kitty_floor.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_kitty_floor_manifest.json
python3 tools/build_stage_kitty_pages.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_kitty_pages_manifest.json
python3 tools/build_stage_kitty_environment.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_kitty_environment_manifest.json
python3 tools/build_stage_sushi_props.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_sushi_props_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_sushi_props_manifest.json
python3 tools/build_stage_sushi_main.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_sushi_main_manifest.json
python3 tools/build_stage_sushi_floor.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_sushi_floor_manifest.json
python3 tools/build_stage_comet_guitar_neon.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_comet_guitar_neon_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_comet_guitar_neon_manifest.json
python3 tools/build_stage_sushi_pages.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_sushi_pages_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_sushi_pages_manifest.json
python3 tools/build_stage_shorty_pages.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_shorty_pages_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_shorty_pages_manifest.json
python3 tools/build_stage_heat_pages.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_heat_pages_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_heat_pages_manifest.json
python3 tools/build_stage_liquids.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_liquids_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_liquids_manifest.json
python3 tools/build_stage_comet_billboard.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_comet_billboard_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_comet_billboard_manifest.json
python3 tools/build_stage_comet_neon_4k.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_comet_neon_4k_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_comet_neon_4k_manifest.json
python3 tools/build_remaster_names.py
python3 tools/build_remaster_name_pages.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/name_pages_manifest.json
python3 tools/remaster_inventory.py --csv analysis/asset_audit/texture_inventory.csv
```

O instalador verifica a textura original, dimensões e canal alfa. Caso uma
substituição diferente já exista, ele a salva em `remaster_backup/` dentro do
pacote antes da troca. Ative **HD Texture Packs → Load replacements** e deixe
**Dump textures** desligado. O teste visual automatizado da seleção usa
`tests/character_gallery.input`; a montagem está em
`analysis/asset_audit/remaster_gallery_sheet.png`.
O construtor dos letreiros da Comet usa `rsvg-convert` (librsvg) e a fonte
Liberation Sans/Serif para renderizar letras vetoriais, além do ImageMagick usado
pelos demais construtores.

Para reconstruir o segundo lote (`rsvg-convert`, FFmpeg e ImageMagick
necessários):

```sh
python3 tools/build_remaster_ui.py
python3 tools/build_remaster_names.py
python3 tools/build_remaster_name_pages.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/ui_manifest.json
python3 tools/install_remaster_portraits.py --manifest assets/remaster/name_pages_manifest.json
```

Os PNGs individuais de nome não bastam: a seleção desenha vários nomes a partir
de páginas compartilhadas de VRAM. Os sete dumps originais dessas páginas estão
em `source/name_pages/` e os substitutos em `ui/name_pages/`. São ampliados
com xBR 4× seguido de Catrom até 6×, mantendo os traços e cores originais.
Na composição do
runtime, a página remasterizada é aplicada depois dos fragmentos de upload,
para que estes não devolvam os pixels antigos por cima da arte nova. A
captura QHD do Capoeira
confirma o nome original ampliado na seleção. Pander permanece preparado no
atlas, mas não foi visto nessa rota. A textura de upload F4D5 é uma segunda cópia de Heat; Kelly
está somente no atlas compartilhado.

O menu principal usa as quatro texturas originais de letras portuguesas
ampliadas a 4×, mantendo o estilo do jogo com menos memória de vídeo. A
captura QHD
confirma as cinco opções. O menu usa uma versão clara e outra escura do mesmo atlas de opções.
`tests/ui_menu_navigation.input` percorre as cinco posições e as capturas em
`analysis/asset_audit/ui_navigation_final_sheet.png` confirmam que todas
continuam legíveis. O teste de seleção em
`analysis/ui_final_pointer/frame_005000.png` mostra título, ícones,
marcador 1P e painel no jogo. O atlas de letras das estatísticas usa recortes
de largura variável: uma tentativa de substituir as células por letras
vetoriais desalinhou os textos e foi revertida. A página de VRAM laranja 6×
agora substitui a fonte das estatísticas; o upload xBR 4× segue como fallback.
O painel de escolha de comandos foi confirmado em
`analysis/asset_audit/ui_command_panel_sheet.png`. A tela de opções recebeu
o novo título `Opções` (`analysis/ui_options_final/frame_005100.png`), mas as
três linhas internas ainda são desenhadas por um caminho de VRAM sem uma
textura de substituição identificada. Elas seguem com o filtro existente até
que esse fluxo seja mapeado e receba renderização em alta resolução.
O cartão de cada ícone da seleção foi ajustado ao marcador de 40 × 24 pixels,
e os símbolos são recortados ao interior do cartão para evitar vazamento nas
células vizinhas. A conferência mais recente está em
`analysis/selector_backgrounds_final/frame_005000.png`.

Os fundos novos foram gerados editando cada textura original separadamente,
com a instrução de preservar composição, paleta e enquadramento; cada saída
foi ajustada exatamente às dimensões 6× do dump. Eles não substituem os
atlas de cenário 3D nem os vídeos. Para esses, é preciso preservar UVs,
transparência, repetição e sincronização antes de criar novas artes.

## Próximas telas e cenários

A tela de carregamento original está em
`analysis/other_screens_audit/frame_005600.png`; a versão atual está em
`analysis/original_font_battle_buttons_qhd/frame_009000.png`. O atlas azul correto é
`assets/remaster/source/loading_font_page.png`. O jogo desenha suas letras a
partir da página P4 da VRAM em x=896, y=176, com CLUT 896,247. O dump normal
de uploads não a incluía; foi necessário capturar páginas com
`DumpTexturePages: true` num pacote temporário. Os dois atlas de fonte agora
ampliam todos os glifos originais a 6× com xBR e Catrom, sem redesenhar letras,
símbolos, contornos ou espaçamento. As coordenadas UV e a tradução em tempo
de execução continuam funcionando. Para reconstruir e instalar:

```sh
python3 tools/build_remaster_font_pages.py
python3 tools/install_remaster_portraits.py \
  --manifest assets/remaster/font_pages_manifest.json
```

O teste com os cinco atlas de **upload** `texupload-P4-0A12DA7F2427B35A-*`
não alterou um pixel da tela de carregamento, do título ou da seleção; essas
substituições experimentais foram revertidas. A página correta foi conferida
em QHD sem deslocar os nomes nem o texto `CARREGANDO`. Depois disso, os círculos do caminho e o
emblemas `I♥ME` e tambor receberam arte vetorial 6×; o fundo ainda é desenhado pelo jogo. Não substitua a tela
inteira por uma imagem fixa: nomes e fase mudam.

As setas e botões da luta têm dez texturas capturadas em
`assets/remaster/source/battle_prompts/`: seis páginas usadas pelos comandos
pequenos e quatro uploads do atlas com os botões ✕ ○ △ □ em dois tamanhos.
O builder amplia a arte original a 6× sem substituir seus símbolos:

```sh
python3 tools/build_remaster_battle_prompts.py
python3 tools/install_remaster_portraits.py \
  --manifest assets/remaster/battle_prompts_manifest.json
```

O quadro QHD da luta
confirma o alinhamento das setas e do círculo na rota Capoeira/Hiro. Os outros
três botões estão preparados no atlas, mas ainda precisam de uma rota que os
exiba para validação individual. As letras do modo teclado são geradas por
patches de VRAM conforme `keybinds.ini`; personalizações podem criar hashes
de textura diferentes e requerem nova captura antes de receber substituição HD.

A mesma captura de páginas revelou o atlas laranja da seleção, arquivado em
`assets/remaster/source/selection_font_page.png`. Sua substituição 6× alterou
a área das estatísticas na
`analysis/orange_font_page_test/frame_005000.png` (AE ≈ 2.013), sem alterar
o título inicial nem deslocar os recortes de largura variável. Ambos os atlas
estão no manifesto acima; os demais elementos da seleção usam os manifestos
anteriores. O recorte das estatísticas antes/depois está em
`analysis/orange_font_page_test/before_after_stats.png`.

O HUD da primeira luta e os marcadores do caminho no carregamento usam o
manifesto `assets/remaster/hud_manifest.json`. As texturas originais capturadas
estão em `assets/remaster/source/hud_pages/`; os contornos da barra, os quatro
estados dos cristais e as elipses do percurso são gerados a 6×. Os rótulos
Heat/Kitty-N/Capoeira/Hiro/Strike usam a arte original ampliada a 6× por:

```sh
python3 tools/build_remaster_hud.py
python3 tools/install_remaster_portraits.py \
  --manifest assets/remaster/hud_manifest.json --check
python3 tools/install_remaster_portraits.py \
  --manifest assets/remaster/hud_manifest.json
```

O placar QHD e o
carregamento QHD foram
conferidos sem filtro de textura em tempo de execução. As imagens estão nas
mesmas coordenadas e proporções das texturas PS1. Para capturar outras páginas,
o pacote temporário precisa de `config.yaml` com `DumpTexturePages: true` e
limiares de largura e altura iguais a 1; a opção `dump = "true"` sozinha só
gera arquivos `texupload`. O atlas verde P4-6EDFF2 desenha `FASE 1`, mas um
teste de cor mostrou que ele não desenha os números dos pontos. Esses dígitos
precisam ser localizados em outro caminho do renderizador. O
teste QHD do Capoeira
confirma seu nome e o do Hiro na luta. Os demais personagens secretos não
foram conferidos em jogo: seus retratos, nomes de seleção, telas de
carregamento e rótulos de luta exigem capturas específicas antes de declarar
cobertura completa. O nome de seleção do Pander está preparado no atlas, mas
ainda carece de validação visual em sua rota.

| Personagem extra | Seleção | Carregamento | Luta | Modelo/arte 3D |
| --- | --- | --- | --- | --- |
| Capoeira | Nome 6× confirmado; modelo original | Rota capturada, fonte compartilhada ainda irregular | Rótulo 6× confirmado | Ainda usa textura e geometria originais |
| Pander | Nome 6× preparado, sem captura em jogo | Não conferido | Não conferido | Não conferido |
| Outros desbloqueáveis | Sem captura específica | Não conferido | Sem rótulo específico | Não conferido |

Para cada novo personagem, percorra sua seleção e uma luta com o pacote em
modo de captura (`DumpTexturePages: true`, limites de largura/altura 1),
identifique os hashes da página de nome e do rótulo do placar, adicione as
fontes originais e só então gere a substituição 6×. Compare ao menos um quadro
da seleção, do carregamento e da luta antes de marcar a linha como validada.

A pausa da primeira fase está em
`analysis/pause_screen_audit/frame_005950.png`; use
`tests/pause_menu.input` para reproduzir. O painel e os rótulos são compostos
sobre o cenário e mudam com a opção selecionada e o idioma. A versão HD
precisará acompanhar esses dois estados, preservar os comandos e funcionar
em todos os cenários, antes de substituir a interface existente.

Ao remasterizar um cenário, separar a arte em camadas de fundo, plano médio e
primeiro plano, mantendo as coordenadas de palco e colisão originais. O
parallax deve deslocar apenas essas camadas segundo a câmera, com fatores de
movimento diferentes por profundidade e bordas preparadas para o movimento.
HUD, dançarinos, câmera de ritmo e relógio da música não devem receber esse
deslocamento. Conferir a partida em movimento, as emendas dos atlas, o FPS e
o sincronismo dos comandos antes de ativar o efeito por padrão.

## Continuar com os demais elementos

1. Percorra cada tela, personagem e fase com o dump de texturas ligado. A
   lista de texturas depende das cenas visitadas. Rode `remaster_inventory.py`
   para achar entradas sem substituição e agrupar os arquivos pelo contexto.
2. Confira cada PNG original na tela do jogo. Para ilustrações independentes,
   gere uma arte por textura e mantenha contorno, pose, recorte, cores e fundo
   transparente. Para letras, logos e UI, preserve espaçamento e alinhamento;
   para atlas e modelos 3D, preserve posições UV e bordas antes de substituir.
3. Salve a arte final em `assets/remaster/`, adicione o nome da textura ao
   manifesto correspondente e faça a instalação com cópia de segurança.
   Nunca troque um lote inteiro de atlas com imagens generativas sem verificar
   as costuras no jogo.
4. Capture a tela em 16:9 a 6× ou mais, compare antes/depois e confira tempo de
   carregamento, consumo de memória e cadência em uma partida completa. O
   ganho de resolução não deve causar queda de desempenho ou afetar a música.

## Direção de arte e prompt dos retratos

Cada retrato foi criado editando **primeiro** o PNG original capturado e
usando **segundo** `source/heat_portrait_generated.png` como referência de
acabamento (no caso de Heat, `assets/widescreen/source/heat_generated.png`).
O pedido ao gerador de imagem foi: *"Edite a primeira imagem em um retrato
remasterizado de alta resolução. Use a segunda apenas como referência de
qualidade: contornos desenhados à mão, cores limpas em cel shading e detalhes
nítidos. Preserve a identidade, proporções, silhueta, pose, orientação,
enquadramento, roupas e acessórios do personagem original. Mantenha fundo e
espaços vazios realmente transparentes. Sem texto, logos, moldura, cenário ou
outros personagens; sem fotorrealismo ou 3D."* Foram acrescentados detalhes
específicos de cada personagem, como o chapéu de Heat, os cachos de Kitty-N
e as tranças de Shorty, para evitar trocas de identidade. Cada saída foi
inspecionada e ajustada a 912 × 1440 para encaixar na textura existente.

As artes remasterizadas podem diferir em pequenos detalhes do pixel original.
A montagem de retratos `analysis/asset_audit/remaster_portraits_contact.png`
permite revisar as nove lado a lado antes de aceitar novos lotes.

## O que fica fora do repositório

As páginas capturadas do disco (`source/*_pages`, `source/battle_prompts`) e tudo
que é só ampliação delas (`fonts/`, `battle_prompts/`, `ui/name_pages/`, parte de
`hud/`, `ui/`, `stage_disco/`, `stage_kitty_floor/`, `stage_kitty_pages/`,
`stage_kitty_environment/`, `stage_shorty_pages/`, `stage_heat_pages/` e
`stage_liquids/`, com originais capturados em `source/liquids/`)
contêm arte original do jogo e são ignorados pelo
git. Recrie-os com os `tools/build_remaster_*.py` a partir das suas capturas. Sem
capturas, `tools/install_remaster_portraits.py --no-dumps` instala só a arte refeita.
