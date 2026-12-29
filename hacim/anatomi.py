# Bir yükselişin anatomisi (betimsel): python -m hacim.anatomi — tetik/anatomi.txt ilk satır: "EDEN 2026-12-29T07:26" (UTC sinyal anı)
import time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from hacim.oncesi import ozet, tam, AD
from hacim.akis import islemler
TR = pd.Timedelta(hours=3); GUN = 60
def dakikalar(s, son, gun):
    b = int(son.timestamp() * 1000); uc = [b - i * 1000 * 60000 for i in range(int(gun * 1.44) + 1)]
    with ThreadPoolExecutor(8) as ex: p = [d for d in ex.map(lambda e: C.kl(s, "1m", 1000, endTime=e), uc) if d is not None and len(d)]
    d = pd.concat(p); return d[~d.index.duplicated()].sort_index()
def main():
    t0 = time.time(); c, t = open(f"{HT.KOK}/tetik/anatomi.txt").read().split()[:2]; t = pd.Timestamp(t); now = pd.Timestamp.now("UTC").tz_localize(None).floor("min") - pd.Timedelta(minutes=1); S = c + "USDT"
    d = dakikalar(S, now, GUN); ix = pd.date_range(d.index[0], now, freq="min"); d = tam(d, ix); btc = dakikalar("BTCUSDT", now, 2).c.reindex(ix).ffill(); g = d.c[t]; L = [f"# {c} yükselişinin anatomisi", "", f"Sinyal {t+TR:%d.%m %H:%M} TR, fiyat {g:.5g} · ölçüm {now+TR:%H:%M} · 60 günlük dakika verisi {d.index[0]+TR:%d.%m}'dan", ""]
    s = d[d.index > t]; L += [f"Sinyalden sonra tepe {s.h.max():.5g} (%{100*(s.h.max()/g-1):+.1f}, {s.h.idxmax()+TR:%H:%M}) · dip {s.l.min():.5g} (%{100*(s.l.min()/g-1):+.1f}, {s.l.idxmin()+TR:%H:%M}) · şimdi {s.c.iloc[-1]:.5g} (%{100*(s.c.iloc[-1]/g-1):+.1f})", ""]
    G = d.groupby(d.index.floor("D")).agg(o=("c", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), qv=("qv", "sum")); L += ["## Son 16 gün", "", "| Gün | Kapanış | Günlük | En yüksek | En düşük | Hacim $ |", "|---|---|---|---|---|---|"] + [f"| {i:%d.%m} | {r.c:.5g} | %{100*(r.c/r.o-1):+.1f} | {r.h:.5g} | {r.l:.5g} | {r.qv:,.0f} |" for i, r in G.tail(16).iterrows()]
    def blok(x, f, b): return x.groupby(x.index.floor(f)).agg(o=("c", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), qv=("qv", "sum"), n=("n", "sum"), tb=("tbq", "sum")).tail(b)
    ort = d.qv[(d.index > t - pd.Timedelta(days=7)) & (d.index <= t)].mean(); tb = lambda B, m: [f"| {i+TR:%d.%m %H:%M} | {r.c:.5g} | %{100*(r.h/r.l-1):.1f} | {r.qv:,.0f} | ×{r.qv/ort/m:.1f} | {r.n:.0f} | %{100*r.tb/r.qv if r.qv else 0:.0f} | %{100*(btc.asof(i+pd.Timedelta(minutes=m-1))/btc.asof(i-pd.Timedelta(minutes=1))-1):+.2f} |" for i, r in B.iterrows()]; bas = ["| Saat | Kapanış | Dalga | Hacim $ | 7 gün ort. katı | İşlem | Alıcı | BTC |", "|---|---|---|---|---|---|---|---|"]
    o = d[d.index <= t]; L += ["", "## Önceki 26 saat (saatlik)", ""] + bas + tb(blok(o, "h", 26), 60) + ["", "## Önceki 3 saat (15 dakikalık)", ""] + bas + tb(blok(o, "15min", 13), 15) + ["", "## Dakika dakika (−30 … +45)", ""] + bas + tb(blok(d[(d.index > t - pd.Timedelta(minutes=30)) & (d.index <= t + pd.Timedelta(minutes=45))], "min", 75), 1)
    L += ["", "## Pariteler ve büyük emirler", ""]; kur = float(A.get("ticker/price", {"symbol": "USDTTRY"})["price"])
    for q, k in (("USDT", 1), ("TRY", 1 / kur), ("USDC", 1)):
        if not A.get("ticker/price", {"symbol": c + q}): continue
        x = islemler(c + q, 7)
        if not len(x): continue
        x["usd"] = x.tut * k; e = x.groupby(["t", "al"], as_index=False).agg(usd=("usd", "sum"), p=("p", "last")); L.append(f"**{c+q}** (veri {x.t.min()+TR:%H:%M}'den)"); L.append("")
        for ad, a, b in (("3 saat–30 dk önce", 180, 30), ("son 30 dk", 30, 0), ("ilk 40 dk sonra", 0, -40)):
            u = x[(x.t > t + pd.Timedelta(minutes=1 - a)) & (x.t <= t + pd.Timedelta(minutes=1 - b))]
            if len(u): v = e[(e.t > t + pd.Timedelta(minutes=1 - a)) & (e.t <= t + pd.Timedelta(minutes=1 - b))]; bu = v[v.usd >= 1000]; L.append(f"- {ad}: hacim {u.usd.sum():,.0f} $ · alıcı %{100*u.usd[u.al].sum()/u.usd.sum():.0f} · 1.000 $ üstü {bu.al.sum()} alım ({bu.usd[bu.al].sum():,.0f} $) / {(~bu.al).sum()} satış ({bu.usd[~bu.al].sum():,.0f} $)")
        L += ["", "En büyük 8 emir (sinyale kadar): " + " · ".join(f"{r.t+TR:%H:%M:%S} {'AL' if r.al else 'SAT'} {r.usd:,.0f}$" for r in e[e.t <= t + pd.Timedelta(minutes=1)].sort_values("usd", ascending=False).head(8).itertuples()), ""]
    V = d.values; kol = list(d.columns); an = range(1439, len(d) - 2, 15); R = []; hh, ll, cc = d.h.values, d.l.values, d.c.values
    for i in an:
        z = ozet(d.iloc[i - 1439:i + 1])
        if z is None: continue
        f = cc[i]; h, l = hh[i + 1:i + 1441], ll[i + 1:i + 1441]; a = np.flatnonzero(l <= .94 * f); b = np.flatnonzero(h >= 1.1 * f); a, b = a[0] if len(a) else 10 ** 6, b[0] if len(b) else 10 ** 6; tamam = len(h) >= 1440 or a < 10 ** 6 or b < 10 ** 6; R.append(dict(t=d.index[i], iyi=b < a, kotu=a <= b and a < 10 ** 6, net=(-.06 if a <= b and a < 10 ** 6 else .10 if b < 10 ** 6 else (cc[min(i + 1440, len(cc) - 1)] / f - 1)) - .008, tamam=tamam, **z))
    R = pd.DataFrame(R); z = ozet(d[d.index <= t].tail(1440)); R = R[(R.t < t - pd.Timedelta(hours=24)) & R.tamam].reset_index(drop=True); fm = {"stp": "{:.1f}", "bas": "{:.0f}", "sik": "{:.2f}", "hz3": "×{:.1f}", "h15": "×{:.1f}", "buy": "×{:.1f}"}
    L += ["## Sinyal anındaki durum, EDEN'in kendi 60 gününe göre".replace("EDEN", c), "", "| Ölçü | Sinyal anı | Kendi ortancası | Yüzdelik | Sonrası +%10 olan anların ortancası |", "|---|---|---|---|---|"]; w = lambda k, v: fm[k].format(v) if k in fm else f"%{100*v:.1f}"
    for k, ad in AD.items(): L.append(f"| {ad} | {w(k, z[k])} | {w(k, R[k].median())} | %{100*(R[k] < z[k]).mean():.0f} | {w(k, R[k][R.iyi].median())} |")
    KS = ["son15", "haz3", "dar3", "hz3", "h15", "al15", "tep24", "kir"]; q = lambda k, v: (R[k] < v).mean(); D = np.sqrt(sum((R[k].rank(pct=True).values - q(k, z[k])) ** 2 for k in KS)); se = []
    for i in np.argsort(D):
        if all(abs(R.t[i] - R.t[j]) >= pd.Timedelta(hours=6) for j in se): se.append(i)
        if len(se) == 40: break
    y = lambda x: f"{len(x)} | %{100*x.iyi.mean():.0f} | %{100*x.kotu.mean():.0f} | %{100*x.net.mean():+.2f}"; L += ["", f"## {c}'in geçmişinde aynı görüntüden sonra (24 saat)", "", "| Grup | An | Önce +%10 | Önce −%6 | Ortalama net |", "|---|---|---|---|---|", f"| Bütün anlar (15 dk'da bir) | {y(R)} |", f"| Bugüne en çok benzeyen 20 (en az 6 saat arayla) | {y(R.iloc[se[:20]])} |", f"| En çok benzeyen 40 | {y(R.iloc[se])} |"]
    k2 = (R.h15 >= z["h15"] * .7) & (R.son15 >= .7 * z["son15"]); u = []; [u.append(i) for i in np.flatnonzero(k2) if not u or R.t[i] - R.t[u[-1]] >= pd.Timedelta(hours=6)]; L.append(f"| Aynı güçte 15 dk hacim ve fiyat patlaması | {y(R.iloc[u]) if u else '0 | — | — | —'} |")
    H1 = d.resample("h").agg(dict(h="max", l="min", c="last", qv="sum")); j = H1[(H1.h / H1.c.shift(1) - 1) >= .08]; L += ["", f"## 60 gündeki saatlik ≥%8 sıçramalar: {len(j)}", "", "| Saat (TR) | Sıçrama | Önceki 3 saat hacim / önceki 24 saat | Önceki 3 saat fiyat | 24 saat sonra |", "|---|---|---|---|---|"]
    for i in j.index[-22:]: n = H1.index.get_loc(i); p = H1.c.iloc[n - 1]; L.append(f"| {i+TR:%d.%m %H:00} | %{100*(H1.h.iloc[n]/p-1):+.0f} | ×{H1.qv.iloc[n-3:n].mean()/max(H1.qv.iloc[max(n-27,0):n-3].mean(),1):.1f} | %{100*(p/H1.c.iloc[n-4]-1):+.1f} | {'%'+format(100*(H1.c.iloc[n+24]/H1.h.iloc[n]-1),'+.0f')+' (tepeden)' if n+24 < len(H1) else '—'} |")
    L += ["", f"Saatlere göre (TR): " + ", ".join(f"{a}:00 ×{b}" for a, b in (j.index + TR).hour.value_counts().head(6).items()), "", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_anatomi_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
