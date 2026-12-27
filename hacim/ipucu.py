# IPUCU-v1: python -m hacim.ipucu   (KDL_SAHTE=1 → öz test)
import json, time, hashlib, numpy as np, pandas as pd
import anlik as A, hacim.test as HT
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_ipucu.json", "rb").read(); S = json.loads(HAM); H = hashlib.sha256(HAM).hexdigest()[:12]; M = .004
AD = dict(r1="son 1 saat getirisi", r3="son 3 saat getirisi", r6="son 6 saat getirisi", r24="son 24 saat getirisi", r168="son 7 gün getirisi", v1="son 1 saatin hacmi (7g ort. göre)", v3="son 3 saatin hacmi", v6="son 6 saatin hacmi", v24="son 24 saatin hacmi", a1="alıcı payı 1s", a3="alıcı payı 3s", a24="alıcı payı 24s", ad="alıcı payı farkı (6s-7g)", n3="işlem sayısı artışı 3s", b3="ortalama işlem büyüklüğü artışı 3s", bm="son 6 saatte en büyük saatlik hacim sıçraması", dar="mum daralması (24s/7g)", dar6="mum daralması (6s/7g)", ses="kaç saattir %3'ten az oynuyor", oyn="7 günlük oynaklık", tp="7g tepeye uzaklık", dp="7g dipten yükseklik", tp30="30g tepeye uzaklık", pat="son 90 günde ani patlama sayısı", son="son patlamadan beri saat", lq="günlük hacim büyüklüğü", fy="birim fiyat (log)", yas="listede geçen süre", saat="günün saati", gun="haftanın günü", btc6="BTC 6 saat", btc24="BTC 24 saat", gen="piyasada son 6 saatte patlayan payı")
def tablo(P):
    T = []; b = P["BTC"].c
    for k, d in P.items():
        if k == "BTC" or len(d) < 24 * 45: continue
        c, h, l, q, n, tb = d.c, d.h, d.l, d.qv, d.n, d.tbq; X = pd.DataFrame(index=d.index); q7 = q.rolling(168).mean().replace(0, np.nan)
        for s, w in (("r1", 1), ("r3", 3), ("r6", 6), ("r24", 24), ("r168", 168)): X[s] = c.pct_change(w, fill_method=None)
        for s, w in (("v1", 1), ("v3", 3), ("v6", 6), ("v24", 24)): X[s] = q.rolling(w).mean() / q7
        ap = lambda w: tb.rolling(w).sum() / q.rolling(w).sum().replace(0, np.nan)
        X["a1"], X["a3"], X["a24"], X["ad"] = ap(1), ap(3), ap(24), ap(6) - ap(168); X["n3"] = n.rolling(3).mean() / n.rolling(168).mean().replace(0, np.nan); X["b3"] = (q.rolling(3).sum() / n.rolling(3).sum().replace(0, np.nan)) / (q.rolling(168).sum() / n.rolling(168).sum().replace(0, np.nan)); X["bm"] = q.rolling(6).max() / q7
        rg = h / l - 1; X["dar"] = rg.rolling(24).mean() / rg.rolling(168).mean(); X["dar6"] = rg.rolling(6).mean() / rg.rolling(168).mean(); say = np.arange(len(d)); bz = pd.Series(np.where((rg >= .03).values, say, np.nan), index=d.index).ffill().fillna(0); X["ses"] = np.minimum(say - bz.values, 500)
        X["oyn"] = rg.rolling(168).mean(); X["tp"] = c / h.rolling(168).max() - 1; X["dp"] = c / l.rolling(168).min() - 1; X["tp30"] = c / h.rolling(720).max() - 1
        pt = (h / c.shift(1) - 1 >= .08).astype(float); X["pat"] = pt.rolling(2160, min_periods=720).sum(); X["son"] = np.minimum(say - pd.Series(np.where(pt > 0, say, np.nan), index=d.index).ffill().fillna(-2000).values, 2000)
        q24 = q.rolling(24).sum(); X["lq"] = np.log10(q24.clip(lower=1)); X["fy"] = np.log10(c); X["yas"] = say; X["btc6"] = b.pct_change(6).reindex(X.index); X["btc24"] = b.pct_change(24).reindex(X.index); X["q24"] = q24; X["pt6"] = pt.rolling(6).max()
        o1, h1, l1, c1 = (d[s].values for s in "ohlc"); N = len(d); f = pd.Series(h1).rolling(6).max().shift(-6).values; X["y"] = np.where(np.isnan(f), np.nan, f >= 1.12 * c1); X["sat"] = say; X["coin"] = k
        s = (X.index.hour % 4 == 3) & (say >= 1000) & (say + 8 < N); X = X[s]; X = X[(X.q24 >= 1e5) & X.y.notna()]; T.append(X.reset_index(names="t"))
    T = pd.concat(T, ignore_index=True); T["t"] += pd.Timedelta(hours=1); T["saat"] = (T.t.dt.hour + 3) % 24; T["gun"] = T.t.dt.dayofweek; T["gen"] = T.groupby("t").pt6.transform("mean")
    for c in AD: T[c] = T[c].astype("float32")
    return T
def islem(P, U):
    R = []
    for r in U.itertuples():
        d = P[r.coin]; j = int(r.sat) + 1; o, h, l, c = (d[s].values[j:j + 6] for s in "ohlc"); g = o[0]; net = c[-1] / g - 1
        for i in range(6):
            if l[i] <= .94 * g: net = min(.94, o[i] / g) - 1 if i else -.06; break
            if h[i] >= 1.12 * g: net = .12; break
        R.append(net - 2 * M)
    return np.array(R)
def main():
    kontrol(H, S["surum"]); t0 = time.time()
    if HT.SAHTE:
        P = HT.sahte(); r = np.random.default_rng(5)
        for v in P.values(): v["qv"] *= 30; v["n"] = 100. + r.integers(0, 50, len(v)); v["tbq"] = v.qv * r.uniform(.3, .7, len(v)); e = 3.0; z = np.log(v.c / v.c.iloc[0]) * (e - 1); [v.__setitem__(s, v[s] * np.exp(z)) for s in "ohlc"]
    else:
        from gil.veri import panel
        P = panel(); P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}
    P = {k: v[~v.index.duplicated()].asfreq("h").astype("float64") for k, v in P.items()}
    for v in P.values():
        v["c"] = v.c.ffill()
        for s in "ohl": v[s] = v[s].fillna(v.c)
        for s in ("qv", "n", "tbq"): v[s] = v[s].fillna(0)
    T = tablo(P); F = list(AD); print(f"{len(T):,} an, {int(T.y.sum()):,} patlama (%{100*T.y.mean():.2f}) · {time.time()-t0:.0f} sn", flush=True)
    import lightgbm as lgb
    e, g, s = T.t < "2025-11-30", T.t.between("2025-12-01", "2026-05-31"), T.t.between("2026-06-01", "2026-11-30"); m = lgb.train(dict(objective="binary", learning_rate=.05, num_leaves=31, min_data_in_leaf=500, bagging_fraction=.7, bagging_freq=1, feature_fraction=.6, lambda_l2=10, seed=7, num_threads=4, verbose=-1), lgb.Dataset(T.loc[e, F], T.y[e].astype(int)), num_boost_round=300)
    def auc(y, p): r = pd.Series(p).rank().values; y = y.astype(bool).values; n1 = y.sum(); return (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(y) - n1))
    L = ["# Ani patlamalardan önceki saatlerde ipucu araması", "", f"Spec `{H}` · {T.coin.nunique()} coin · {len(T):,} an · {int(T.y.sum()):,} patlama (6 saatte +%12; anların %{100*T.y.mean():.2f}'i)", "", "| Dönem | AUC | Taban | İlk 3 yakalama | İşlem | Kazanan | Net/işlem | Evren ort. | Aylık t |", "|" + "---|" * 9]; ok = []
    for ad, w in (("geliştirme", g), ("saklı", s)):
        E = T[w].copy(); E["p"] = m.predict(E[F]); U = E.sort_values("p", ascending=False, kind="stable").groupby("t").head(3); U = U.assign(net=islem(P, U)); C = E.sample(min(20000, len(E)), random_state=1); kn = islem(P, C).mean(); ay = U.groupby(U.t.dt.strftime("%Y-%m")).net.mean(); t = ay.mean() / (ay.std(ddof=1) / len(ay) ** .5); ok.append(U.net.mean() > 0 and (ad == "saklı" or t >= 2))
        L.append(f"| {ad} | {auc(E.y, E.p.values):.3f} | %{100*E.y.mean():.2f} | %{100*U.y.mean():.1f} | {len(U)} | %{100*(U.net>0).mean():.0f} | %{100*U.net.mean():+.2f} | %{100*kn:+.2f} | {t:.1f} |")
        if ad == "saklı":
            q = U.assign(d=pd.qcut(U.p.rank(method="first"), 5, labels=False)); L += ["", "Puan yükseldikçe (saklı dönem, ilk 3 içinde beşte birlik dilimler): " + " · ".join(f"yakalama %{100*x.y.mean():.0f}, net %{100*x.net.mean():+.2f}" for _, x in q.groupby("d"))]
    R = T[F + ["t", "y"]].copy(); D = [f for f in F if f not in ("saat", "gun", "btc6", "btc24", "gen")]; rk = R.groupby("t")[D].rank(pct=True); f = (rk[R.y == 1].median()).sub(.5).sort_values(key=abs, ascending=False)
    L += ["", "## İzler: patlayacak coin, aynı anda diğer coinlere göre nerede duruyordu? (0,50 = sıradan)", ""] + [f"- {AD[i]}: {x+.5:.2f}" for i, x in f.items()]
    for sessiz, W in (("Sessizlikten gelen patlamalar (son 24 saatte hiç %3'lük saatlik mum yok)", R.ses >= 24),):
        k = rk[W & (R.y == 1)].median().sub(rk[W & (R.y == 0)].median()).sort_values(key=abs, ascending=False); L += ["", f"## {sessiz}: {int((W & (R.y==1)).sum())} patlama / {int(W.sum()):,} an (%{100*R.y[W].mean():.2f})", ""] + [f"- {AD[i]}: fark {x:+.2f}" for i, x in k.head(8).items()]
    hs = T.groupby("saat").y.mean() * 100; gs = T.groupby("gun").y.mean() * 100; L += ["", "## Saat ve gün", "", "Karar saatine göre (TR), sonraki 6 saatte patlama: " + " · ".join(f"{int(i):02d}:00 %{x:.2f}" for i, x in hs.items()), "Güne göre: " + " · ".join(f"{a} %{gs.get(i, np.nan):.2f}" for i, a in enumerate(("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz"))), "", "## Modelin en çok kullandığı", ""] + [f"- {AD[i]}: %{100*x:.0f}" for i, x in (pd.Series(m.feature_importance("gain"), F) / m.feature_importance("gain").sum()).sort_values(ascending=False).head(10).items()] + ["", f"## Karar: {'GEÇTİ' if all(ok) else 'geçmedi'}", "", f"{time.time()-t0:.0f} sn"]
    print("\n".join(L))
    if not HT.SAHTE: open(f"{HT.OUT}/hacim_ipucu_rapor.md", "w").write("\n".join(L)); m.save_model(f"{HT.OUT}/hacim_ipucu_model.txt")
if __name__ == "__main__": main()
