"""Verifica los renders de tests/render_cases.lua: lecturas contra el modelo numpy (tests/model.py) y lo que se espera
de las señales (quien choca con quien, la resonancia de la voz, modo Quien = modo mezcla, Nube Meter dice lo mismo)."""
import pathlib, re, sys
import numpy as np
import soundfile as sf
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import model

T = pathlib.Path(__file__).resolve().parent; OUT = T / "out"; SIG = T / "signals"
STEMS = ["808", "Kick", "Rhodes", "Pad", "Voz", "Hats"]
fails = []; n_ok = 0


def chk(name, cond, msg):
    global n_ok
    if cond: n_ok += 1
    else: fails.append(f"{name}: {msg}")


def near(name, what, got, exp, tol):
    chk(name, abs(got - exp) <= tol, f"{what} = {got:.4f}, esperado {exp:.4f} (±{tol})")


cases = {}; gm = {}; est = {}; des = {}
for line in (OUT / "log.txt").read_text().splitlines():
    p = line.split(" ")
    if p[0] in ("caso", "gmem"):
        d = {int(k): float(v) for k, v in (x.split("=") for x in p[2:] if "=" in x)}
        (cases if p[0] == "caso" else gm)[p[1]] = d
    elif p[0] in ("estructura", "desarmado"):
        (est if p[0] == "estructura" else des)[p[1]] = dict(x.split("=") for x in p[2:])
    elif p[0] == "ERROR": fails.append(line)


def load(n): return sf.read(SIG / f"{n}.wav", dtype="float64")[0]


def check_vs_model(name, s, m, who):
    near(name, "LUFS", s[5], m["lufs"], 0.01)
    for b in range(9): near(name, f"banda {b}", s[6 + b], m["bdev"][b], 0.01)
    near(name, "2-5 kHz", s[15], m["r25dev"], 0.011)
    near(name, "correlacion", s[16], m["corr"], 0.0002)
    near(name, "graves lados/centro", s[17], m["low_sm"], 0.01)
    chk(name, int(s[27]) == len(m["res"]), f"resonancias {s[27]:.0f}, modelo {len(m['res'])}")
    if m["res"]:
        near(name, "resonancia 1 Hz", s[25], m["res"][0]["hz"], 0.5)
        near(name, "resonancia 1 dB", s[26], m["res"][0]["prom"], 0.02)
    if who:
        g = gm.get(name, {})
        cl = m["clash"]
        chk(name, int(s[19]) == len(cl), f"choques {s[19]:.0f}, modelo {len(cl)}")
        for i, c in enumerate(cl):
            base = 1001 + i * 8
            a, b, j = (g.get(base + k, 0) for k in range(3))
            chk(name, (a, b, j) == (c["a"], c["b"], c["j"]), f"choque {i + 1} = ({a:.0f},{b:.0f},{j:.0f}), modelo ({c['a']},{c['b']},{c['j']})")
            near(name, f"choque {i + 1} %", g.get(base + 3, 0), c["frac"], 0.001)
            near(name, f"choque {i + 1} dB", g.get(base + 4, 0), c["diff"], 0.01)
        for i, r in enumerate(m["res"]):
            near(name, f"resonancia {i + 1} Hz", g.get(1101 + i * 8, 0), r["hz"], 0.5)
            chk(name, g.get(1101 + i * 8 + 3, -1) == r["who"], f"resonancia {i + 1} la pone {g.get(1104 + i * 8)}, modelo {r['who']}")
            near(name, f"resonancia {i + 1} parte", g.get(1101 + i * 8 + 4, 0), r["share"], 0.001)
        ca = m["cancel"]
        chk(name, int(g.get(1500, 0)) == len(ca), f"pares que se cancelan {g.get(1500, 0):.0f}, modelo {len(ca)}")
        for i, c in enumerate(ca):
            base = 1501 + i * 8
            chk(name, tuple(g.get(base + k, 0) for k in range(3)) == (c["a"], c["b"], c["j"]), f"cancelacion {i + 1}: {[g.get(base + k, 0) for k in range(3)]}, modelo {c}")
            near(name, f"cancelacion {i + 1} dB", g.get(base + 4, 0), c["db"], 0.02); near(name, f"cancelacion {i + 1} parte", g.get(base + 3, 0), c["frac"], 0.001)
        zs = m["zones"]
        for z in range(10):
            for t in range(int(s[18])): near(name, f"zona {z} pista {t}", g.get(1200 + z * 16 + t, 0), zs[z, t], 0.001)
        for j in range(30): near(name, f"tercio {j} suena", g.get(1400 + j, 0), m["aud"][j], 0)


def run():
    # ---- modo Quien contra el modelo y lo que se espera
    for name, sigs in (("who", STEMS), ("who_ancho", ["808ancho"] + STEMS[1:])):
        if name not in cases: continue
        s = cases[name]; nfr = int(s[30])
        chk(name, nfr >= 120, f"tramas analizadas {nfr} (¿la pista oculta no se procesa?)")
        if nfr < 30: continue
        m = model.analyze([load(x) for x in sigs], nfr, ns=int(s[31]))
        check_vs_model(name, s, m, True)
        chk(name, int(s[18]) == 6, f"pistas {s[18]}")
        e = est.get(name, {})
        chk(name, e.get("nchan") == "12" and e.get("mainsend") == "0" and e.get("tcp") == "0" and e.get("mcp") == "0", f"pista de analisis {e}")
        chk(name, e.get("sends") == "6" and e.get("receives") == "6" and e.get("dst6") == "10", f"envios {e}")
        chk(name, e.get("sesion") == e.get("param1"), f"sesion {e}")
        d = des.get(name, {})
        chk(name, d.get("encontrada") == "true" and d.get("pistas") == "6" and d.get("sends") == "0" and d.get("quedo") == "false", f"desarmar {d}")
        pairs = [(m_["a"], m_["b"], m_["j"]) for m_ in m["clash"]]
        names = [(STEMS[a], STEMS[b], 20 * 2 ** ((2 * j + 1) / 6)) for a, b, j in pairs]
        print(f"{name}: choques", ", ".join(f"{a}+{b} {f:.0f} Hz" for a, b, f in names))
        print(f"{name}: resonancias", ", ".join(f"{r['hz']:.0f} Hz +{r['prom']:.1f} ({STEMS[r['who']]} {r['share'] * 100:.0f} %)" for r in m["res"]))
        chk(name, any({a, b} == {"Rhodes", "Pad"} and 180 <= f <= 800 for a, b, f in names), "no aparece Rhodes + Pad en 200-700 Hz")
        chk(name, any({a, b} == {"808" if name == "who" else "808", "Kick"} and f < 130 for a, b, f in names), "no aparece 808 + Kick en el grave")
        chk(name, not m["cancel"], f"aviso falso de cancelacion {m['cancel']}")
        chk(name, any(abs(r["hz"] - 3000) < 60 and STEMS[r["who"]] == "Voz" and r["share"] > 0.8 for r in m["res"]), "no aparece la resonancia de 3 kHz de la Voz")
        top3 = STEMS[int(np.argmax(m["zones"][3]))]
        chk(name, top3 in ("Rhodes", "Pad"), f"250-500 Hz la pone {top3}")
        chk(name, STEMS[int(s[28]) - 1] == top3, f"lectura 250-500 {s[28]}")
    if "fase" in cases:
        s = cases["fase"]; F = ["KickF", "BajoF", "InvA", "InvB", "IguA", "IguB", "RuiA", "RuiB"]; sig = [load(x) for x in F]
        m = model.analyze(sig, int(s[30]), ns=int(s[31])); check_vs_model("fase", s, m, True)
        print("fase: se cancelan", ", ".join(f"{F[c['a']]}+{F[c['b']]} {20 * 2 ** ((2 * c['j'] + 1) / 6):.0f} Hz {c['db']:.1f} dB {c['frac'] * 100:.0f} %" for c in m["cancel"]))
        chk("fase", sorted((F[c["a"]], F[c["b"]]) for c in m["cancel"]) == [("InvA", "InvB"), ("KickF", "BajoF")], "deben salir solo los dos pares que se restan")
        near("fase", "invertida al 80 %", min((c["db"] for c in m["cancel"] if F[c["a"]] == "InvA"), default=0), 10 * np.log10(.04 / 1.64), 0.05)
        near("fase", "iguales suman +3", m["pair_db"][4, 5, 17], 3.01, 0.02); chk("fase", abs(m["pair_db"][6, 7, 22]) < .4, f"sin relacion {m['pair_db'][6, 7, 22]:.2f}")
    # 808 abierto: el grave sale abierto solo en who_ancho
    if "who" in cases and "who_ancho" in cases:
        chk("ancho", cases["who"][17] < -40, f"graves lados/centro normal {cases['who'][17]:.1f}")
        chk("ancho", cases["who_ancho"][17] > -10, f"graves lados/centro con 808 abierto {cases['who_ancho'][17]:.1f}")
    # ---- modo mezcla
    if "mix" in cases:
        s = cases["mix"]; nfr = int(s[30])
        m = model.analyze([load("mix")], nfr, ns=int(s[31]))
        check_vs_model("mix", s, m, False)
        chk("mix", int(s[18]) == 0 and int(s[19]) == 0, "modo mezcla con pistas o choques")
        # la mezcla en el master y la suma de la pista de analisis dicen lo mismo
        if "who" in cases:
            # lo que llega por los envios a la pista de analisis = la mezcla (mix.wav) medida en el mismo tramo
            w = cases["who"]; mm = model.analyze([load("mix")], int(w[30]), ns=int(w[31]))
            near("mezcla=quien", "LUFS", w[5], mm["lufs"], 0.005)
            for b in range(9): near("mezcla=quien", f"banda {b}", w[6 + b], mm["bdev"][b], 0.005)
            near("mezcla=quien", "2-5 kHz", w[15], mm["r25dev"], 0.011)
            near("mezcla=quien", "correlacion", w[16], mm["corr"], 0.0002)
        # el audio pasa sin cambios
        y = sf.read(OUT / "mix.wav", dtype="float64")[0]; x = load("mix")[:len(y)]
        err = np.max(np.abs(y - x)) if len(y) else 1
        chk("mix", err < 1e-6, f"la salida no es la entrada (error {err:.2e})")
    if "mix_c3" in cases:
        c3 = cases["mix_c3"]; m3 = model.analyze([load("mix")], int(c3[30]), ns=int(c3[31]), curve=3)
        for b in range(9): near("curva", f"banda {b} Sean Paul", c3[6 + b], m3["bdev"][b], 0.01)
        near("curva", "2-5 kHz Sean Paul", c3[15], m3["r25dev"], 0.011)
    # ---- Nube Meter sobre la misma mezcla: mismas bandas (otra FFT: ±0.3 dB) y misma 2-5 kHz
    if "meter" in cases and "mix" in cases:
        mt = cases["meter"]; s = cases["mix"]
        for b in range(9): near("meter", f"banda {b}", s[6 + b], mt[28 + b], 0.3)
        # 2-5 kHz y LUFS: mismo algoritmo que Meter; Meter mide el render entero (con algo de silencio al final)
        mf = model.analyze([load("mix")], 30, ns=len(load("mix")))
        near("meter", "2-5 kHz", mt[24], mf["r25dev"], 0.011)
        near("meter", "LUFS", mt[12], mf["lufs"], 0.05)
        print("Meter vs Clash (bandas):", " ".join(f"{s[6 + b] - mt[28 + b]:+.2f}" for b in range(9)))
    if "silence" in cases:
        s = cases["silence"]
        chk("silence", s[5] <= -69.9 and s[19] == 0 and s[27] == 0, f"silencio: LUFS {s[5]}, choques {s[19]}, resonancias {s[27]}")
    print(f"{n_ok} comprobaciones bien, {len(fails)} fallas")
    for f in fails[:60]: print("  FALLA", f)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(run())
