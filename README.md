# Bust A Groove 2 Recompiled

**English** · [Português](README.pt-BR.md)

An unofficial native PC version of *Bust A Groove 2* (PlayStation, 2000), built
with [PSXRecomp](https://github.com/RetroPortingToolKit/psxrecomp). It is not an
emulator image and **no game data is included**: the installer translates the
code from **your own disc** on your own computer.

- Native 16:9 stages, up to 4K, with steady 3D geometry
- Modern lighting: neon signs, lamps and lit floors cast real light; soft shadows,
  floor reflections, glow on fire and explosions, color grading
- Redrawn HD art for portraits, title, backgrounds and parts of the interface
- Launcher made for a controller, opened automatically in Steam Game Mode
- English and Brazilian Portuguese
- Button icons that follow what you are using, keyboard or controller

## What you need

- A 64-bit (x86-64) Linux PC with an OpenGL GPU
- Your US disc, **SLUS-01159**, as `.cue` + `.bin` with a single track
  (the `.bin` alone also works, and `.chd` if `chdman` is installed).
  `--disc` accepts the `.cue`, the `.bin` or the `.chd`.
  SHA-1 of the `.bin`: `451e6a20f719c0cb718c1eea3575f7959627a5bb`
- Internet access (about 800 MB to download, once), about 4 GB of free space
  and 8 GB of RAM for the build
- `git`, `curl`, Python 3, ImageMagick and the Liberation Sans font. Bazzite
  ships all of them; on other distributions the script installs what is missing

You do not need a PlayStation BIOS; the free OpenBIOS is used.

## Install on Linux

```bash
git clone https://github.com/DarkTiengo/bust-a-groove-ultimate.git
cd bust-a-groove-ultimate
./install.sh --disc "/path/to/your/disc.cue"
```

The script downloads PSXRecomp's prebuilt build kit once (clang, CMake, Ninja,
SDL3 and Python, kept in `~/.local/share/retcomm`), checks the disc, compiles,
and installs to `~/.local/share/BustAGroove2`. The game then appears in your
applications menu. No compilers or libraries are installed on the system, and
`.bashrc` is left alone.

| Option | Effect |
| --- | --- |
| `--steam` | also add a Steam shortcut |
| `--yes` | ask nothing |
| `--no-deps` | do not install system packages |
| `--system-tools` | compilers and SDL3 from system packages instead of the kit (many packages; on Bazzite/SteamOS, inside a Distrobox) |
| `--dir DIR` | install somewhere else |
| `--jobs N` | parallel compile jobs; lower it if memory runs out |

Missing packages are installed on Arch, Fedora, Debian/Ubuntu and their derivatives.

### Bazzite and SteamOS (Game Mode)

1. Switch to **Desktop Mode** and open a terminal.
2. Run the commands above with `--steam`. On Bazzite nothing needs to be
   installed. If one of the tools above is missing (as on SteamOS), the script
   builds inside a [Distrobox](https://distrobox.it) container.
3. Go back to **Game Mode**: the game is under Library › Non-Steam.

If the shortcut does not show up, use *Add a Non-Steam Game* in Steam and pick
**Bust A Groove 2**.

## Playing

In the controller launcher, the D-pad moves and changes values, **A** selects,
**B** goes back and **Start** plays. On the desktop, press the **Controle**
button in the launcher or start the game with `--couch`.

| PlayStation | Keyboard (default) |
| --- | --- |
| D-pad | Arrow keys |
| ✕ ○ □ △ | X S Z A |

Alt+Enter toggles full screen. Set **Modern lighting** to Light or Off, or lower
the **3D resolution**, if the game does not hold 60 fps.

## Update and uninstall

```bash
git pull && ./install.sh          # update
./install.sh --uninstall          # uninstall
./install.sh --purge              # uninstall and delete everything
```

Updating keeps your saves and settings. `--uninstall` removes the game and its
menu shortcut, then asks whether to also delete your saves, the build files in
the project folder (about 1.3 GB), the copy of your disc, the build kit
(2.5 GB) and the Distrobox container. The default answer is no; `--uninstall --yes` asks nothing and only
removes the game. `--purge` deletes all of it without asking. Your original
disc file is never touched. A Steam shortcut has to be removed in Steam itself.

Without the project folder, `~/.local/share/BustAGroove2/desinstalar.sh`
removes the game and keeps the saves.

## Windows

There is no ready-made download, because the program contains code translated from
the game. On a Linux PC with Docker you can build a Windows installer for your
own use, after `install.sh` has finished:

```bash
packaging/empacotar.sh windows      # creates dist/BustAGroove2-windows.exe
```

It has been tested only under Wine. Windows may warn that it is unsigned.

## Troubleshooting

- **"This is not the supported disc"**: only the US version with the SHA-1 above works.
- **The compiler is killed**: not enough memory; try `--jobs 1`.
- **"has local changes"**: move the `psxrecomp` or `recomp-ui` folder away and run again.

## What is in this repository

Tools, configuration, patches and art redrawn for this project. Disc images,
the original textures and their upscales, the generated code and ready-made
installers are deliberately left out. **Please do not publish the packages you build.**

Technical notes, in Portuguese: [docs/DESENVOLVIMENTO.md](docs/DESENVOLVIMENTO.md).

## Legal

A non-commercial fan project, not affiliated with or endorsed by the owners of
*Bust A Groove*, whose names, characters and game belong to them. PSXRecomp is
under the PolyForm Noncommercial license; see its repository for the terms.
