# KOVALAMA-v1: çok hızlı muma atlama kuralı. python -m hacim.kovalama
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C
from hacim.cikis_akilli import tek
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_kovalama.json", "rb").read()).hexdigest()[:12]; M2 = .004; DK = pd.Timedelta(minutes=1)
KUR = ["hemen"] + [f"ele{e}" for e in (4, 6, 8, 10)] + [f"bekle{e}/{r}" for e in (4, 6, 8) for r in (38, 50)] + [f"teyit{e}" for e in (4, 6, 8)]
def ad(k):
    if k == "hemen": return "**Hemen gir (bugünkü)**"
    if k[:3] == "ele": return f"5 dk'da ≥%{k[3:]} yükseldiyse hiç girme"
    if k[:5] == "bekle": e, r = k[5:].split("/"); return f"5 dk'da ≥%{e} yükseldiyse, yükselişin %{r}'i geri gelince gir"
    return f"5 dk'da ≥%{k[5:]} yükseldiyse 5 dk bekle, hâlâ üstündeyse gir"
def cik(o, h, l, c, e, g=None):
    """e'den itibaren; g verilirse limit fiyatı (dolduğu mumda yalnız stop)"""
    O, H_, L, C_ = o[e:].copy(), h[e:].copy(), l[e:], c[e:]
    if g is not None: O[0] = g; H_[0] = g
    return tek(O, H_, L, C_, .06, .10) - M2
def is_(a):
    coin, t, tur = a; t = pd.Timestamp(t); ix = pd.date_range(t - 15 * DK, t + 1440 * DK, freq="min")
    try:
        if tur == "canli": d = pd.concat([x for x in (C.kl(coin + "USDT", "1m", 1000, startTime=int((ix[0] + j * 1000 * DK).timestamp() * 1000)) for j in range(2)) if x is not None]); d = d[~d.index.duplicated()]
        else: d = K.oku(coin + "USDT", sorted({x.strftime("%Y-%m-%d") for x in (ix[0], t, ix[-1])}))
        if d is None: return None
        ix = ix[ix <= d.index[-1]]; d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        o, h, l, c = (d[s].values.astype(float) for s in "ohlc"); i = 16
        if len(d) < 200 or np.isnan(o[8:]).any(): return None
        p = c[i - 1]; h3, h5 = p / l[i - 3:i].min() - 1, p / l[i - 5:i].min() - 1; dip = l[i - 5:i].min(); R = dict(h3=h3, h5=h5, hemen=cik(o, h, l, c, i), mfe=h[i:].max() / o[i] - 1, s10=float(l[i:i + 10].min() <= .94 * o[i]))
        for e in (4, 6, 8, 10): R[f"ele{e}"] = 0. if h5 >= e / 100 else R["hemen"]
        for e in (4, 6, 8):
            for r in (38, 50):
                if h5 < e / 100: R[f"bekle{e}/{r}"] = R["hemen"]; continue
                L = p - (p - dip) * r / 100; j = np.flatnonzero(l[i:i + 30] <= L); R[f"bekle{e}/{r}"] = cik(o, h, l, c, i + j[0], min(L, o[i + j[0]])) if len(j) else 0.
            R[f"teyit{e}"] = R["hemen"] if h5 < e / 100 else cik(o, h, l, c, i + 5) if c[i + 4] > p else 0.
        return R
    except Exception as x: return dict(hata=f"{type(x).__name__} {str(x)[:80]}")
def main():
    kontrol(H, "KOVALAMA-v1"); t0 = time.time(); T = pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"]); T = T[T.model == "eski"]; assert T.coin.nunique() > 100 and "C4" not in set(T.coin); T["s"] = T.t + pd.to_timedelta(T.m - 720, unit="min"); R = []
    for _, g in T.sort_values("s").groupby("coin"):
        son = None
        for r in g.itertuples():
            if son is None or r.s >= son + pd.Timedelta(hours=12): son = r.s; R.append(dict(coin=r.coin, s=r.s, w=r.w, d=r.d))
    E = pd.read_csv(C.CSV, parse_dates=["t"]); E = E[(E.guc >= 1) & (E.t < C.simdi() - pd.Timedelta(hours=4)) & ~E.coin.str.contains("·α")].sort_values("t")
    for _, g in E.groupby("coin"):
        son = None
        for r in g.itertuples():
            if son is None or r.t >= son + pd.Timedelta(hours=12): son = r.t; R.append(dict(coin=r.coin, s=r.t, w=1., d="canli"))
    T = pd.DataFrame(R)
    with ProcessPoolExecutor(20) as ex: Z = list(ex.map(is_, [(r.coin, str(r.s), "canli" if r.d == "canli" else "ars") for r in T.itertuples()], chunksize=10))
    print("hata", [z for z in Z if z and "hata" in z][:3], sum(z is None for z in Z), flush=True); ok = [bool(z) and "hata" not in z for z in Z]; T = pd.concat([T[ok].reset_index(drop=True), pd.DataFrame([z for z, k in zip(Z, ok) if k])], axis=1); f = lambda x: f"%{100*x:+.2f}" if x == x else "—"; o_ = lambda x, k: np.average(x[k], weights=x.w) if len(x) else np.nan; dl = [T[T.d == d] for d in ("secim", "sinav", "canli")]
    L = ["# 🏃 Hızlı muma atlama kuralı", "", f"Seçim {len(dl[0])} · sınav {len(dl[1])} · canlı {len(dl[2])} sinyal · spec `{H}` · yön başı %0,20 masraf", "", "## 1. Sinyalden önceki 5 dakikada ne kadar yükselmişti? (hemen girilirse)", "", "| 5 dk'daki yükseliş | Adet (seçim / sınav / canlı) | Net (seçim / sınav / canlı) | 10 dk içinde stop | 24 saatte +%10 gören | +%30 gören |", "|" + "---|" * 6]
    for a, b in ((-1, .02), (.02, .04), (.04, .06), (.06, .08), (.08, .10), (.10, 9)):
        X = [x[(x.h5 >= a) & (x.h5 < b)] for x in dl]; Y = pd.concat(X); L.append(f"| {'<%2' if a < 0 else '≥%10' if b > 1 else f'%{100*a:.0f}-{100*b:.0f}'} | {' / '.join(str(len(x)) for x in X)} | {' / '.join(f(o_(x, 'hemen')) for x in X)} | %{100*Y.s10.mean():.0f} | %{100*(Y.mfe>=.1).mean():.0f} | %{100*(Y.mfe>=.3).mean():.0f} |")
    W = sorted(KUR, key=lambda k: -o_(dl[0], k)); L += ["", "## 2. Kurallar (sinyal başına; girilmeyen 0 sayılır)", "", "| Kural | Seçim | Sınav | Canlı |", "|---|---|---|---|"] + [f"| {ad(k)} | {f(o_(dl[0], k))} | {f(o_(dl[1], k))} | {f(o_(dl[2], k))} |" for k in W]
    b = next(k for k in W if k != "hemen"); e = int(b.replace("ele", "").replace("teyit", "").replace("bekle", "").split("/")[0]) / 100; hz = [o_(x[x.h5 >= e], "hemen") for x in dl]; g = all(o_(x, b) > o_(x, "hemen") for x in dl) and hz[0] < 0 and hz[1] < 0
    L += ["", f"## Karar: {'GEÇTİ' if g else 'geçmedi'} — {ad(b)}", "", f"Bu eşiği aşan sinyallere hemen girmenin neti: {' / '.join(f(x) for x in hz)}", "", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; X = dl[2][dl[2].h5 >= .06].sort_values("mfe", ascending=False); L += ["", "Canlıda 5 dk'da ≥%6 yükselmişken gelen sinyaller: " + ", ".join(f"{r.coin} (5 dk +%{100*r.h5:.0f}, hemen {f(r.hemen)}, 24s en yüksek +%{100*r.mfe:.0f})" for r in X.head(25).itertuples())]
    print("\n".join(L)); open(f"{HT.OUT}/hacim_kovalama_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
