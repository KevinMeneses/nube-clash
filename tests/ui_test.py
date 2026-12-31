"""Prueba de la interfaz con el mouse real en un REAPER propio (modo Quien, mezcla de prueba de seis pistas sonando con
el master en -inf). Cada accion se verifica leyendo sliders; cada caso prepara su estado sin clics (ui.set), asi un clic
perdido no arrastra a los demas. No tocar el mouse ni el teclado mientras corre. Capturas en tests/out/ui_*.png."""
import sys, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ui
fails = 0; lost = 0
CHIP, ROW = 32, 33          # sliders de la interfaz: pista elegida (0 = todas), choque marcado (0 = ninguno)


def check(name, cond, got=""):
    global fails
    fails += not cond; print(f"{'OK ' if cond else 'MAL'} {name}  {got}", flush=True)


def act(name, fn, sl, want, reset=None, tol=0.01, tries=5):
    """hace la accion y verifica el slider; si no llego, vuelve al estado de antes y repite (REAPER pierde clics)"""
    global lost
    v = None
    for _ in range(tries):
        if reset: reset()
        fn(); v = ui.param(sl)
        if abs(v - want) <= tol: break
        lost += 1
    check(name, abs(v - want) <= tol, f"slider {sl} = {v:g} (esperado {want:g})")


wid = ui.start("quien")
try:
    L = ui.layout()
    time.sleep(10)                      # que mida unos segundos (choques y zonas)
    ui.shot(ui.OUT / "ui_t1_inicio.png", wid)
    n = ui.param(19); check("hay choques para probar", n >= 4, f"{n:g}")
    # ---- leyenda: clic = solo esa pista; otro clic = todas
    for i, nm in enumerate(["808", "Kick", "Rhodes", "Pad", "Voz principal", "Hats"]):
        act(f"Leyenda: {nm}", lambda nm=nm: ui.click(*L["chip"](nm)), CHIP, i + 1, reset=lambda: ui.set(CHIP, 0))
    ui.set(CHIP, 3); act("Leyenda: Rhodes otra vez = todas", lambda: ui.click(*L["chip"]("Rhodes")), CHIP, 0, reset=lambda: ui.set(CHIP, 3))
    # ---- filas de choques: clic marca, otro clic suelta
    for i in range(4):
        act(f"Choque {i + 1}: marcar", lambda i=i: ui.click(*L["row"](i)), ROW, i + 1, reset=lambda: ui.set(ROW, 0))
    ui.set(ROW, 1); ui.shot(ui.OUT / "ui_t2_choque1.png", wid)
    act("Choque 1: soltar", lambda: ui.click(*L["row"](0)), ROW, 0, reset=lambda: ui.set(ROW, 1))
    # con una pista elegida solo se ven sus choques: la primera fila visible de la Voz es el choque 2 (Pad + Voz)
    ui.set(CHIP, 5)
    act("Voz elegida: primera fila = choque 2", lambda: ui.click(*L["row"](0)), ROW, 2, reset=lambda: ui.set(ROW, 0))
    ui.shot(ui.OUT / "ui_t3_voz.png", wid)
    ui.set(ROW, 0); ui.set(CHIP, 0)
    # ---- menus
    act("Curva: Sean Paul", lambda: ui.menu_pick(*L["curva"], 4), 2, 3, reset=lambda: ui.set(2, 0))
    act("Curva: Sin referencia", lambda: ui.menu_pick(*L["curva"], 7), 2, 6, reset=lambda: ui.set(2, 0))
    ui.shot(ui.OUT / "ui_t4_sinref.png", wid)
    ui.set(2, 0)
    act("Exigencia: Estricto", lambda: ui.menu_pick(*L["exig"], 2), 3, 1, reset=lambda: ui.set(3, 0))
    act("Exigencia: Permisivo", lambda: ui.menu_pick(*L["exig"], 3), 3, 2, reset=lambda: ui.set(3, 0))
    ui.set(3, 0)
    # ---- botones
    act("Capturar -> curva Capturada", lambda: ui.click(*L["capturar"]), 2, 5, reset=lambda: ui.set(2, 0))
    ui.set(2, 0)
    ok = False
    for _ in range(5):
        before = ui.param(30); ui.click(*L["reiniciar"]); after = ui.param(30)
        if after < before: ok = True; break
        lost += 1
    check("Reiniciar vuelve a medir", ok, f"tramas {before:g} -> {after:g}")
    time.sleep(6)
    # ---- tooltip (se revisa en la captura)
    ui.front(); x, y = L["graph"](718); p = ui.pt(x, y)
    ui.subprocess.run(["cliclick", "-w", "150", f"m:{p}"], check=True); time.sleep(1.0)
    ui.shot(ui.OUT / "ui_t5_tooltip.png", wid)
finally:
    ui.stop()
# ---- pares que se cancelan: filas rojas arriba (38 px cada una), los choques siguen debajo
wid = ui.start("fase")
try:
    time.sleep(10); nc = ui.param(19); fila = lambda y: (650, y)
    ui.shot(ui.OUT / "ui_t6_cancelan.png", wid)
    for i in range(2):
        act(f"Cancelacion {i + 1}: marcar", lambda i=i: ui.click(*fila(488 + 38 * i)), ROW, 9 + i, reset=lambda: ui.set(ROW, 0))
    ui.shot(ui.OUT / "ui_t7_cancelacion2.png", wid)
    ui.set(ROW, 9); act("Cancelacion 1: soltar", lambda: ui.click(*fila(488)), ROW, 0, reset=lambda: ui.set(ROW, 9))
    check("hay choques debajo", nc >= 1, f"{nc:g}")
    act("Primer choque, debajo de las dos rojas", lambda: ui.click(*fila(488 + 76)), ROW, 1, reset=lambda: ui.set(ROW, 0))
finally:
    ui.stop()
print(f"{fails} fallas, {lost} clics perdidos y repetidos")
sys.exit(1 if fails else 0)
