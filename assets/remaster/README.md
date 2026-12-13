# Remaster gráfico de Bust A Groove 2

O alvo é uma remasterização visual progressiva do jogo todo. A primeira entrega
refaz **nove retratos 2D da seleção de personagens** em vez de apenas ampliar
os pixels do PlayStation. Eles são PNGs transparentes de 912 × 1440 (6× os
originais de 152 × 240), em `portraits/`. Os PNGs maiores retornados pelo
gerador estão em `source/`. `manifest.json` associa cada arte ao identificador
exato da textura capturada pelo runtime.

O pacote atual cobre as 631 texturas **já capturadas**. Além dos retratos,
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
Esses elementos já ocupam planos 3D distintos, então acompanham a câmera com
parallax geométrico sem pós-processamento. O lote não altera modelos,
animação, HUD ou relógio da música.
O lote seguinte, `stage_objects_manifest.json`, adiciona detalhe de superfície
em 19 texturas capturadas: cinco partes dos sofás e uma mesa da discoteca,
duas superfícies de madeira de outro palco e 11 materiais industriais
(grade, parede, três tonalidades de concreto, três painéis da jaula, duas
travessas e um sinalizador). Todas mantêm a máscara alfa,
o recorte e as coordenadas UV originais. Os materiais de madeira e concreto
ainda precisam de conferência dentro de suas respectivas lutas.
O estúdio da Kitty-N recebeu um fundo 2D novo, pintado como uma cena única e
recortado nas mesmas 16 peças de 64 × 44 pixels do atlas original. A arte-base
está em `source/kitty_studio_backdrop_generated.png`; o jogo usa as 16 imagens
de `stage_kitty/` em 4×. A comparação em jogo está em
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
O primeiro lote do Sushi Planet está em `stage_sushi_props/`: oito texturas de
cerca, parede de madeira, pedra e placas de neon, todas em 4×. Os recortes
sobrepostos preservam as posições do atlas; as oito máscaras alfa também
foram conferidas. O cenário é acessível pelo teste de dois jogadores
`tests/stage_sushi_probe.input` (Heat × Comet, fase Comet). A seta e o letreiro
vertical foram conferidos no jogo; o detalhe extra é sutil na distância da
câmera. A textura de pedra deste lote não corresponde ao piso grande visível
na dança; esse piso ainda precisa ter seu upload identificado.
O outdoor quadrado do Sushi Boy recebeu uma restauração visual mais forte:
`source/comet_sushi_billboard_generated.png` conserva a composição da placa
original, e `stage_comet_billboard/` contém as variantes iluminada e apagada
em 4×, com alfa idêntico aos uploads originais. A
comparação dentro do jogo está em
`analysis/stage_comet_billboard_final/outdoor_antes_depois.jpg`.
O teste de 400 quadros durante Heat × Comet não indicou regressão do lote:
9313,6 ms com as dez novas texturas contra 9480,1 ms com os dez uploads
genéricos em 4×, ambos no llvmpipe. Esses números não representam FPS na GPU
física. Nos dois casos, o runtime registrou um erro de memória ao encerrar o
teste após salvar as capturas; o defeito não foi causado por estas texturas.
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
python3 tools/build_stage_object_textures.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_objects_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_objects_manifest.json
python3 tools/build_stage_kitty_backdrop.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_kitty_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_kitty_manifest.json
python3 tools/build_stage_studio_props.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_studio_props_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_studio_props_manifest.json
python3 tools/build_stage_sushi_props.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_sushi_props_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_sushi_props_manifest.json
python3 tools/build_stage_comet_billboard.py
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_comet_billboard_manifest.json --check
python3 tools/install_remaster_portraits.py --manifest assets/remaster/stage_comet_billboard_manifest.json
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
`hud/`, `ui/` e `stage_disco/`) contêm arte original do jogo e são ignorados pelo
git. Recrie-os com os `tools/build_remaster_*.py` a partir das suas capturas. Sem
capturas, `tools/install_remaster_portraits.py --no-dumps` instala só a arte refeita.
