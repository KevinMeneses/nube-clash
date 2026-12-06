#!/bin/zsh
# Para probar a mano esta version sin tocar la instalada: enlaza este nube_clash.jsfx en Effects/Nube Clash Dev.
# En REAPER: FX browser -> carpeta "Nube Clash Dev" (o busca "Nube Clash Dev/nube_clash"). Al terminar:
# tests/probar.sh limpiar
cd "$(dirname "$0")/.."
DEV="$HOME/Library/Application Support/REAPER/Effects/Nube Clash Dev"
if [ "$1" = limpiar ]; then
  rm -f "$DEV/nube_clash.jsfx"; rmdir "$DEV" 2>/dev/null; echo "Borrado Nube Clash Dev"
else
  mkdir -p "$DEV"; ln -sf "$PWD/nube_clash.jsfx" "$DEV/nube_clash.jsfx"
  echo "Listo: en REAPER, FX browser -> JS -> Nube Clash Dev. Para quitarlo: tests/probar.sh limpiar"
fi
