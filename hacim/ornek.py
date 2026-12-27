# Tek bir yükselişin öncesini inceler: python -m hacim.ornek  (tetik/ornek.txt: "<UTC> COIN")
import time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.grafik as G
def kl(s, iv, n):
    k = A.get("klines", {"symbol": s, "interval": iv, "limit": n})
    if not k: return None
    d = pd.DataFrame([[int(x[0]), *map(float, (x[1], x[2], x[3], x[4], x[7], x[8], x[10])), int(x[6])] for x in k], columns=["t", "o", "h", "l", "c", "qv", "n", "tbq", "ct"]); d.index = pd.to_datetime(d.t, unit="ms"); return d[d.ct <= time.time() * 1000]
def hal(h1, i):
    """i: yükseliş mumunun sırası; yalnız öncesi"""
    a = h1.iloc[:i]; c = a.c.iloc[-1]; v = a.qv; rg = (a.h / a.l - 1)
    return {"24s getiri": 100 * (c / a.c.iloc[-25] - 1), "7g getiri": 100 * (c / a.c.iloc[-169] - 1), "son 6s hacim / 7g ort.": v.iloc[-6:].mean() / v.iloc[-168:].mean(), "son 24s hacim / 7g ort.": v.iloc[-24:].mean() / v.iloc[-168:].mean(), "daralma (24s/7g mum boyu)": rg.iloc[-24:].mean() / rg.iloc[-168:].mean(), "7g tepeye uzaklık": 100 * (c / a.h.iloc[-168:].max() - 1), "7g dipten yükseklik": 100 * (c / a.l.iloc[-168:].min() - 1), "alıcı payı 6s": 100 * a.tbq.iloc[-6:].sum() / max(a.qv.iloc[-6:].sum(), 1), "RSI 1s": A.rsi(a.c).iloc[-1], "24s hacim M$": v.iloc[-24:].sum() / 1e6}
def main():
    X = open("tetik/ornek.txt").read().split()[1].upper(); tr = lambda t: (t + pd.Timedelta(hours=3)).strftime("%d.%m %H:%M"); h = kl(X + "USDT", "1h", 1000); L = [f"# {X} — yükseliş öncesi inceleme", ""]
    r6 = h.h.rolling(6).max().shift(-5) / h.c.shift(1) - 1; son = r6.iloc[-49:-1]; r1 = (h.h / h.c.shift(1) - 1); i = h.index.get_loc(r1.iloc[-24:].idxmax()); L += [f"En sert saat (son 24s): {tr(h.index[i])} TR · öncesi {h.c.iloc[i-1]:.5g} → o saat tepe {h.h.iloc[i]:.5g} (%{100*r1.iloc[i]:+.1f}) · şimdi {h.c.iloc[-1]:.5g} · saat hacmi {h.qv.iloc[i]/1e6:.2f}M$ (önceki 24s ort. {h.qv.iloc[i-24:i].mean()/1e6:.3f}M$)", "", "Son 14 saat:"] + [f"- {tr(t)} | {x.o:.5g} {x.h:.5g} {x.l:.5g} {x.c:.5g} | {x.qv/1e6:.2f}M$" for t, x in h.iloc[-14:].iterrows()] + ["", "## Yükselişten hemen önceki hâli", ""] + [f"- {k}: {v:.2f}" for k, v in hal(h, i).items()]
    # geçmiş sıçramalar (arşiv): aynı coin
    from gil.veri import panel
    P = panel(); P = {k: v[~v.index.duplicated()].asfreq("h").astype(float) for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}
    for v in P.values():
        v["c"] = v.c.ffill()
        for s in "ohl": v[s] = v[s].fillna(v.c)
        for s in ("qv", "n", "tbq"): v[s] = v[s].fillna(0)
    if X in P:
        d = P[X]; u = d.h.rolling(6).max().shift(-5) / d.c.shift(1) - 1; ol = []; k = 170
        while k < len(d) - 78:
            if u.iloc[k] >= .15 and d.h.iloc[k] / d.c.iloc[k - 1] - 1 >= .04: ol.append(k); k += 72
            else: k += 1
        L += ["", f"## {X} geçmişteki sıçramalar (6 saatte %15+, {d.index[0]:%m.%Y}–{d.index[-1]:%m.%Y}): {len(ol)} kez", "", "| Tarih | 6s tepe | Tepeden 24s sonra | Girişten 72s sonra | Önce 24s hacim/7g | Önce daralma | Önce 7g getiri |", "|---|---|---|---|---|---|---|"]
        Z = []
        for k in ol:
            z = hal(d, k); p0 = d.c.iloc[k - 1]; tp = d.h.iloc[k:k + 6].max(); Z.append((tp / p0 - 1, d.c.iloc[k + 29] / tp - 1, d.c.iloc[k + 71] / p0 - 1, z["son 24s hacim / 7g ort."], z["daralma (24s/7g mum boyu)"], z["7g getiri"])); L.append(f"| {tr(d.index[k])[:5]}.{d.index[k].year} | " + " | ".join([f"%{100*x:+.0f}" for x in Z[-1][:3]] + [f"{Z[-1][3]:.2f}", f"{Z[-1][4]:.2f}", f"%{Z[-1][5]:+.0f}"]) + " |")
        if Z: q = np.median(np.array(Z), 0); L += ["", f"Ortanca: 6s tepe %{100*q[0]:+.0f} · tepeden 24s sonra %{100*q[1]:+.0f} · 72s sonra %{100*q[2]:+.0f} · önce hacim ×{q[3]:.2f} · daralma {q[4]:.2f}"]
    # yükseliş öncesi grafiğe en benzer geçmiş + şu an
    h4 = kl(X + "USDT", "4h", 120); a = h4[h4.index + pd.Timedelta(hours=4) <= h.index[i]].iloc[-G.W:]; q = G.vek(a.c.values[None], a.qv.values[None]); T = pd.Timestamp; B, Y, _ = G.ornek(P, 12, 4, 5e5, T("2024-01-01"), T("2026-11-30")); s = G.komsu(q, B, Y).iloc[0]
    L += ["", "## Aynı hâle gelmiş 200 geçmiş grafikte sonraki 24 saat", "", f"%10+ yükselen %{100*s.y10:.0f} · %5+ yükselen %{100*s.y5:.0f} · %5+ düşen %{100*s.d5:.0f} · %10+ düşen %{100*s.d10:.0f} · masraf sonrası kazanan %{100*s.kaz:.0f} · ortalama %{100*s.ort:+.2f}", f"(Tüm grafiklerde: %10+ yükselen %{100*(Y[:,1]>=.1).mean():.0f} · %5+ yükselen %{100*(Y[:,1]>=.05).mean():.0f} · %5+ düşen %{100*(Y[:,2]<=-.05).mean():.0f})"]
    tk = {d["symbol"]: float(d["quoteVolume"]) for d in A.get("ticker/24hr", {"type": "MINI"})}; ac = [x["symbol"] for x in A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"] if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["symbol"].isascii() and tk.get(x["symbol"], 0) >= 5e5 and x["baseAsset"] != X]
    def f(sm):
        k = kl(sm, "4h", G.W + 1); k = None if k is None else k.iloc[-G.W:]; return (sm[:-4], k.c.values, k.qv.values) if k is not None and len(k) == G.W else None
    with ThreadPoolExecutor(8) as ex: R = [r for r in ex.map(f, ac) if r]
    V = G.vek(np.stack([r[1] for r in R]), np.stack([r[2] for r in R])); d = np.sqrt(((V - q) ** 2).sum(1)); gb = np.sqrt(np.maximum((B ** 2).sum(1) - 2 * B @ q[0] + (q ** 2).sum(), 0)); yz = [100 * (gb < x).mean() for x in d]; C = pd.DataFrame(dict(coin=[r[0] for r in R], fiyat=[r[1][-1] for r in R], d=d, yz=yz, hacim=[tk[r[0] + "USDT"] / 1e6 for r in R], g7=[100 * (r[1][-1] / r[1][0] - 1) for r in R])); C = pd.concat([C, G.komsu(V, B, Y)], axis=1).sort_values("d")
    L += ["", f"## Şu an Binance'te {X}'nin yükseliş öncesi hâline en çok benzeyenler ({len(C)} coin içinde)", "", "| Coin | Fiyat | Benzerlik (yakınlık yüzdeliği) | 7g % | Hacim M$ | Midas | Kendi benzerlerinde %10+ yükselen | %10+ düşen | Kazanan |", "|" + "---|" * 9] + [f"| {r.coin} | {r.fiyat:.5g} | ilk %{r.yz:.1f} | {r.g7:+.1f} | {r.hacim:.1f} | {'✅' if r.coin in HT.MIDAS else '—'} | %{100*r.y10:.0f} | %{100*r.d10:.0f} | %{100*r.kaz:.0f} |" for r in C.head(12).itertuples()]
    print("\n".join(L)); open(f"{HT.OUT}/hacim_ornek_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
