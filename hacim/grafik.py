# GRAFIK-BENZER-v1: python -m hacim.grafik  → sınav + bu akşamın eşleştirmesi (KDL_SAHTE=1: yalnız öz test)
import json, time, hashlib, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_grafik.json", "rb").read(); S = json.loads(HAM); H = hashlib.sha256(HAM).hexdigest()[:12]; M = .0025; K = 200; W = 42
def vek(c, q):
    """c, q: (n,42) 4H kapanış ve hacim → (n,57)"""
    x = np.log(c); s = x.std(1, keepdims=True); z = (x - x.mean(1, keepdims=True)) / np.maximum(s, 1e-6); v = np.log(q.reshape(len(q), 14, 3).sum(2) + 1); v = (v - v.mean(1, keepdims=True)) / np.maximum(v.std(1, keepdims=True), 1e-6)
    o = np.log(np.maximum(np.diff(x, axis=1).std(1, keepdims=True), 1e-5)); return np.hstack([z, .5 * v, 6 * o]).astype("float32")
def ornek(P, adim, saat, q0, a0, a1):
    V, Y, I = [], [], []
    for k, d in P.items():
        r = d.resample("4h").agg({"c": "last", "qv": "sum"}); n = len(r)
        if n < W + 60: continue
        c, q = r.c.values, r.qv.values; t = r.index + pd.Timedelta(hours=4); ok = np.flatnonzero((np.arange(n) >= W + 40) & (t.hour.values % adim == saat % adim) & (t >= a0) & (t < a1)); o1, h1, l1, c1 = (d[s].values for s in "ohlc"); j = d.index.searchsorted(t[ok]); m = j + 24 <= len(c1); ok, j = ok[m], j[m]
        if not len(ok): continue
        s6 = np.convolve(q, np.ones(6))[:n][ok]; m = s6 >= q0; ok, j = ok[m], j[m]
        if not len(ok): continue
        ix = ok[:, None] + np.arange(-W + 1, 1); V.append(vek(c[ix], q[ix])); g = o1[j]; hh = np.array([h1[a:a + 24].max() for a in j]) / g - 1; ll = np.array([l1[a:a + 24].min() for a in j]) / g - 1; Y.append(np.c_[c1[j + 23] / g - 1, hh, ll]); I += [(k, x) for x in t[ok]]
    return np.vstack(V), np.vstack(Y), pd.DataFrame(I, columns=["coin", "t"])
def komsu(Q, B, YB):
    b2 = (B ** 2).sum(1); O = []
    for i in range(0, len(Q), 256):
        q = Q[i:i + 256]; d = b2 - 2 * q @ B.T; w = np.argpartition(d, K, axis=1)[:, :K]; y = YB[w]; O.append(np.c_[y[..., 0].mean(1), np.median(y[..., 0], 1), (y[..., 0] > 2 * M).mean(1), (y[..., 1] >= .05).mean(1), (y[..., 2] <= -.05).mean(1), (y[..., 1] >= .10).mean(1), (y[..., 2] <= -.10).mean(1), np.quantile(y[..., 0], .1, axis=1), np.quantile(y[..., 0], .9, axis=1)])
    return pd.DataFrame(np.vstack(O), columns=["ort", "med", "kaz", "y5", "d5", "y10", "d10", "q10", "q90"])
def canli():
    tk = {d["symbol"]: float(d["quoteVolume"]) for d in A.get("ticker/24hr", {"type": "MINI"})}; L = [s for s, v in tk.items() if s.endswith("USDT") and s.isascii() and v >= 2e6 and s[:-4] not in A.HARIC]
    def f(s):
        k = A.get("klines", {"symbol": s, "interval": "4h", "limit": W + 1}); k = [x for x in (k or []) if int(x[6]) <= time.time() * 1000][-W:]
        return (s[:-4], np.array([[float(x[4]), float(x[7])] for x in k])) if len(k) == W else None
    with ThreadPoolExecutor(8) as ex: R = [r for r in ex.map(f, L) if r]
    T = pd.DataFrame({"coin": [r[0] for r in R], "fiyat": [r[1][-1, 0] for r in R], "qv": [tk[r[0] + "USDT"] for r in R]}); T["midas"] = T.coin.isin(HT.MIDAS); return T, vek(np.stack([r[1][:, 0] for r in R]), np.stack([r[1][:, 1] for r in R]))
def main():
    kontrol(H, S["surum"]) if HT.SAHTE else None; t0 = time.time()
    if HT.SAHTE:
        P = HT.sahte()
        for v in P.values(): v["qv"] *= 30
    else:
        from gil.veri import panel
        P = panel(); P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}
    P = {k: v[~v.index.duplicated()].asfreq("h").astype(float) for k, v in P.items()}
    for v in P.values():
        v["c"] = v.c.ffill()
        for s in "ohl": v[s] = v[s].fillna(v.c)
        v["qv"] = v.qv.fillna(0)
    T = pd.Timestamp; B, YB, _ = ornek(P, 12, 4, 1e6, T("2024-01-01"), T("2026-05-30")); Q, YQ, I = ornek(P, 24, 16, 2e6, T("2026-06-01"), T("2026-12-01")); R = pd.concat([I, komsu(Q, B, YB)], axis=1); R["net"] = YQ[:, 0] - 2 * M; R["yy"] = YQ[:, 1] >= .05; R["dd"] = YQ[:, 2] <= -.05
    ic = R.groupby("t").apply(lambda g: g.ort.corr(g.net, method="spearman") if len(g) > 9 else np.nan).dropna(); U = R.sort_values("ort", ascending=False).groupby("t").head(5); f = (U.groupby("t").net.mean() - R.groupby("t").net.mean()); ay = f.groupby(f.index.strftime("%Y-%m")).mean(); t = ay.mean() / (ay.std(ddof=1) / len(ay) ** .5); gec = U.net.mean() > 0 and t >= 2 and ic.mean() > 0
    L = ["# Benzer grafik eşleştirmesi", "", f"Spec `{H}` · kütüphane {len(B):,} grafik · sınav {len(R):,} grafik · {time.time()-t0:.0f} sn", "", "## Sınav (2026-06..11, kütüphanede olmayan dönem)", "", f"- İlk 5 coin, 24 saat: net %{100*U.net.mean():+.2f} · kazanan %{100*(U.net>0).mean():.0f} · tüm coinler %{100*R.net.mean():+.2f} · fark %{100*f.mean():+.2f} (t {t:.1f})", f"- Sıra korelasyonu {ic.mean():+.3f} (günlerin %{100*(ic>0).mean():.0f}'inde artı)", f"- %5+ yükselme tahmini: üst beşte birde gerçekleşen %{100*R[R.y5>=R.y5.quantile(.8)].yy.mean():.0f}, alt beşte birde %{100*R[R.y5<=R.y5.quantile(.2)].yy.mean():.0f} · %5+ düşme: %{100*R[R.d5>=R.d5.quantile(.8)].dd.mean():.0f} / %{100*R[R.d5<=R.d5.quantile(.2)].dd.mean():.0f}", f"- Sonuç: {'GEÇTİ' if gec else 'geçmedi (yön tahmini kullanılamaz)'}", ""]
    if not HT.SAHTE:
        C, V = canli(); C = pd.concat([C, komsu(V, B, YB)], axis=1).sort_values("ort", ascending=False); g = lambda x: f"%{100*x:.0f}"
        L += [f"## Şu an ({pd.Timestamp.now('Europe/Istanbul'):%d.%m %H:%M} TR) — en benzer 200 geçmiş grafiğin sonraki 24 saati", "", "| Coin | Midas | Fiyat | Ort. (masraf öncesi) | Medyan | Kazanan (masraf sonrası) | %5+ çıkan | %5+ düşen | %10+ çıkan | %10+ düşen | 10–90 aralığı |", "|" + "---|" * 11]
        for r in C.itertuples(): L.append(f"| {r.coin} | {'✅' if r.midas else '—'} | {r.fiyat:.5g} | %{100*r.ort:+.2f} | %{100*r.med:+.2f} | {g(r.kaz)} | {g(r.y5)} | {g(r.d5)} | {g(r.y10)} | {g(r.d10)} | %{100*r.q10:+.1f} … %{100*r.q90:+.1f} |")
        open(f"{HT.OUT}/hacim_grafik_rapor.md", "w").write("\n".join(L))
    print("\n".join(L))
if __name__ == "__main__": main()
