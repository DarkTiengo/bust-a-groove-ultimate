; Instalador Windows: só para o usuário atual, sem pedir administrador.
Unicode true
!include "MUI2.nsh"
!define NOME "Bust A Groove 2"
!define EXE "Bust_A_Groove_2_Recompiled.exe"
!define CHAVE "Software\Microsoft\Windows\CurrentVersion\Uninstall\BustAGroove2Recompiled"
Name "${NOME}"
OutFile "${SAIDA}"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\BustAGroove2"
InstallDirRegKey HKCU "${CHAVE}" "InstallLocation"
SetCompressor /SOLID lzma
!define MUI_ICON "icone.ico"
!define MUI_UNICON "icone.ico"
!define MUI_WELCOMEPAGE_TEXT "$(BoasVindas)"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\${EXE}"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "PortugueseBR"
!insertmacro MUI_LANGUAGE "English"
LangString BoasVindas ${LANG_PORTUGUESEBR} "Este programa instala o ${NOME} Recompiled.$\r$\n$\r$\nVocê vai precisar do seu disco do jogo, versão americana (SLUS-01159), em .cue/.bin ou .chd. Ele não vem aqui: o jogo pergunta onde está na primeira vez.$\r$\n$\r$\nUma atualização mantém seus saves e ajustes."
LangString BoasVindas ${LANG_ENGLISH} "This installs ${NOME} Recompiled.$\r$\n$\r$\nYou need your own US disc of the game (SLUS-01159) as .cue/.bin or .chd. It is not included: the game asks for it the first time.$\r$\n$\r$\nUpdating keeps your saves and settings."
LangString AtalhoControle ${LANG_PORTUGUESEBR} "${NOME} (tela para controle)"
LangString AtalhoControle ${LANG_ENGLISH} "${NOME} (controller screen)"

Section
  SetOutPath "$INSTDIR"
  RMDir /r "$INSTDIR\mods\bundled"
  RMDir /r "$INSTDIR\mods\texture-packs\SLUS-01159\replacements"
  File /r /x state.toml "${ORIGEM}/*"
  ; Mods já escolhidos pelo jogador ficam como estão.
  IfFileExists "$INSTDIR\mods\state.toml" mods_prontos
    SetOutPath "$INSTDIR\mods"
    File "${ORIGEM}/mods/state.toml"
    SetOutPath "$INSTDIR"
  mods_prontos:
  File "icone.ico"
  CreateDirectory "$SMPROGRAMS\${NOME}"
  CreateShortcut "$SMPROGRAMS\${NOME}\${NOME}.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\icone.ico"
  CreateShortcut "$SMPROGRAMS\${NOME}\$(AtalhoControle).lnk" "$INSTDIR\${EXE}" "--couch" "$INSTDIR\icone.ico"
  CreateShortcut "$DESKTOP\${NOME}.lnk" "$INSTDIR\${EXE}" "" "$INSTDIR\icone.ico"
  WriteUninstaller "$INSTDIR\desinstalar.exe"
  WriteRegStr HKCU "${CHAVE}" "DisplayName" "${NOME} Recompiled"
  WriteRegStr HKCU "${CHAVE}" "DisplayIcon" "$INSTDIR\icone.ico"
  WriteRegStr HKCU "${CHAVE}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${CHAVE}" "UninstallString" '"$INSTDIR\desinstalar.exe"'
  WriteRegDWORD HKCU "${CHAVE}" "NoModify" 1
  WriteRegDWORD HKCU "${CHAVE}" "NoRepair" 1
SectionEnd

Section "Uninstall"
  ; Saves (saves\) e ajustes (settings.toml) ficam de propósito.
  RMDir /r "$INSTDIR\assets"
  RMDir /r "$INSTDIR\bios"
  RMDir /r "$INSTDIR\licenses"
  RMDir /r "$INSTDIR\mods"
  RMDir /r "$INSTDIR\postfx"
  RMDir /r "$INSTDIR\translations"
  Delete "$INSTDIR\${EXE}"
  Delete "$INSTDIR\${EXE}.execution.json"
  Delete "$INSTDIR\Bust_A_Groove_2_Recompiled.execution.json"
  Delete "$INSTDIR\game.toml"
  Delete "$INSTDIR\settings.default.toml"
  Delete "$INSTDIR\LEIA-ME.txt"
  Delete "$INSTDIR\icone.ico"
  Delete "$INSTDIR\icone.png"
  Delete "$INSTDIR\desinstalar.exe"
  RMDir "$INSTDIR"
  Delete "$DESKTOP\${NOME}.lnk"
  RMDir /r "$SMPROGRAMS\${NOME}"
  DeleteRegKey HKCU "${CHAVE}"
SectionEnd
