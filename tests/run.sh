#!/bin/zsh
# Renderiza los casos en un REAPER PROPIO (-newinst: instancia aparte, no toca el REAPER del usuario) y verifica la
# respuesta. NUBE_CASE=patron,patron corre solo algunos. Desde un worktree prueba un enlace aparte
# (Effects/Nube Clash Dev) para no cambiar el plugin instalado; lo borra al terminar.
cd "$(dirname "$0")/.."
PY=${NUBE_PY:-python3}   # necesita numpy, scipy y soundfile
[ -f tests/signals/mix.wav ] || $PY tests/make_signals.py
# tests/run.sh perf = CPU (tests/perf.lua, 10 instancias por configuracion; escribe tests/out/perf.txt)
# tests/run.sh var = CPU rapido de variantes (tests/perf_var.lua lee tests/out/perf_cfg.txt; los .jsfx de tests/out/var/
#   se enlazan en Effects/Nube Clash Dev con su nombre y se borran al terminar)
mkdir -p tests/out
if [ "$1" = perf ]; then SCRIPT=perf.lua; LOG=tests/out/perf.txt
elif [ "$1" = var ]; then SCRIPT=perf_var.lua; LOG=tests/out/perf_var.txt; else SCRIPT=render_cases.lua; LOG=tests/out/log.txt; fi
rm -f $LOG tests/out/only.txt
[ -n "$NUBE_CASE" ] && echo "$NUBE_CASE" > tests/out/only.txt
DEV="$HOME/Library/Application Support/REAPER/Effects/Nube Clash Dev"
if [ "$(git rev-parse --git-dir)" != "$(git rev-parse --git-common-dir)" ]; then
  mkdir -p "$DEV"; ln -sf "$PWD/nube_clash.jsfx" "$DEV/nube_clash.jsfx"
  [ "$1" = var ] && for v in tests/out/var/*.jsfx(N); do ln -sf "$PWD/$v" "$DEV/var_${v:t}"; done
  echo "JS:Nube Clash Dev/nube_clash.jsfx" > tests/out/fx.txt
  trap 'rm -f "$DEV/nube_clash.jsfx"; rmdir "$DEV" 2>/dev/null' EXIT
else
  echo "JS:Nube Clash/nube_clash.jsfx" > tests/out/fx.txt
fi
until mkdir /tmp/nube-reaper.lock 2>/dev/null; do sleep 5; done
trap 'rmdir /tmp/nube-reaper.lock 2>/dev/null; rm -f "$DEV/nube_clash.jsfx" "$DEV"/var_*.jsfx(N); rmdir "$DEV" 2>/dev/null' EXIT
OUTR=$(mktemp)
/Applications/REAPER.app/Contents/MacOS/REAPER -newinst -nosplash "$PWD/tests/$SCRIPT" >"$OUTR" 2>&1 & RPID=$!
sleep 3
if grep -q "activating running instance" "$OUTR" || ! ps -p $RPID >/dev/null; then
  echo "ABORTADO: REAPER no abrió una instancia propia"; cat "$OUTR"; exit 3
fi
for i in $(seq 1 1800); do grep -q done $LOG 2>/dev/null && break; ps -p $RPID >/dev/null || break; sleep 1; done
sleep 2; ps -o command= -p $RPID 2>/dev/null | grep -q "REAPER -newinst" && kill $RPID
[ "$1" = perf -o "$1" = var ] && { cat $LOG; exit 0; }
grep -q done tests/out/log.txt || { echo "REAPER no terminó (¿diálogo abierto?)"; exit 1; }
grep -i error tests/out/log.txt
$PY tests/check.py
