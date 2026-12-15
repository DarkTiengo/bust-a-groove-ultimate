# Bust A Groove 2 Recompiled

[English](README.md) · **Português**

Versão nativa não oficial de *Bust A Groove 2* (PlayStation, 2000) para PC, feita
com o [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp). **Nenhum
dado do jogo vem junto**: o instalador traduz o código a partir do **seu próprio
disco**, no seu computador.

- Fases em 16:9 de verdade, até 4K, com geometria 3D estável
- Iluminação moderna: letreiros, luminárias e pisos acesos iluminam de verdade;
  sombras macias, reflexos no piso, brilho no fogo e nas explosões e cor
- Arte HD refeita nos retratos, título, fundos e partes da interface
- Launcher feito para controle, que abre sozinho no modo jogo da Steam
- Português do Brasil e inglês
- Ícones dos botões que acompanham o que você usa, teclado ou controle

## Do que você precisa

- PC Linux de 64 bits (x86-64) com placa de vídeo OpenGL
- O seu disco americano, **SLUS-01159**, em `.cue` + `.bin` com uma única trilha
  (o `.bin` sozinho também serve, e o `.chd` se o `chdman` estiver instalado).
  Pode apontar `--disc` para o `.cue`, o `.bin` ou o `.chd`.
  SHA-1 do `.bin`: `451e6a20f719c0cb718c1eea3575f7959627a5bb`
- Internet (cerca de 800 MB para baixar, uma vez só), cerca de 4 GB livres e
  8 GB de memória para compilar
- `git`, `curl`, Python 3, ImageMagick e a fonte Liberation Sans. O Bazzite já
  vem com todos; em outras distros o script instala o que faltar

Não é preciso BIOS do PlayStation; o jogo usa o OpenBIOS, que é livre.

## Instalar no Linux

```bash
git clone https://github.com/DarkTiengo/bust-a-groove-ultimate.git
cd bust-a-groove-ultimate
./install.sh --disc "/caminho/do/seu/disco.cue"
```

O script baixa uma vez o kit de compilação pronto do PSXRecomp (clang, CMake,
Ninja, SDL3 e Python já compilados, guardado em `~/.local/share/retcomm`), confere
o disco, compila e instala em `~/.local/share/BustAGroove2`. Depois o jogo
aparece no menu de aplicativos. Não instala compiladores nem bibliotecas no
sistema e não mexe no `.bashrc`.

| Opção | O que faz |
| --- | --- |
| `--steam` | cria também o atalho na Steam |
| `--yes` | não faz perguntas |
| `--no-deps` | não instala pacotes do sistema |
| `--system-tools` | usa compiladores e SDL3 dos pacotes do sistema em vez do kit (muitos pacotes; no Bazzite/SteamOS, dentro de um Distrobox) |
| `--dir PASTA` | instala em outro lugar |
| `--jobs N` | compilações em paralelo; diminua se faltar memória |

Os pacotes que faltarem são instalados no Arch, Fedora, Debian/Ubuntu e derivados.

### Bazzite e SteamOS (modo jogo)

1. Vá para o **modo desktop** e abra um terminal.
2. Rode os comandos acima com `--steam`. No Bazzite não é preciso instalar
   nada. Se faltar alguma das ferramentas acima (como no SteamOS), o script
   compila dentro de um contêiner [Distrobox](https://distrobox.it).
3. Volte ao **modo jogo**: o jogo está em Biblioteca › Não Steam.

Se o atalho não aparecer, use *Adicionar um jogo não Steam* na Steam e escolha
**Bust A Groove 2**.

## Como jogar

Na tela para controle, o direcional move e muda os valores, **A** confirma, **B**
volta e **Start** joga. No desktop, use o botão **Controle** do launcher ou abra o
jogo com `--couch`.

| PlayStation | Teclado (padrão) |
| --- | --- |
| Direcional | Setas |
| ✕ ○ □ △ | X S Z A |

Alt+Enter alterna a tela cheia. Se o jogo não mantiver 60 fps, passe a
**Iluminação moderna** para Leve ou Desligada, ou diminua a **Resolução 3D**.

## Atualizar e desinstalar

```bash
git pull && ./install.sh          # atualizar
./install.sh --uninstall          # desinstalar
./install.sh --purge              # desinstalar e apagar tudo
```

Atualizar mantém seus saves e ajustes. O `--uninstall` remove o jogo e o atalho
do menu e depois pergunta se também deve apagar os saves, os arquivos de
compilação na pasta do projeto (cerca de 1,3 GB), a cópia do seu disco, o kit
de compilação (2,5 GB) e o contêiner Distrobox. A resposta padrão é não; `--uninstall --yes` não pergunta nada e só
remove o jogo. O `--purge` apaga tudo sem perguntar. O seu arquivo de disco
original nunca é mexido. Um atalho na Steam precisa ser removido pela Steam.

Sem a pasta do projeto, `~/.local/share/BustAGroove2/desinstalar.sh` remove o
jogo e mantém os saves.

## Windows

Não há download pronto, porque o programa contém código traduzido do jogo. Num
Linux com Docker, depois que o `install.sh` terminar, você pode gerar um
instalador para uso próprio:

```bash
packaging/empacotar.sh windows      # cria dist/BustAGroove2-windows.exe
```

Ele só foi testado no Wine. O Windows pode avisar que não tem assinatura.

## Problemas comuns

- **"Este não é o disco suportado"**: só funciona a versão americana com o SHA-1 acima.
- **O compilador é encerrado**: falta memória; tente `--jobs 1`.
- **"tem mudanças locais"**: tire a pasta `psxrecomp` ou `recomp-ui` do lugar e rode de novo.

## O que há neste repositório

Ferramentas, configuração, patches e a arte refeita para este projeto. Imagens do
disco, texturas originais e suas ampliações, código gerado e instaladores prontos
ficam de fora de propósito. **Não publique os pacotes que você gerar.**

Notas técnicas: [docs/DESENVOLVIMENTO.md](docs/DESENVOLVIMENTO.md).

## Aviso legal

Projeto de fã, sem fins comerciais e sem ligação com os donos de *Bust A Groove*,
a quem pertencem os nomes, personagens e o jogo. O PSXRecomp usa a licença
PolyForm Noncommercial; veja os termos no repositório dele.
