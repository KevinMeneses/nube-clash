"""Señales de prueba (48 kHz, float32, 12 s): seis pistas de una mezcla sintética con choques conocidos.
  808 + Kick chocan en el grave; Rhodes + Pad en 200-700 Hz; la Voz tiene una resonancia de +12 dB en 3 kHz.
  mix.wav = suma de las pistas (lo que ve Nube Clash en el master). 808ancho = el 808 con el lado derecho
  retrasado 4 ms (grave abierto en estéreo)."""
import pathlib
import numpy as np
import soundfile as sf
from scipy import signal

SR = 48000; DUR = 12.0; N = int(SR * DUR)
OUT = pathlib.Path(__file__).resolve().parent / "signals"
t = np.arange(N) / SR
rng = np.random.default_rng(7)


def env_hits(period, tau, offset=0.0):
    ph = ((t - offset) % period)
    return np.where(t >= offset, np.exp(-ph / tau), 0.0)


def bandnoise(lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="bandpass", fs=SR, output="sos")
    return signal.sosfilt(sos, rng.standard_normal(N))


def norm_rms(x, db):
    return x / np.sqrt(np.mean(x ** 2)) * 10 ** (db / 20)


def stereo(l, r=None):
    return np.stack([l, l if r is None else r], axis=1).astype(np.float32)


def main():
    OUT.mkdir(exist_ok=True)
    stems = {}
    # 808: una nota cada 2 s (49, 55, 41.2, 49, 55, 41.2 Hz) con 2o y 3er armonico, cae y vuelve en cada tiempo
    notes = np.array([49.0, 55.0, 41.2])[(t // 2).astype(int) % 3]
    ph = 2 * np.pi * np.cumsum(notes) / SR
    e = env_hits(1.0, 1.2)
    b808 = 0.35 * e * (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph))
    stems["808"] = stereo(b808)
    # 808 abierto: derecha 4 ms tarde
    d = int(0.004 * SR)
    stems["808ancho"] = stereo(b808, np.concatenate([np.zeros(d), b808[:-d]]))
    # kick: cada 0.5 s, baja de 120 a 50 Hz en 30 ms
    tk = t % 0.5
    fk = 50 + 70 * np.exp(-tk / 0.03)
    phk = 2 * np.pi * np.cumsum(fk) / SR
    stems["Kick"] = stereo(0.6 * np.exp(-tk / 0.12) * np.sin(phk))
    # Rhodes: acorde A3 C4 E4 G4 con armonicos, cada 2 s; un poco a la izquierda
    rh = np.zeros(N)
    for f in (220.0, 261.63, 329.63, 392.0):
        rh += np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    rh *= 0.06 * env_hits(2.0, 1.5)
    stems["Rhodes"] = stereo(rh, 0.85 * rh)
    # Pad: ruido 200-700 Hz, izquierda y derecha distintas (ancho), al nivel del Rhodes en su zona
    stems["Pad"] = stereo(norm_rms(bandnoise(200, 700), -26), norm_rms(bandnoise(200, 700), -26))
    # Voz: frases de 1.5 s, ruido 300-3500 Hz con una resonancia angosta en 3 kHz (+12 dB)
    v = bandnoise(300, 3500)
    b, a = signal.iirpeak(3000, 30, fs=SR)
    v = v + (10 ** (12 / 20) - 1) * signal.lfilter(b, a, v)
    gate = ((t % 2.0) < 1.5).astype(float)
    gate = signal.lfilter([0.01], [1, -0.99], gate)
    stems["Voz"] = stereo(norm_rms(v, -24) * gate)
    # Hats: cada 1/8 s, ruido sobre 7 kHz, a la derecha
    hh = np.zeros(N); sos = signal.butter(4, 7000, btype="highpass", fs=SR, output="sos")
    hh = signal.sosfilt(sos, rng.standard_normal(N)) * env_hits(0.125, 0.02) * 0.25
    stems["Hats"] = stereo(0.6 * hh, hh)
    # pares con fase conocida (cada par en su zona): invertida al 80 %, igual, sin relacion, y un kick contra un 808 que arranca al reves
    q = norm_rms(bandnoise(250, 400), -26); stems["InvA"], stems["InvB"] = stereo(q), stereo(-0.8 * q)
    q = norm_rms(bandnoise(1000, 2000), -30); stems["IguA"], stems["IguB"] = stereo(q), stereo(q)
    stems["RuiA"], stems["RuiB"] = stereo(norm_rms(bandnoise(3000, 4000), -32)), stereo(norm_rms(bandnoise(3000, 4000), -32))
    stems["KickF"] = stereo(0.4 * np.exp(-tk / 0.15) * np.sin(2 * np.pi * 50 * tk)); stems["BajoF"] = stereo(-0.35 * np.exp(-tk / 0.3) * np.sin(2 * np.pi * 50 * tk + 0.5))
    for k, x in stems.items():
        sf.write(OUT / f"{k}.wav", x, SR, subtype="FLOAT")
    mix = sum(stems[k].astype(np.float64) for k in ("808", "Kick", "Rhodes", "Pad", "Voz", "Hats"))
    sf.write(OUT / "mix.wav", mix.astype(np.float32), SR, subtype="FLOAT")
    sf.write(OUT / "silence.wav", np.zeros((SR * 4, 2), np.float32), SR, subtype="FLOAT")
    print("pico de la mezcla", 20 * np.log10(np.max(np.abs(mix))))


if __name__ == "__main__":
    main()
