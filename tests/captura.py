"""Captura de la ventana en un REAPER propio (-newinst) con la mezcla de prueba sonando (master en -inf: no suena).
No mueve el mouse ni necesita el foco. Uso: python tests/captura.py [quien|mezcla] [archivo.png] [segundos] [ancho alto]"""
import sys, time, pathlib, subprocess, os
ROOT = pathlib.Path(__file__).resolve().parent.parent; OUT = ROOT / "tests/out"
DEV = pathlib.Path.home() / "Library/Application Support/REAPER/Effects/Nube Clash Dev"
mode = sys.argv[1] if len(sys.argv) > 1 else "quien"
path = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "docs/captura.png"
secs = float(sys.argv[3]) if len(sys.argv) > 3 else 14


def git(*a): return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


OUT.mkdir(parents=True, exist_ok=True)
dev = git("rev-parse", "--git-dir") != git("rev-parse", "--git-common-dir")
if dev:
    DEV.mkdir(parents=True, exist_ok=True); l = DEV / "nube_clash.jsfx"
    if l.is_symlink() or l.exists(): l.unlink()
    l.symlink_to(ROOT / "nube_clash.jsfx")
(OUT / "fx.txt").write_text(("JS:Nube Clash Dev/nube_clash.jsfx" if dev else "JS:Nube Clash/nube_clash.jsfx") + "\n")
(OUT / "demo_opts.txt").write_text(mode + "\n"); (OUT / "ui.txt").unlink(missing_ok=True)
while True:
    try: os.mkdir("/tmp/nube-reaper.lock"); break
    except FileExistsError: time.sleep(5)
pid = None
try:
    log = open(OUT / "reaper_ui.log", "w")
    pr = subprocess.Popen(["/Applications/REAPER.app/Contents/MacOS/REAPER", "-newinst", "-nosplash", str(ROOT / "tests/ui_demo.lua")], stdout=log, stderr=log)
    pid = pr.pid; time.sleep(3)
    if "activating running instance" in (OUT / "reaper_ui.log").read_text(): raise SystemExit("ABORTADO: REAPER no abrio una instancia propia")
    for _ in range(60):
        if (OUT / "ui.txt").exists() and "done" in (OUT / "ui.txt").read_text(): break
        time.sleep(0.5)
    time.sleep(secs)
    w = []
    for _ in range(20):
        out = subprocess.run(["swift", str(ROOT / "tests/winpid.swift"), str(pid)], capture_output=True, text=True).stdout
        w = [l.split(None, 5) for l in out.splitlines() if "Nube Clash" in l]
        if w: break
        time.sleep(0.5)
    if not w: raise SystemExit("no aparecio la ventana del FX")
    subprocess.run(["screencapture", "-x", "-o", "-l", w[0][0], str(path)], check=True)
    print("captura", path, w[0][3], "x", w[0][4])
finally:
    if pid and "REAPER -newinst" in subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout:
        os.kill(pid, 15)
    if dev:
        (DEV / "nube_clash.jsfx").unlink(missing_ok=True)
        try: DEV.rmdir()
        except OSError: pass
    try: os.rmdir("/tmp/nube-reaper.lock")
    except OSError: pass
