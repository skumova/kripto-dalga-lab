# Test için sentetik panel (rastgele yürüyüş; bazı pariteler sonradan listelenir / delist olur). Gerçek koşuda KULLANILMAZ.
import numpy as np, pandas as pd
def panel(n=80, seed=7):
    rng = np.random.default_rng(seed); idx = pd.date_range("2020-01-01", "2026-12-13", freq="D"); T = len(idx)
    G = {k: {} for k in ["o", "h", "l", "c", "v", "qv"]}
    for i in range(n):
        s = "BTCUSDT" if i == 0 else f"C{i:03d}USDT"
        r = rng.normal(0, 0.035 if i else 0.025, T); c = 30 * np.exp(np.cumsum(r)); o = np.r_[c[0], c[:-1]] * (1 + rng.normal(0, 0.003, T))
        h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.02, T))); l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.02, T)))
        v = rng.lognormal(13, 0.7, T); qv = v * c * (1 + 30 * (i < 40))
        bas = 0 if i < 50 else rng.integers(0, T // 2); bit = T if i % 7 else rng.integers(bas + 200, T)
        m = np.zeros(T, bool); m[bas:bit] = True
        for k, x in zip(["o", "h", "l", "c", "v", "qv"], [o, h, l, c, v, qv]): G[k][s] = pd.Series(np.where(m, x, np.nan), idx)
    return {k: pd.DataFrame(v) for k, v in G.items()}
