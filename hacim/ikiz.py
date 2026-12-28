# Grafik karşılaştırma (betimsel): python -m hacim.ikiz — tetik/ikiz.txt: "BARD FRAX@2026-12-28T15:10 HOME@2026-12-28T08:49"
import time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from hacim.gecmis import ozet as gun
from hacim.oncesi import ozet as dk, tam
TR = pd.Timedelta(hours=3); W = 168
def yol(d, t, w=W): x = np.log(d.c[d.index < t.floor("h")].values[-w:]); return x - x.mean() if len(x) == w else None
def ben(a, b): return float(np.corrcoef(a, b)[0, 1])
def dakika(c, t):
    ms = int(t.timestamp() * 1000); a = C.kl(c + "USDT", "1m", 720, endTime=ms); b = C.kl(c + "USDT", "1m", 720, endTime=ms - 720 * 60000); return dk(tam(pd.concat([b, a]), pd.date_range(t - pd.Timedelta(minutes=1439), t, freq="min")))
def main():
    t0 = time.time(); s = open(f"{HT.KOK}/tetik/ikiz.txt").read().split("\n")[0].split(); hdf = s[0]; ORN = [(x.split("@")[0], pd.Timestamp(x.split("@")[1])) for x in s[1:]]; now = pd.Timestamp.now("UTC").tz_localize(None).floor("min") - pd.Timedelta(minutes=1)
    Yh = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Yh if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]
    def cek(c):
        a = C.kl(c + "USDT", "1h", 1000)
        if a is None or len(a) < 1000: return c, a
        b = C.kl(c + "USDT", "1h", 1000, endTime=int(a.index[0].timestamp() * 1000) - 1); return c, a if b is None else pd.concat([b, a])
    with ThreadPoolExecutor(12) as ex: P = {c: d for c, d in ex.map(cek, sorted(set(ac) | {"BTC"})) if d is not None and len(d) > 400}
    KY = [(hdf + " şimdi", hdf, now)] + [(f"{c} sinyal öncesi", c, t) for c, t in ORN]; G = {ad: {**(gun(P[c], t) or {}), **(dakika(c, t) or {}), "atr": (P[c][P[c].index < t.floor('h')].iloc[-72:].pipe(lambda d: (d.h / d.l - 1).mean()))} for ad, c, t in KY}
    y = lambda x: f"%{100*x:+.1f}"; k = lambda x: f"×{x:.1f}"; S = [("7 günlük getiri", "g7", y), ("14 günlük getiri", "g14", y), ("30 günlük tepeye uzaklık", "tepe30", y), ("Hacim: 7 gün / önceki 30 gün", "hac", k), ("Önceki sıçramaların tutunması", "tut", y), ("14 günde sıçrama sayısı", "sic", lambda x: f"{x:.0f}"), ("Saatlik ortalama mum boyu (3 gün)", "atr", lambda x: f"%{100*x:.1f}"), ("Son 24 saat (son 15 dk hariç)", "haz24", y), ("Son 3 saat (son 15 dk hariç)", "haz3", y), ("Son 15 dk", "son15", y), ("Son 3 saatte hacim artışı", "hz3", k), ("Son 15 dk hacim patlaması", "h15", k), ("Alıcı payı 3 saat", "al3", lambda x: f"%{100*x:.0f}"), ("Alıcı payı 15 dk", "al15", lambda x: f"%{100*x:.0f}"), ("24 saatlik tepeye uzaklık", "tep24", y), ("24 saatlik dipten", "dip24", y)]
    L = [f"# {hdf} gerçekten {' ve '.join(c for c, _ in ORN)} gibi mi?", "", f"Ölçüm: {now+TR:%d.%m %H:%M} TR", "", "| | " + " | ".join(a for a, _, _ in KY) + " |", "|---|" + "---|" * len(KY)] + [f"| {a} | " + " | ".join(f(G[x][q]) if q in G[x] and G[x][q] == G[x][q] else "—" for x, _, _ in KY) + " |" for a, q, f in S] + ["", "## Grafik şekli (1,00 = aynı)", "", f"| Örnek | {hdf} 7 gün | {hdf} 2 gün | Bugün bütün coinler içinde sırası (7 gün) | En çok benzeyen 5 |", "|---|---|---|---|---|"]
    ne = 48
    for c, t in ORN:
        a, a2 = yol(P[c], t), yol(P[c], t, ne); r = sorted(((ben(a, z), q) for q, d in P.items() if q != c and (z := yol(d, now)) is not None and z.std() > 0), reverse=True); sira = [q for _, q in r].index(hdf) + 1; L.append(f"| {c} | {ben(a, yol(P[hdf], now)):.2f} | {ben(a2, yol(P[hdf], now, ne)):.2f} | {sira} / {len(r)} | " + ", ".join(f"{q} {v:.2f}" for v, q in r[:5]) + " |")
    L += ["", "## Son 80 günde bu şekle benzeyenler sonra ne yaptı? (24 saat)", "", "| Grup | An | +%10'u −%6'dan önce gören | −%6'yı önce gören | Ortalama net (stop %6, +%10'da çık) |", "|---|---|---|---|---|"]
    def son(d, i):
        g = d.c.values[i]; h, l, c = (d[x].values[i + 1:i + 25] for x in ("h", "l", "c"))
        if len(c) < 24: return None
        a = np.flatnonzero(l <= .94 * g); b = np.flatnonzero(h >= 1.1 * g); a, b = a[0] if len(a) else 99, b[0] if len(b) else 99; return (-.06 if a <= b and a < 99 else .10 if b < 99 else c[-1] / g - 1) - .008, b < a and b < 99, a <= b and a < 99
    Z = []; tp = {c: yol(P[c], t) for c, t in ORN}
    for q, d in P.items():
        if q == "BTC": continue
        lc = np.log(d.c.values)
        for i in range(W - 1, len(d) - 25, 6):
            x = lc[i - W + 1:i + 1]; x = x - x.mean(); sd = x.std()
            if sd == 0 or any(q == c and abs(d.index[i] - t) < pd.Timedelta(hours=W) for c, t in ORN): continue
            z = son(d, i)
            if z: Z.append((q, d.index[i], *[float((x @ tp[c]) / (len(x) * sd * tp[c].std())) for c in tp], *z))
    Z = pd.DataFrame(Z, columns=["coin", "t", *tp, "net", "iyi", "kotu"]); f = lambda x: f"{len(x):,} | %{100*x.iyi.mean():.0f} | %{100*x.kotu.mean():.0f} | %{100*x.net.mean():+.2f}" if len(x) else "0 | — | — | —"; L.append(f"| Bütün anlar | {f(Z)} |")
    for c in tp:
        v = ben(tp[c], yol(P[hdf], now)); x = Z.sort_values(c, ascending=False).groupby("coin").head(3); L += [f"| {c}'e en çok benzeyen 300 an | {f(x.head(300))} |", f"| {c}'e {hdf} kadar benzeyenler ({v:.2f} ±0,05) | {f(Z[(Z[c]-v).abs() <= .05])} |"]
    d = P[hdf]; b = C.kl(hdf + "TRY", "1h", 30); b4 = C.kl(hdf + "TRY", "4h", 12); q15 = C.kl("BTCUSDT", "15m", 12); fm = lambda x, n: [f"{i+TR:%H:%M} A{r.o:.6g} Y{r.h:.6g} D{r.l:.6g} K{r.c:.6g} hacim {r.qv:,.0f}{'' if r.kapali else ' (açık)'}" for i, r in x.tail(n).iterrows()]
    L += ["", f"## {hdf}/TRY saatlik", ""] + ["- " + x for x in fm(b, 10)] + ["", f"## {hdf}/TRY 4 saatlik", ""] + ["- " + x for x in fm(b4, 7)] + ["", "## BTC 15 dakikalık", ""] + ["- " + x for x in fm(q15, 9)] + ["", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_ikiz_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
