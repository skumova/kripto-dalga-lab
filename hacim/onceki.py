# Yükselmeden önce fiyat/grafik nasıldı: python -m hacim.onceki  (tetik/onceki.txt ilk satır: coinler) — betimsel
import time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
KN = open(f"{HT.KOK}/tetik/onceki.txt").read().split("\n")[0].split()
AD = {"dip30": "30 günlük dipten yukarıda (%)", "tep30": "30 günlük tepeden aşağıda (%)", "dus90": "90 günlük tepeden aşağıda (%)", "g24": "son 24 saat (%)", "g7": "son 7 gün (%)", "bg7": "BTC'ye göre 7 gün (%)", "bant": "son 24s bant genişliği (%)", "sik": "24s bant / 30 günün ortalaması", "e50": "1H EMA50'ye uzaklık (%)", "e200": "1H EMA200'e uzaklık (%)", "dipy": "yükselen dip (son 24s dip / önceki 48s dip, %)", "kir3": "3 günlük tepeye uzaklık (%)", "kir10": "10 günlük tepeye uzaklık (%)", "hac24": "24s hacim / 30 gün ort.", "hac4": "son 4s hacim / 7 gün ort.", "alic": "alıcı payı 24s (%)", "pat": "30 günde +%8 saat sayısı", "sonp": "son sıçramadan beri gün", "lq": "24s hacim (mn $)", "rsi": "RSI 1H"}
def cek(s):
    p = []; son = None
    for _ in range(5):
        d = C.kl(s, "1h", 1000, **({"endTime": son} if son else {}))
        if d is None or not len(d): break
        p.append(d); son = int(d.index[0].timestamp() * 1000) - 1
        if len(d) < 1000: break
    d = pd.concat(p); return d[~d.index.duplicated()].sort_index().asfreq("h") if p else None
def oz(d, b):
    c = d.c.ffill(); h, l = d.h.fillna(c), d.l.fillna(c); q = d.qv.fillna(0); X = pd.DataFrame(index=d.index); hi, lo = lambda n: h.rolling(n, min_periods=n // 2).max(), lambda n: l.rolling(n, min_periods=n // 2).min()
    X["dip30"], X["tep30"], X["dus90"] = 100 * (c / lo(720) - 1), 100 * (c / hi(720) - 1), 100 * (c / hi(2160) - 1); X["g24"], X["g7"] = 100 * (c / c.shift(24) - 1), 100 * (c / c.shift(168) - 1); X["bg7"] = X.g7 - 100 * (b / b.shift(168) - 1).reindex(d.index); bn = 100 * (hi(24) / lo(24) - 1); X["bant"], X["sik"] = bn, bn / bn.rolling(720, min_periods=300).mean(); X["e50"], X["e200"] = 100 * (c / c.ewm(span=50).mean() - 1), 100 * (c / c.ewm(span=200).mean() - 1); X["dipy"] = 100 * (lo(24) / lo(48).shift(24) - 1); X["kir3"], X["kir10"] = 100 * (c / hi(72).shift(1) - 1), 100 * (c / hi(240).shift(1) - 1)
    X["hac24"] = q.rolling(24).mean() / q.rolling(720, min_periods=300).mean(); X["hac4"] = q.rolling(4).mean() / q.rolling(168).mean(); X["alic"] = 100 * d.tbq.fillna(0).rolling(24).sum() / q.rolling(24).sum(); y = h / d.o >= 1.08; n = np.arange(len(d)); X["pat"] = y.rolling(720, min_periods=1).sum(); X["sonp"] = (n - pd.Series(np.where(y, n, np.nan), d.index).ffill()) / 24; X["lq"] = q.rolling(24).sum() / 1e6; f = c.diff(); X["rsi"] = 100 - 100 / (1 + f.clip(lower=0).ewm(alpha=1 / 14).mean() / (-f.clip(upper=0)).ewm(alpha=1 / 14).mean()); return X.replace([np.inf, -np.inf], np.nan)
def auc(x, y): k = np.isfinite(x); x, y = x[k], y[k]; n1 = y.sum(); return (pd.Series(x).rank().values[y].sum() - n1 * (n1 + 1) / 2) / (n1 * (~y).sum())
def main():
    t0 = time.time(); Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]; ex = ThreadPoolExecutor(12); D = dict(zip(ac, ex.map(lambda c: cek(c + "USDT"), ac))); b = D["BTC"].c.ffill(); T = []; L = ["# Yükselmeden önce fiyat ve grafik nasıldı?", "", f"{pd.Timestamp.now('UTC').tz_localize(None)+C.TR:%d.%m.%Y %H:%M} (TR)", ""]; V = {}
    for k, d in D.items():
        if d is None or len(d) < 1000 or k in ("BTC", "ETH", "BNB"): continue
        X = oz(d, b); c, o = d.c.ffill(), d.o.shift(-1); n = len(d); h, l, cc = d.h.values, d.l.values, c.values; ix = [i for i in range(max(720, n - 24 * 121), n - 25) if d.index[i].hour % 4 == 3 and np.isfinite(d.o.values[i + 1])]; R = []
        for i in ix:
            g = d.o.values[i + 1]; H, W = h[i + 1:i + 25], l[i + 1:i + 25]; a, z = np.flatnonzero(W <= .94 * g), np.flatnonzero(H >= 1.10 * g); a, z = a[0] if len(a) else 99, z[0] if len(z) else 99; R.append((np.nanmax(H) / g - 1, (-.06 if a <= z and a < 99 else .10 if z < 99 else cc[i + 24] / g - 1) - .008))
        if R: x = X.iloc[ix].copy(); x["tepe"], x["net"] = zip(*R); x["coin"] = k; T.append(x[x.lq >= .1])
        V[k] = (d, X)
    for k in KN:
        d, X = V[k]; e = d.iloc[-60:]; g = e.h[::-1].rolling(12, min_periods=1).max()[::-1].shift(-1) / e.c - 1; i = g.idxmax(); L += [f"## {k}: çıkış {i+pd.Timedelta(hours=1)+C.TR:%d.%m %H:%M} TR, {e.c[i]:.5g} $ → 12 saatte %{100*g[i]:+.0f}", ""]; V[k] = (d, X, i)
    T = pd.concat(T); T["t"] = T.index; y = (T.tepe >= .20).values; s = T.t.max() - pd.Timedelta(days=40); e1, e2 = (T.t < s - pd.Timedelta(days=1)).values, (T.t >= s).values
    L += [f"{T.coin.nunique()} coin, son 120 gün, 4 saatte bir {len(T):,} an. Yükseliş = sonraki 24 saatte +%20 ({y.sum():,} an, %{100*y.mean():.1f}; {T.coin[y].nunique()} coin).", "", "| Özellik | " + " | ".join(f"{k} (1s önce)" for k in KN) + " | Yükselenler ortanca | Diğerleri ortanca | Ayırma: ilk 80 gün | son 40 gün |", "|" + "---|" * (len(KN) + 5)]; AU = {}
    for f, a in AD.items(): v = T[f].values.astype(float); AU[f] = (auc(v[e1], y[e1]), auc(v[e2], y[e2])); L.append(f"| {a} | " + " | ".join(f"{V[k][1][f][V[k][2]]:.1f}" for k in KN) + f" | {np.nanmedian(v[y]):.1f} | {np.nanmedian(v[~y]):.1f} | {AU[f][0]:.2f} | {AU[f][1]:.2f} |")
    L += ["", "24 saat önceki halleri:", "", "| Özellik | " + " | ".join(KN) + " |", "|" + "---|" * (len(KN) + 1)] + [f"| {a} | " + " | ".join(f"{V[k][1][f][V[k][2]-pd.Timedelta(hours=24)]:.1f}" for k in KN) + " |" for f, a in AD.items()]
    KS = {"sık sıçrayan (30 günde ≥3)": T["pat"] >= 3, "bant geniş (24s ≥%10)": T.bant >= 10, "yükselen dip": T.dipy > 0, "EMA200 üstünde": T.e200 > 0, "7 günde BTC'den ≥5 puan iyi": T.bg7 >= 5, "3 günlük tepeye ≤%3": T.kir3 >= -3, "hacim 24s ≥1,5 kat": T.hac24 >= 1.5, "sıkışma (bant ort. altı)": T.sik < .8, "30g dibe yakın (≤%15)": T.dip30 <= 15}
    KS["sıçrayan + dip + EMA200 + BTC'den iyi"] = KS["sık sıçrayan (30 günde ≥3)"] & (T.dipy > 0) & (T.e200 > 0) & (T.bg7 >= 5); KS["yukarıdaki + 3g tepeye yakın"] = KS["sıçrayan + dip + EMA200 + BTC'den iyi"] & (T.kir3 >= -3); KS["yukarıdaki + hacim"] = KS["yukarıdaki + 3g tepeye yakın"] & (T.hac24 >= 1.5); KS["sıçrayan + sıkışma + EMA200"] = KS["sık sıçrayan (30 günde ≥3)"] & (T.sik < .8) & (T.e200 > 0); KS["her an (karşılaştırma)"] = T.lq > 0
    L += ["", "| Koşul | An | +%20 gören (80g) | +%20 gören (40g) | Yükselişlerin kaçını kapsar | İşlem yapılsa ort. (80g) | (40g) |", "|---|---|---|---|---|---|---|"]
    for a, m in KS.items(): m = m.fillna(False).values; L.append(f"| {a} | {m.sum():,} | %{100*y[m&e1].mean():.1f} | %{100*y[m&e2].mean():.1f} | %{100*(y&m).sum()/y.sum():.0f} | %{100*T.net[m&e1].mean():+.2f} | %{100*T.net[m&e2].mean():+.2f} |")
    sn = []
    for k, z in V.items():
        x = z[1].iloc[-1]
        if x["pat"] >= 3 and x.dipy > 0 and x.e200 > 0 and x.bg7 >= 5 and x.lq >= .1: sn.append((k, x))
    L += ["", f"Şu an bu tabloda olanlar (sıçrayan + yükselen dip + EMA200 üstü + BTC'den iyi): {len(sn)}", "", "| Coin | Midas | Fiyat | 24s % | 7g % | 3g tepeye % | Hacim kat | 30g sıçrama |", "|---|---|---|---|---|---|---|---|"] + [f"| {k} | {'✅' if k in HT.MIDAS else '—'} | {V[k][0].c.iloc[-1]:.5g} | {x.g24:+.1f} | {x.g7:+.1f} | {x.kir3:+.1f} | {x.hac24:.1f} | {x['pat']:.0f} |" for k, x in sorted(sn, key=lambda z: -z[1]["pat"])[:25]] + ["", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_onceki_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
