"""Ayudante para probar la interfaz con el mouse en un REAPER PROPIO (-newinst): no toca el REAPER del usuario.
start() lo abre con tests/ui_demo.lua y busca la ventana del FX por el pid; param() lee los sliders por un archivo
(tests/out/cmd.txt -> dump.txt) que atiende el mismo script; stop() mata solo ese proceso."""
import subprocess, time, pathlib, re, os
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tests/out"
DEV = pathlib.Path.home() / "Library/Application Support/REAPER/Effects/Nube Clash Dev"
HEAD = 53                       # titulo de la ventana + cabecera del FX de REAPER (puntos)
WX = WY = GW = GH = 0; PID = None; SEQ = 0


def _dev():
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if git("rev-parse", "--git-dir") != git("rev-parse", "--git-common-dir"):
        DEV.mkdir(parents=True, exist_ok=True); l = DEV / "nube_clash.jsfx"
        if l.is_symlink() or l.exists(): l.unlink()
        l.symlink_to(ROOT / "nube_clash.jsfx"); return "JS:Nube Clash Dev/nube_clash.jsfx"
    return "JS:Nube Clash/nube_clash.jsfx"


def start(mode="quien"):
    global PID, WX, WY, GW, GH
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "fx.txt").write_text(_dev() + "\n"); (OUT / "demo_opts.txt").write_text(f"{mode}\n")
    for n in ("ui.txt", "cmd.txt", "dump.txt"): (OUT / n).unlink(missing_ok=True)
    log = open(OUT / "reaper_ui.log", "w")
    pr = subprocess.Popen(["/Applications/REAPER.app/Contents/MacOS/REAPER", "-newinst", "-nosplash", str(ROOT / "tests/ui_demo.lua")],
                          stdout=log, stderr=log)
    PID = pr.pid; time.sleep(3)
    if "activating running instance" in (OUT / "reaper_ui.log").read_text():
        raise SystemExit("ABORTADO: REAPER no abrio una instancia propia")
    for _ in range(60):
        if (OUT / "ui.txt").exists() and "done" in (OUT / "ui.txt").read_text(): break
        time.sleep(0.5)
    time.sleep(2)
    for _ in range(20):
        out = subprocess.run(["swift", str(ROOT / "tests/winpid.swift"), str(PID)], capture_output=True, text=True).stdout
        w = [l.split(None, 5) for l in out.splitlines() if "Nube Clash" in l]
        if w: break
        time.sleep(0.5)
    else: raise SystemExit("no aparecio la ventana del FX")
    _, x, y, ww, wh, _ = w[0]; WX, WY, GW, GH = int(x), int(y) + HEAD, int(ww), int(wh) - HEAD
    return w[0][0]


def stop():
    if PID and "REAPER -newinst" in subprocess.run(["ps", "-o", "command=", "-p", str(PID)], capture_output=True, text=True).stdout:
        os.kill(PID, 15)
    l = DEV / "nube_clash.jsfx"
    if l.is_symlink(): l.unlink()
    try: DEV.rmdir()
    except OSError: pass


def pt(x, y): return f"{round(WX + x)},{round(WY + y)}"
def front():
    """trae la instancia de la prueba al frente (si otra app tiene el foco, el primer clic solo activa la ventana)"""
    subprocess.run(["osascript", "-e", f'tell application "System Events" to set frontmost of (first process whose unix id is {PID}) to true'],
                   capture_output=True)
def cc(*args):
    front(); subprocess.run(["cliclick", "-w", "150", *args], check=True); time.sleep(0.4)
def wheel(n): subprocess.run(["swift", str(ROOT / "tests/scroll.swift"), str(n)], check=True); time.sleep(0.4)
def shot(path, wid):
    subprocess.run(["screencapture", "-x", "-o", "-l", str(wid), str(path)], check=True); return path
def dump():
    global SEQ
    SEQ += 1; (OUT / "cmd.tmp").write_text(f"{SEQ} dump\n"); os.replace(OUT / "cmd.tmp", OUT / "cmd.txt")
    for _ in range(40):
        d = OUT / "dump.txt"
        if d.exists():
            t = d.read_text()
            if f"seq {SEQ}\n" in t: return {int(a): float(b) for a, b in re.findall(r"^(\d+) (\S+)$", t, re.M)}
        time.sleep(0.1)
    return {}
def param(n): return dump().get(n, float("nan"))
def set(n, v):
    """pone un slider sin clics (para preparar cada caso: un clic perdido no arrastra a los siguientes)"""
    global SEQ
    SEQ += 1; (OUT / "cmd.tmp").write_text(f"{SEQ} set {n} {v}\n"); os.replace(OUT / "cmd.tmp", OUT / "cmd.txt")
    for _ in range(40):
        d = OUT / "dump.txt"
        if d.exists() and f"seq {SEQ}\n" in d.read_text(): break
        time.sleep(0.1)
    time.sleep(0.15)   # que la grafica dibuje el estado nuevo antes del proximo clic
def flush():
    """REAPER a veces no le pasa a la grafica un "soltar" y el apreton siguiente no cuenta como clic. Un clic en el pie
    (zona sin controles) lo limpia; si no estaba pegado, no hace nada."""
    q = pt(500, GH - 13); cc(f"m:{q}", f"dd:{q}", f"du:{q}"); time.sleep(0.2)
def click(x, y):
    """mover, apretar y soltar con 150 ms entre cada uno: un clic instantaneo puede caer entre dos cuadros (60 Hz)"""
    flush(); p = pt(x, y); cc(f"m:{p}", f"dd:{p}", f"du:{p}")
def dclick(x, y):
    flush(); p = pt(x, y); subprocess.run(["cliclick", "-w", "60", f"m:{p}", f"dd:{p}", f"du:{p}", f"dd:{p}", f"du:{p}"], check=True); time.sleep(0.5)
def drag(x0, y0, x1, y1, steps=8):
    flush(); front(); subprocess.run(["swift", str(ROOT / "tests/mouse.swift"), *map(str, (WX + x0, WY + y0, WX + x1, WY + y1, steps))], check=True)
    time.sleep(0.4)
def windows():
    out = subprocess.run(["swift", str(ROOT / "tests/winpid.swift"), str(PID)], capture_output=True, text=True).stdout
    return [l.split(None, 5) for l in out.splitlines()]
def menu_pick(x, y, item, tries=3):
    """abre el menu de gfx_showmenu con un clic en (x, y) y elige la fila `item` (0 = titulo) con un clic. Las teclas no
    le llegan al menu cuando se inyectan, por eso se hace clic. Fila de 24 puntos, la 0 centrada 17 puntos abajo del borde."""
    for _ in range(tries):
        click(x, y); time.sleep(0.8)
        m = [w for w in windows() if len(w) < 6 or not w[5].strip()]
        if m:
            mx, my = int(m[0][1]), int(m[0][2])
            p = f"{mx + 100},{my + 17 + 24 * item}"
            subprocess.run(["cliclick", "-w", "150", f"m:{p}", f"dd:{p}", f"du:{p}"], check=True); time.sleep(0.6)
            return True
    return False
def key(code):
    subprocess.run(["osascript", "-e", f'tell application "System Events" to key code {code}'], check=True); time.sleep(0.4)


# ---------------------------------------------------------------- layout (puntos, ventana por defecto de 1000 x 700)
# medido en la captura (tests/out/ui_quien2.png): leyenda, filas de choques y controles de arriba
def layout():
    L = {}
    L["curva"], L["exig"], L["capturar"], L["reiniciar"] = (245, 22), (431, 22), (552, 22), (638, 22)
    chips = {"808": 34, "Kick": 83, "Rhodes": 140, "Pad": 196, "Voz principal": 263, "Hats": 332}
    L["chip"] = lambda n: (chips[n], 64)
    L["row"] = lambda i: (650, 488 + 36 * i)          # fila i de choques visible
    L["graph"] = lambda f: (44 + (GW - 58) * math.log(f / 20) / math.log(1000), 330)
    return L
import math
