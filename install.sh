#!/bin/zsh
# Instala Nube Clash en REAPER (macOS) como enlaces: el JSFX en Effects/Nube Clash y la accion "Nube Clash - Quien"
# en Scripts/Nube Clash. Los enlaces apuntan al checkout principal aunque esto se corra desde un worktree (un worktree
# se borra al terminar y el plugin quedaba apuntando a nada). Para probar un worktree: tests/probar.sh.
set -e
RES="$HOME/Library/Application Support/REAPER"
DIR="$(cd "$(dirname "$0")" && pwd)"
SRC="$DIR"
if git -C "$DIR" rev-parse --git-dir >/dev/null 2>&1; then
  MAIN="$(dirname "$(git -C "$DIR" rev-parse --path-format=absolute --git-common-dir)")"
  if [ "$MAIN" != "$DIR" ] && [ -f "$MAIN/nube_clash.jsfx" ]; then
    echo "Esto es un worktree: enlazo al checkout principal ($MAIN)."; SRC="$MAIN"
  fi
fi
mkdir -p "$RES/Effects/Nube Clash" "$RES/Scripts/Nube Clash"
ln -sf "$SRC/nube_clash.jsfx" "$RES/Effects/Nube Clash/nube_clash.jsfx"
ln -sf "$SRC/Nube Clash - Quien.lua" "$RES/Scripts/Nube Clash/Nube Clash - Quien.lua"
[ -f "$RES/Effects/Nube Clash/nube_clash.jsfx" ] || { echo "ERROR: el enlace del JSFX no llega a un archivo"; exit 1; }
[ -f "$RES/Scripts/Nube Clash/Nube Clash - Quien.lua" ] || { echo "ERROR: el enlace de la accion no llega al script"; exit 1; }
echo "Listo: en REAPER busca \"Nube Clash\" (JS: Nube Clash) y ponlo al final del master."
echo "La accion (una sola vez): Acciones > Mostrar lista > Nueva accion > Cargar ReaScript >"
echo "  $RES/Scripts/Nube Clash/Nube Clash - Quien.lua   (con ReaPack se registra sola)"
