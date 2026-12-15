# Medição de comandos e sincronização — Bust A Groove 2

Data: 8 de dezembro de 2026. Jogo: `SLUS-01159`, primeira fase, Heat contra
Hiro. Runtime: PSXRecomp `3b68616cb5ae6cf61b8530edaf317006d41115aa`,
Linux, OpenGL em NVIDIA RTX 4060 Laptop; captura determinística em software
1×. A frequência nominal de apresentação foi 59,94 Hz (16,683 ms/quadro).

## Comandos

A partir do mesmo estado local da fase, cada tentativa pressionou CIRCLE por
**um único quadro** no quarto tempo, exatamente como o [manual do
jogo](https://www.videogamemanual.com/ps1/Bust%20A%20Groove%202%20%28USA%29.pdf#page=6)
descreve. A pontuação de Heat no quadro 100 determinou o resultado.

| Quadro do pulso | Resultado no quadro 100 |
| --- | ---: |
| 55–57 | 0 (MISS) |
| 58–61 | 300 |
| **62–64** | **330** |
| 65–68 | 300 |
| 69–72 | 0 (MISS) |

São **11 quadros consecutivos aceitos** para essa batida. O centro de melhor
pontuação ocupa três quadros. Uma segunda varredura com pulsos de dois quadros
teve as mesmas bordas, sem perda em quadros alternados. Isso mostra que, nesse
trecho, a entrada roteirizada de um quadro alcança o julgamento do jogo em
todos os quadros testados. A tolerância e as pontuações pertencem ao jogo; não
medem a latência física de um controle USB.

No pulso central do quadro 63, a imagem permaneceu idêntica à execução sem
entrada até o quadro 73. A pontuação começou a aparecer no quadro 74 (60
pontos) e chegou a 330 ao longo da animação. Assim, a resposta **visual**
começou 11 quadros, ou 183,5 ms, após o comando; não se deve somar esse tempo
à latência do controle. Em outro teste, o CROSS do menu no quadro 5450 iniciou
o fade no 5454: 4 quadros, ou 66,7 ms, incluindo a animação do menu.

## Áudio e vídeo

A captura PCM estéreo da fase produziu 882.735 quadros de amostra a 44,1 kHz,
equivalentes a **20,0167 s**. A separação nominal entre os quadros de vídeo
7400 e 8600 é **20,0200 s**; a diferença de extremidade foi **−3,3 ms**, menor
que um quadro de vídeo. Nenhum dos 201 blocos de 100 ms teve RMS abaixo de 100
unidades PCM. Uma captura curta de 300 quadros produziu exatamente 220.500
amostras (5,000 s). A pequena diferença de extremidade inclui o ponto em que
o capturador inicia e para a gravação; não é uma medida de deriva contínua.

Para medir a saída real, o jogo foi executado com áudio SDL e OpenGL, usando
o mesmo estado da fase e 40 s de estabilização antes de cada amostra de cerca
de 10 s. Os contadores `audio_stats` do servidor local deram:

| Meta do buffer | Resolução interna | Buffer observado, mín./mediana/máx. | Underruns | Amostras descartadas |
| ---: | ---: | ---: | ---: | ---: |
| 180 ms | 1× | 157,2 / 167,6 / 189,9 ms | 0 | 0 |
| 60 ms | 1× | 36,3 / 54,0 / 67,2 ms | 0 | 0 |
| **60 ms** | **4×** | **38,0 / 55,6 / 69,0 ms** | **0** | **0** |

Por isso o projeto agora usa `[audio] buffer_ms = 60`. O ganho mediano no
buffer, comparando os testes 1×, foi de **113,6 ms**. Esse contador mede apenas
o buffer do bridge de áudio; o dispositivo, o monitor e o controle adicionam
latências próprias. A captura PCM abre sem dispositivo de áudio e não substitui
uma gravação acústica simultânea de tela e alto-falantes. Ainda falta comparar
a fase com o console/emulador de referência e medir a cadeia física de entrada
e saída em diferentes PCs.

## Batida × música ao longo da fase (15 de dezembro de 2026)

As medições acima cobrem trechos curtos e não viam uma deriva lenta. O jogo lê
a posição do CD (GetlocL) só no início da música. Depois, o callback de vblank
incrementa `0x8008A354` e a batida vem da tabela em `0x8005F7E0`, gerada como
`início + i × vblanks/batidas`. Nada ressincroniza com o áudio.

| Música capturada | BPM medido no áudio do CD | Vblanks por batida | Vblank presumido pela tabela |
| --- | ---: | ---: | ---: |
| 1 | 132,00 | 27,198 | 59,83 Hz |
| 2 | 125,04 | 28,705 | 59,82 Hz |

O console NTSC tem 59,826 Hz; o framework usava 60,00 Hz. Diferença acumulada
entre a batida do áudio e a da tabela, em relação ao início:

| Instante | 60,00 Hz (antes) | 59,826 Hz (depois) |
| ---: | ---: | ---: |
| 54 s | −115 ms | +1 ms |
| 98 s | −231 ms | −20 ms |
| 143 s | −357 ms | +15 ms |

Em tempo real (tela cheia, 4×, painel de 165 Hz, 110 s): vblank do jogo de
16,715 ms em média (ideal 16,715) com desvio de 0,46 ms, 737,139 amostras por
vblank (ideal 737,138), fila de áudio de 31 a 78 ms, nenhum underrun ou
descarte. A correção média de taxa do áudio caiu de cerca de −0,1 % para
−0,004 %.

### Sessão jogada na fase da Comet (15/12/2026)

Cerca de 16 minutos em tela cheia, 165 Hz, 4x, com jogador (59.411 quadros).

- **Imagem parada por 485 ms:** ocorreu 4 vezes, sempre entre partidas. Nas
  três que o histórico de CD cobre, a música já tinha recebido Pause e o jogo
  lia dados do disco (ReadN) por 16 vblanks. É carregamento do jogo, não
  travamento durante a dança. As execuções automáticas anteriores tinham a
  mesma assinatura (19 vblanks sem desenhar), mas sem histórico de CD.
- **Música atrasada depois de acelerar:** o jogo passou de 59,83 Hz em rajadas
  (até ~200 Hz) entre os quadros 34383 e 36243, e a fila de áudio subiu de
  ~55 para 281 ms, levando cerca de um minuto para voltar. O atalho de
  acelerar é Tab e o jogador confirmou ter usado Alt+Tab: se o Alt é solto
  antes do Tab, ou o foco volta com o Tab pressionado, o jogo via só Tab. O
  patch `psxrecomp-alt-tab-turbo.diff` ignora esse Tab até ele ser solto. O
  atraso depois de acelerar é corrigido pelo
  mod `bag2.fix.audio-sync`: com Tab por 4 s em teste fora da tela, a fila
  voltou a ~75 ms em 1 s; sem o mod, 281 ms e ainda 94 ms após 25 s. Ao soltar
  Tab há uma falha curta de áudio (1 underrun).
- **Engasgos a cada 60 vblanks:** 208 dos 244 atrasos acima de 3 ms caíram em
  múltiplos de 60. A gravação de replays resume o estado do jogo nesse mesmo
  intervalo, a 2,2 ms de CPU por vez (gdb, nos menus). `jogar.sh` agora a
  desliga. Numa segunda sessão em tela cheia sem a gravação
  (6,7 min, 24.062 quadros), nenhum dos 400 quadros múltiplos de 60 atrasou
  mais de 0,7 ms; no mesmo trecho da primeira, 12 passaram de 1 ms (máximo
  4,96 ms). Os engasgos fortes da primeira sessão vieram depois dos 8 min,
  duração que a segunda não atingiu. A fila de áudio ficou entre 34 e 74 ms,
  sem falhas nem rajadas de velocidade, mesmo com Alt+Tab (confirmado pelo
  jogador).

## Repetição

Os scripts usam o disco local, o build em `build-release/` e o estado em
`saves/openbios/state_80038270_slot09.pst`. Capturas e JSON detalhados ficam
em `analysis/timing_probe/`, ignorado pelo versionamento.

```bash
python3 tools/analyze_timing.py
python3 tools/sweep_command_window.py --first 55 --last 72 --pulse-frames 1
python3 tools/measure_live_audio.py --state-slot 9 --settle-seconds 40 --resolution 4x
```

`measure_live_audio.py` usa `--hidden-window` intencionalmente. O comando de
execução normal no [README](README.md) abre uma janela visível.
