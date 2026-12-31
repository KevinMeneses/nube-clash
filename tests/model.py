"""Modelo en numpy de Nube Clash: el mismo algoritmo que el JSFX, para comparar sus lecturas.
analyze(tracks, nfr, sr) -> dict. tracks = lista de arreglos (N, 2) (una sola = modo mezcla, sin pistas).
nfr = tramas hasta la ultima vez que el JSFX calculo los resultados (su lectura 'tramas analizadas')."""
import numpy as np
from scipy import signal

NFT = 8192; HOP = 4096; NBN = 4097; N6 = 60; N3 = 30; NCL = 8; NRS = 5
REFC = [
    [-9.93, -17.25, -16.88, -16.77, -16.23, -19.07, -24.09, -24.55, -26.84, -17.72, 0.917],
    [-12.44, -19.46, -17.49, -15.80, -14.00, -17.81, -21.35, -21.82, -26.96, -14.23, 0.904],
    [-7.42, -15.03, -16.27, -17.74, -18.47, -20.33, -26.83, -27.27, -26.73, -21.20, 0.929],
    [-12.32, -15.43, -18.95, -16.34, -15.84, -16.38, -18.16, -25.16, -27.30, -10.70, 0.949],
    [-17.12, -14.47, -15.26, -17.03, -15.56, -18.23, -23.39, -24.58, -28.16, -15.04, 0.700],
]
BLO = [30, 60, 120, 250, 500, 1000, 2000, 4000, 8000, 2000]
BHI = [60, 120, 250, 500, 1000, 2000, 4000, 8000, 15000, 5000]


def kfilter(sr):
    K = np.tan(np.pi * 1681.974450955533 / sr); Q = 0.7071752369554196
    Vh = 10 ** (3.999843853973347 / 20); Vb = Vh ** 0.4996667741545416
    a0 = 1 + K / Q + K * K
    b1 = np.array([Vh + Vb * K / Q + K * K, 2 * (K * K - Vh), Vh - Vb * K / Q + K * K]) / a0
    a1 = np.array([1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0])
    K = np.tan(np.pi * 38.13547087602444 / sr); Q = 0.5003270373238773
    a0 = 1 + K / Q + K * K
    b2 = np.array([1, -2, 1.0]); a2 = np.array([1, 2 * (K * K - 1) / a0, (1 - K / Q + K * K) / a0])
    return b1, a1, b2, a2


def bands6(sr):
    df = sr / NFT; k0 = np.zeros(N6, int); k1 = np.zeros(N6, int); fac = np.zeros(N6)
    for b in range(N6):
        lo = 20 * 2 ** (b / 6); hi = min(20 * 2 ** ((b + 1) / 6), sr * 0.5 - df)
        if hi <= lo: k0[b] = k1[b] = 1; continue
        a = int(np.ceil(lo / df)); c = int(np.ceil(hi / df))
        if c > a: k0[b], k1[b], fac[b] = a, c, (hi - lo) / df / (c - a)
        else:
            a = int(np.floor(np.sqrt(lo * hi) / df + 0.5)); k0[b], k1[b], fac[b] = a, a + 1, (hi - lo) / df
    return k0, k1, fac


def band6(p, b, B):
    k0, k1, fac = B
    return p[..., k0[b]:k1[b]].sum(axis=-1) * fac[b]


def hmed(vals):
    """mediana del JSFX: histograma de 0.01 dB entre -40 y +40"""
    h = np.zeros(8000)
    for v in vals: h[int(np.clip(np.floor((v + 40) * 100), 0, 7999))] += 1
    cnt = len(vals); c = 0; i = 0
    while i < 8000 and c + h[i] < 0.5 * cnt: c += h[i]; i += 1
    return (i + 0.5) / 100 - 40


def analyze(tracks, nfr, sr=48000, curve=0, ns=None):
    ns = ns or NFT + (nfr - 1) * HOP      # muestras procesadas cuando se calcularon los resultados
    # el render puede seguir unos bloques despues de la señal (silencio)
    tracks = [np.pad(np.asarray(x, np.float64), ((0, max(0, ns - len(x))), (0, 0))) for x in tracks]
    who = len(tracks) > 1
    L = sum(x[:, 0] for x in tracks); R = sum(x[:, 1] for x in tracks)
    L = L[:ns]; R = R[:ns]; m = (L + R) * 0.5; s = (L - R) * 0.5
    out = {"nfr": nfr}
    # LUFS integrado
    b1, a1, b2, a2 = kfilter(sr)
    kL = signal.lfilter(b2, a2, signal.lfilter(b1, a1, L)); kR = signal.lfilter(b2, a2, signal.lfilter(b1, a1, R))
    ll = int(np.floor(0.1 * sr)); nb = ns // ll
    blk = ((kL[:nb * ll] ** 2 + kR[:nb * ll] ** 2).reshape(nb, ll)).mean(axis=1)
    binC = np.zeros(800); binE = np.zeros(800)
    for i in range(3, nb):
        e = blk[i - 3:i + 1].mean(); lm = -0.691 + 10 * np.log10(e + 1e-13)
        if lm > -70:
            bi = int(np.clip(np.floor((lm + 70) * 10), 0, 799)); binC[bi] += 1; binE[bi] += e
    lu = -70.0
    if binC.sum() > 0:
        rel = -0.691 + 10 * np.log10(binE.sum() / binC.sum()) - 10
        bi = int(np.clip(np.ceil((rel + 70) * 10), 0, 799))
        ng = binC[bi:].sum(); lu = -0.691 + 10 * np.log10(binE[bi:].sum() / ng) if ng > 0 else -70
    out["lufs"] = lu
    # 2-5 kHz sobre el total
    sos = signal.butter(4, [2000, 5000], btype="bandpass", fs=sr, output="sos")
    bp = signal.sosfilt(sos, m); rl = int(np.floor(0.4 * sr)); nr = ns // rl
    rb = (bp[:nr * rl] ** 2).reshape(nr, rl).mean(axis=1); rt = (m[:nr * rl] ** 2).reshape(nr, rl).mean(axis=1)
    sel = rt > rt.max() * 0.001
    r25 = hmed(10 * np.log10(rb[sel] / rt[sel] + 1e-30)) if nr > 0 and sel.any() else -60
    # correlacion
    n_ = ns; a = (L * R).sum() - L.sum() * R.sum() / n_
    bb = (L * L).sum() - L.sum() ** 2 / n_; w = (R * R).sum() - R.sum() ** 2 / n_
    out["corr"] = a / np.sqrt(bb * w + 1e-30)
    # tramas
    win = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(NFT) / NFT); s2w = (win ** 2).sum()
    B = bands6(sr); df = sr / NFT

    def pw(x):
        X = np.fft.rfft(x * win); p = (X.real ** 2 + X.imag ** 2) * 2 / (NFT * s2w); p[0] = 0; p[-1] = 0; return p

    starts = np.arange(nfr) * HOP
    LTM = np.zeros(NBN); LTS = np.zeros(NBN)
    for st in starts: LTM += pw(m[st:st + NFT]); LTS += pw(s[st:st + NFT])
    nt = len(tracks) if who else 0
    if who:
        LTT = np.zeros((nt, NBN)); EN3 = np.zeros((nt, N3)); AUD = np.zeros(N3)
        CLC = np.zeros((nt, nt, N3)); CLD = np.zeros((nt, nt, N3))
        XE = np.zeros((nt, nt, 24)); XC = XE.copy(); XN = XE.copy(); XK = XE.copy()
        mono = [((x[:ns, 0] + x[:ns, 1]) * 0.5) for x in tracks]
        for st in starts:
            P = np.array([pw(x[st:st + NFT]) for x in mono]); LTT += P
            Z = np.array([np.fft.rfft(x[st:st + NFT] * win) for x in mono]) * np.sqrt(2 / (NFT * s2w))
            P3 = np.stack([band6(P, 2 * j, B) + band6(P, 2 * j + 1, B) for j in range(N3)], axis=1)   # (nt, 30)
            EN3 += P3; tot = P3.sum(axis=0); ftot = tot.sum()
            if ftot <= 1e-9: continue
            for j in range(N3):
                if tot[j] <= ftot * 1e-4: continue
                AUD[j] += 1
                act = P3[:, j] > tot[j] * 0.1
                for x in range(nt):
                    if not act[x]: continue
                    for y in range(x + 1, nt):
                        if act[y]:
                            if j < 24:
                                ks = slice(B[0][2 * j], max(B[1][2 * j + 1], B[0][2 * j] + 1)); e = (abs(Z[x, ks]) ** 2 + abs(Z[y, ks]) ** 2).sum(); c = 2 * (Z[x, ks] * Z[y, ks].conj()).real.sum()
                                XE[x, y, j] += e; XC[x, y, j] += c; XN[x, y, j] += 1; XK[x, y, j] += c < -0.5 * e
                            d = 10 * np.log10(P3[x, j] / P3[y, j])
                            if abs(d) < 6: CLC[x, y, j] += 1; CLD[x, y, j] += d
    # resultados
    sc = 16384 / sr / max(nfr, 1)
    band = []
    for b in range(9):
        k = int(np.ceil(BLO[b] / df)); kk = np.arange(k, NBN); kk = kk[kk * df < BHI[b]]
        band.append(10 * np.log10(LTM[kk].sum() * sc + 1e-30) - lu)
    ok = nfr >= 30 and lu > -70
    ref = REFC[curve]
    out["bdev"] = [band[b] - ref[b] if ok else 0 for b in range(9)]
    out["r25dev"] = r25 - ref[9] if ok else 0
    k = int(np.ceil(30 / df)); kk = np.arange(k, NBN); kk = kk[kk * df < 120]
    out["low_sm"] = float(np.clip(10 * np.log10((LTS[kk].sum() + 1e-30) / LTM[kk].sum()), -100, 40))
    # resonancias
    T = LTM + LTS + 1e-20
    CT = np.concatenate([[0], np.cumsum(T)]); CD = np.concatenate([[0], np.cumsum(10 * np.log10(T))])
    PROM = np.full(NBN, -100.0)
    for k in range(2, 4095):
        f = k * df
        if 60 <= f <= 12000:
            a = max(1, int(np.floor(k / 1.0293))); b = min(4096, int(np.ceil(k * 1.0293)))
            sn = 10 * np.log10((CT[b + 1] - CT[a]) / (b - a + 1))
            a = max(1, int(np.floor(k / 1.41421356))); b = min(4096, int(np.ceil(k * 1.41421356)))
            PROM[k] = sn - (CD[b + 1] - CD[a]) / (b - a + 1)
    res = []
    for _ in range(NRS):
        bp_, best = 0, 0
        for k in range(2, 4095):
            p = PROM[k]; thr = 9 if k * df < 150 else 6
            if p > thr and p > bp_ and p >= PROM[k - 1] and p >= PROM[k + 1]:
                if all(abs(np.log2(k * df / r["hz"])) >= 1 / 6 for r in res): bp_, best = p, k
        if best == 0: break
        y0, y1, y2 = 10 * np.log10(T[best - 1:best + 2])
        dk = y0 - 2 * y1 + y2; dk = float(np.clip(0.5 * (y0 - y2) / dk, -0.5, 0.5)) if dk < -1e-6 else 0
        r = {"hz": (best + dk) * df, "prom": bp_, "who": -1, "share": 0}
        if who:
            a = max(1, int(np.floor(best / 1.0293))); b = min(4096, int(np.ceil(best * 1.0293)))
            sh = LTT[:, a:b + 1].sum(axis=1); r["who"] = int(np.argmax(sh)); r["share"] = sh.max() / sh.sum()
        res.append(r)
    out["res"] = res
    if who:
        LM3 = 10 * np.log10(EN3.sum(axis=0) + 1e-30); lmax = LM3[2:29].max()
        cl = []
        for x in range(nt):
            for y in range(x + 1, nt):
                bs, bj, bf = 0, -1, 0
                for j in range(N3):
                    if AUD[j] >= 20:
                        fr = CLC[x, y, j] / AUD[j]; w = np.clip(1 + (LM3[j] - lmax) / 30, 0, 1)
                        if fr * w > bs: bs, bj, bf = fr * w, j, fr
                if bj >= 0 and bf >= 0.2 and bs >= 0.1:
                    cl.append({"a": x, "b": y, "j": bj, "frac": bf, "diff": CLD[x, y, bj] / max(CLC[x, y, bj], 1), "score": bs})
        cl.sort(key=lambda c: -c["score"])   # sort estable = mismo desempate que la insercion del JSFX
        out["clash"] = cl[:NCL]
        db = 10 * np.log10(np.maximum(1 + XC / np.maximum(XE, 1e-300), 1e-4)); ca = []
        for x in range(nt):
            for y in range(x + 1, nt):
                bs, bj = 0, -1
                for j in range(24):
                    q = XN[x, y, j]
                    if AUD[j] >= 20 and q >= .1 * AUD[j] and q >= 40 and XK[x, y, j] >= .5 * q and db[x, y, j] <= -1.5:
                        v = np.clip(1 + (LM3[j] - lmax) / 30, 0, 1) * min(-db[x, y, j], 12) * q / AUD[j]
                        if v > bs: bs, bj = v, j
                if bj >= 0 and bs >= .2: ca.append({"a": x, "b": y, "j": bj, "frac": XK[x, y, bj] / XN[x, y, bj], "db": db[x, y, bj], "score": bs})
        ca.sort(key=lambda c: -c["score"]); out["cancel"] = ca[:3]; out["pair_db"] = db; out["pair_n"] = XN
        zs = np.zeros((10, nt))
        fc = 20 * 2 ** ((2 * np.arange(N3) + 1) / 6)
        for z in range(10):
            sel = (fc >= BLO[z]) & (fc < BHI[z]); v = EN3[:, sel].sum(axis=1); tot = v.sum()
            zs[z] = v / tot if tot > 0 else 0
        out["zones"] = zs; out["aud"] = AUD
    return out
