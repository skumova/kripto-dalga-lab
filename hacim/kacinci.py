# KACINCI-IZ-v1: coinin 24 saatteki kaçıncı izi? python -m hacim.kacinci
import os; os.environ["OMP_NUM_THREADS"] = "1"
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C
from hacim.cikis_akilli import tek
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_kacinci.json", "rb").read()).hexdigest()[:12]; ES = {"hareketli": .8193904, "sessiz": .8225925}; DK = pd.Timedelta(minutes=1); BTC = None; SA = {}; SK = None
def skor():
    global SK
    if SK is None:
        import lightgbm as lgb
        SK = C.Skor(None, None)
        assert set(SK.k) == {"hareketli", "sessiz"}
    return SK
def birim(a):
    coin, g, semb = a; g = pd.Timestamp(g); ix = pd.date_range(g - pd.Timedelta(hours=36), g + pd.Timedelta(hours=48) - DK, freq="min"); ixs = ix[ix < g + pd.Timedelta(hours=24)]; gun = [(g + pd.Timedelta(days=j)).strftime("%Y-%m-%d") for j in (-2, -1, 0, 1)]
    try:
        D = {}
        for q in semb:
            d = K.oku(coin + q, gun if q == "USDT" else gun[:3])
            if d is None:
                if q == "USDT": return []
                continue
            D[q] = d
        u = C.temiz(D["USDT"], ix); D = {q: C.temiz(d, ixs) for q, d in D.items()}
        if D["USDT"].c.isna().sum() or (D["USDT"].qv > 0).sum() < 100: return []
        X = pd.concat([K.ozellik(D, ixs), C.ek(D["USDT"])], axis=1); s = SA[coin]; h_ = ixs.floor("h")
        for k in ("pat30", "sonp"): X[k] = s[k].reindex(h_).values
        X["btc5"], X["btc60"] = BTC.pct_change(5).reindex(ixs), BTC.pct_change(60).reindex(ixs); X = X.replace([np.inf, -np.inf], np.nan).iloc[720:]; hh = h_[720:]; se, q24 = s.ses.reindex(hh).fillna(False).values.astype(bool), s.q24.reindex(hh).fillna(0).values; S_ = skor(); p = np.where(se, S_(X, "sessiz"), S_(X, "hareketli")); es = np.where(se, ES["sessiz"], ES["hareketli"]); i = np.flatnonzero((p >= es) & (q24 >= 3e4))
        if not len(i): return []
        f = pd.Series(i).groupby(hh[i]).min().values; T = X.index[f]; R = []; o, h, l, c = (u[s_].values.astype(float) for s_ in "ohlc")
        for t, j in zip(T, f):
            if t < g: continue
            on = [x for x in T if t - pd.Timedelta(hours=24) < x < t]; k = 720 + j; e = k + 1; O, H_, L, C_ = o[e:e + 1440], h[e:e + 1440], l[e:e + 1440], c[e:e + 1440]
            R.append(dict(coin=coin, t=t, gr="sessiz" if se[j] else "hareketli", no=len(on) + 1, ilkten=c[k] / u.c[on[0]] - 1 if on else 0., mfe60=H_[:60].max() / O[0] - 1, mae60=L[:60].min() / O[0] - 1, mfe=H_.max() / O[0] - 1, mae=L.min() / O[0] - 1, A=tek(O[:60], H_[:60], L[:60], C_[:60], .04, .10), B=tek(O, H_, L, C_, .06, .10), C=tek(O, H_, L, C_, .06, .10, None, 30 if H_[:30].max() < 1.01 * O[0] else None)))
        return R
    except Exception as x: return [dict(hata=f"{type(x).__name__} {str(x)[:80]}")]
def main():
    global BTC
    kontrol(H, "KACINCI-IZ-v1"); t0 = time.time(); Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; hep = {x["symbol"] for x in Y if x["status"] == "TRADING"}; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; bit = C.simdi().normalize() - pd.Timedelta(days=3); bas = bit - pd.Timedelta(days=57)
    def hr(k):
        P = []; e = None
        for _ in range(3):
            d = C.kl(k + "USDT", "1h", 1000, **({"endTime": e} if e else {}))
            if d is None or not len(d): break
            P.append(d); e = int(d.index[0].timestamp() * 1000) - 1
        return k, pd.concat(P).sort_index() if P else None
    with ThreadPoolExecutor(12) as ex:
        for k, d in ex.map(hr, ac):
            if d is None or len(d) < 300 or (k.endswith("B") and 4 <= len(k) <= 7 and d.c.iloc[-1] > 5 and k not in {"ARB", "ORB", "COMB"}): continue
            d = d[~d.index.duplicated()].asfreq("h"); rg = d.h / d.l - 1; q24 = d.qv.fillna(0).rolling(24).sum().shift(1); n_ = np.arange(len(d)); y_ = d.h / d.o >= 1.08; SA[k] = pd.DataFrame(dict(ses=(rg.rolling(24).max().shift(1) < .03) & (q24 >= 3e4), q24=q24, pat30=y_.astype(float).shift(1).rolling(720, min_periods=1).sum(), sonp=np.minimum(n_ - pd.Series(np.where(y_, n_, np.nan), d.index).shift(1).ffill().fillna(-2000), 2000)))
    G = [(k, str(g), [q for q in K.Q if k + q in hep]) for k, s in SA.items() for g in pd.date_range(bas, bit) if g in s.index and s.q24.get(g, 0) >= 3e4 and g - pd.Timedelta(days=3) > s.index[0]]; N = len(G); G = [G[i] for i in np.random.default_rng(3).permutation(N)[:6000]]
    with ThreadPoolExecutor(16) as ex: P = [x for x in ex.map(lambda g: K.oku("BTCUSDT", [g.strftime("%Y-%m-%d")]), pd.date_range(bas - pd.Timedelta(days=3), bit + pd.Timedelta(days=1))) if x is not None]
    BTC = pd.concat([x.c for x in P]).sort_index(); BTC = BTC[~BTC.index.duplicated()].asfreq("min").ffill(); print(N, len(G), f"{time.time()-t0:.0f} sn", flush=True); R = []
    with ProcessPoolExecutor(12) as ex:
        for i, z in enumerate(ex.map(birim, G, chunksize=10)):
            R += z
            if i % 1000 == 999: print(i + 1, len(R), f"{time.time()-t0:.0f} sn", flush=True)
    ht = [r for r in R if "hata" in r]; print("hata", len(ht), ht[:3], flush=True); T = pd.DataFrame([r for r in R if "hata" not in r]); T.to_csv("/tmp/kacinci.csv"); a, b = (T.t < bas + (bit - bas) / 2).values, (T.t >= bas + (bit - bas) / 2).values; f = lambda x: f"%{100*x:+.2f}"; pc = lambda x: f"%{100*np.mean(x):.0f}" if len(x) else "—"
    L = ["# 🔢 Kaçıncı iz?", "", f"{len(G):,} rastgele coin-gün, son 60 gün · {len(T):,} iz · spec `{H}`", ""]
    for ad, m0 in (("Bütün izler", np.ones(len(T), bool)), ("⚡ Hareketli coinler", (T.gr == "hareketli").values), ("Sessiz coinler", (T.gr == "sessiz").values)):
        L += [f"## {ad}", "", "| Kaçıncı iz | Adet (ilk / son 30 gün) | Coin | 1 saatte +%5 | 24 saatte +%10 | 24 saatte −%5 | 60 dk (stop %4 hedef %10) | 24s stop %6 hedef %10 | + 30 dk kuralı |", "|" + "---|" * 9]
        for n, m in (("1.", T.no == 1), ("2.", T.no == 2), ("3.", T.no == 3), ("4-5.", T.no.between(4, 5)), ("6. ve sonrası", T.no >= 6), ("**1-2.**", T.no <= 2), ("**3 ve sonrası**", T.no >= 3)):
            m = m.values & m0; X = T[m]
            if not len(X): continue
            L.append(f"| {n} | {(m&a).sum()} / {(m&b).sum()} | {X.coin.nunique()} | {pc(X.mfe60>=.05)} | {pc(X.mfe>=.1)} | {pc(X.mae<=-.05)} | " + " | ".join(f"{f(T[q][m&a].mean()-.004)} / {f(T[q][m&b].mean()-.004)}" for q in "ABC") + " |")
        L.append("")
    L += ["Net sütunları: ilk 30 gün / son 30 gün, yön başı %0,20 masraf (Midas %0,12 + fiyat farkı payı). %0,40 için 0,40 puan düş.", "", "## 3. ve sonraki izde fiyat ilk izden ne kadar yukarıda?", "", "| İlk izden beri | Adet | 24s net (stop %6 hedef %10) | 24 saatte +%10 |", "|---|---|---|---|"]; m3 = (T.no >= 3).values
    for n, m in (("aşağıda", T.ilkten < 0), ("%0-3", T.ilkten.between(0, .03)), ("%3-8", T.ilkten.between(.03, .08)), ("%8-20", T.ilkten.between(.08, .2)), (">%20", T.ilkten > .2)): X = T[m.values & m3]; L.append(f"| {n} | {len(X)} | {f(X.B.mean()-.004) if len(X) else '—'} | {pc(X.mfe>=.1)} |")
    def gec(q): y = T[q] - .004; X = T[m3]; en = y[m3].groupby(X.coin).sum().nlargest(3).index; h3 = y[m3 & ~T.coin.isin(en).values].mean(); return min(y[m3 & a].mean(), y[m3 & b].mean(), h3) > 0 and all(y[m3 & d].mean() > y[~m3 & d].mean() for d in (a, b)), h3
    z = {q: gec(q) for q in "BC"}; L += ["", f"## Karar: {'GEÇTİ' if any(v[0] for v in z.values()) else 'geçmedi'}", "", " · ".join(f"{q}: en iyi 3 coin hariç {f(v[1])}" for q, v in z.items()), "", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_kacinci_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
