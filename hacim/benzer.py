# BENZERLIK-v1: python -m hacim.benzer   (KDL_SAHTE=1 → öz test)
import json, time, hashlib, numpy as np, pandas as pd
import anlik as A, hacim.test as HT
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_benzer.json", "rb").read(); S = json.loads(HAM); H = hashlib.sha256(HAM).hexdigest()[:12]; M = 0.003
AD = dict(g1="son 24 saat getirisi", g3="son 3 gün getirisi", g7="son 7 gün getirisi", g30="son 30 gün getirisi", oyn="günlük oynaklık (14g)", dar="oynaklık daralması (3g/30g)", h1="hacim artışı (1g/20g)", h3="hacim artışı (3g/20g)", hbir="fiyat yatayken hacim birikimi", tb1="alıcı payı (1g)", tb3="alıcı payı farkı (3g-30g)", n3="işlem sayısı artışı (3g/30g)", tepe30="30 günlük tepeye uzaklık", dip30="30 günlük dipten yükseklik", tepe90="90 günlük tepeye uzaklık", e20="EMA20'ye uzaklık", e50="EMA50'ye uzaklık", rs7="BTC'ye göre güç (7g)", fit="son günün üst fitili", yas="kaç gündür listede", lq="işlem hacmi (log)", pat="son 90 günde %20'lik sıçrama sayısı", songun="son sıçramadan beri gün", btc7="BTC 7 günlük getirisi", btct="BTC trendi", gen="piyasada yükselen payı")
def tablo(P, canli=False):
    T = []; b = P["BTC"].c.resample("1D").last(); bt = (b > A.ema(b, 50)).astype(float)
    for k, v in P.items():
        if k == "BTC": continue
        D = v.resample("1D").agg({"o": "first", "h": "max", "l": "min", "c": "last", "qv": "sum", "n": "sum", "tbq": "sum"}); 
        if len(D) < 65: continue
        c, h, l, q = D.c, D.h, D.l, D.qv; r = c.pct_change(); X = pd.DataFrame(index=D.index)
        X["g1"], X["g3"], X["g7"], X["g30"] = r, c.pct_change(3), c.pct_change(7), c.pct_change(30); rg = (h - l) / c
        X["oyn"] = rg.rolling(14).mean(); X["dar"] = rg.rolling(3).mean() / rg.rolling(30).mean(); X["h1"] = q / q.rolling(20).mean(); X["h3"] = q.rolling(3).mean() / q.rolling(20).mean(); X["hbir"] = X.h3 / (1 + 20 * X.g3.abs())
        tb = D.tbq / q.replace(0, np.nan); X["tb1"] = tb; X["tb3"] = tb.rolling(3).mean() - tb.rolling(30).mean(); X["n3"] = D.n.rolling(3).mean() / D.n.rolling(30).mean()
        X["tepe30"] = c / h.rolling(30).max() - 1; X["dip30"] = c / l.rolling(30).min() - 1; X["tepe90"] = c / h.rolling(90, min_periods=60).max() - 1; X["e20"] = c / A.ema(c, 20) - 1; X["e50"] = c / A.ema(c, 50) - 1
        X["rs7"] = X.g7 - b.pct_change(7).reindex(X.index); X["fit"] = (h - np.maximum(D.o, c)) / (h - l).replace(0, np.nan); X["yas"] = np.arange(len(D)); X["lq"] = np.log10(q.clip(lower=1))
        s = (h / c.shift(1) - 1 >= .20).astype(float); X["pat"] = s.rolling(90, min_periods=60).sum(); say = np.arange(len(D)); X["songun"] = np.minimum(say - pd.Series(np.where(s > 0, say, np.nan), index=D.index).ffill().fillna(-90).values, 90)
        X["btc7"] = b.pct_change(7).reindex(X.index); X["btct"] = bt.reindex(X.index); X["qv"] = q
        o1, h1, l1, c1, ix = v.o.values, v.h.values, v.l.values, v.c.values, v.index; pos = ix.searchsorted(X.index + pd.Timedelta(days=1)); y, net = np.full(len(X), np.nan), np.full(len(X), np.nan)
        for i, j in enumerate(pos):
            if j + 72 > len(c1) or i < 60: continue
            g = o1[j]; hh, ll = h1[j:j + 72], l1[j:j + 72]; y[i] = hh.max() >= 1.2 * g; st = np.argmax(ll <= .92 * g) if (ll <= .92 * g).any() else 999; tp = np.argmax(hh >= 1.2 * g) if y[i] else 999
            net[i] = (min(.92, o1[j + st] / g) - 1 if st <= tp and st < 999 else (.20 if tp < 999 else c1[j + 71] / g - 1)) - 2 * M
        X["y"], X["net"] = y, net; X["coin"] = k; X["t"] = X.index + pd.Timedelta(days=1); T.append(X.iloc[60:])
    T = pd.concat(T, ignore_index=True); T["gen"] = T.groupby("t").g7.transform(lambda z: (z > 0).mean())
    return T[(T.qv >= 1e6) & (T.g1 < .05) & (T.g7 < .10) & (T.y.notna() | canli)].reset_index(drop=True)
def main():
    kontrol(H, S["surum"])
    t0 = time.time()
    if HT.SAHTE:
        P = HT.sahte()
        for v in P.values(): v["qv"] *= 30; v["n"] = 100.0; v["tbq"] = v.qv * .5
    else:
        from gil.veri import panel
        P = panel(); P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}
    P = {k: v[~v.index.duplicated()].asfreq("h").astype(float) for k, v in P.items()}
    for v in P.values():
        v["c"] = v.c.ffill()
        for s in "ohl": v[s] = v[s].fillna(v.c)
        for s in ("qv", "n", "tbq"): v[s] = v[s].fillna(0)
    T = tablo(P); F = list(AD); T["ay"] = T.t.dt.strftime("%Y-%m"); Z = T.groupby("t")[F].rank(pct=True).fillna(.5); SAB = ["btc7", "btct", "gen"]; print(f"{len(T):,} satır, taban %{100*T.y.mean():.1f}", flush=True)
    import lightgbm as lgb
    aylar = [a for a in sorted(T.ay.unique()) if a >= S["donem"]["gelistirme"][0]]; T["ML"] = np.nan; T["KOMSU"] = np.nan; imp = np.zeros(len(F)); RNG = np.random.default_rng(1)
    KF = [f for f in F if f not in SAB]
    for a in aylar:
        te = T.ay == a; tr = T.t < pd.Timestamp(a + "-01") - pd.Timedelta(days=3)
        if tr.sum() < 1000 or T.y[tr].sum() < 20: continue
        X = pd.concat([Z[KF], T[SAB]], axis=1); m = lgb.train(dict(objective="binary", learning_rate=.03, num_leaves=15, min_data_in_leaf=200, bagging_fraction=.7, bagging_freq=1, feature_fraction=.6, lambda_l2=10, seed=7, num_threads=4, verbose=-1), lgb.Dataset(X[tr], T.y[tr].astype(int)), num_boost_round=250)
        T.loc[te, "ML"] = m.predict(X[te]); imp += pd.Series(m.feature_importance("gain"), index=KF + SAB).reindex(F).values
        ip = np.flatnonzero(tr); ip = RNG.choice(ip, min(40000, len(ip)), replace=False); B = Z[KF].values[ip].astype("float32"); yb = T.y.values[ip]; U = Z[KF].values[te.values].astype("float32"); s = []
        for i in range(0, len(U), 200):
            d = (U[i:i + 200] ** 2).sum(1)[:, None] - 2 * U[i:i + 200] @ B.T + (B ** 2).sum(1); s.append(yb[np.argpartition(d, min(200, d.shape[1] - 1), axis=1)[:, :200]].mean(1))
        T.loc[te, "KOMSU"] = np.concatenate(s)
    T = T[T.ML.notna()]; L = ["# Yükselmeden önce benzerlik testi", "", f"Spec `{H}` · {T.coin.nunique()} coin · {len(T):,} coin-gün · {time.time()-t0:.0f} sn", "", "| Seçim | Dönem | İşlem | %20 yakalama | Taban | Kazanan | Net/işlem | Medyan | Kontrol | t net | t fark | Artı ay |", "|" + "---|" * 12]; K = []
    tt = lambda s: s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 2 else np.nan
    for k in ("ML", "KOMSU"):
        z = {}
        for dn, (a0, a1) in S["donem"].items():
            E = T[T.ay.between(a0, a1)]; Q = E.sort_values(k, ascending=False, kind="stable").groupby("t").head(5); ko = E.groupby("t").net.mean(); g = Q.groupby("t").net.mean(); ay = pd.DataFrame(dict(n=g, f=g - ko)); ay = ay.groupby(ay.index.strftime("%Y-%m")).mean()
            z[dn] = dict(net=Q.net.mean(), tn=tt(ay.n), tf=tt(ay.f), f=ay.f.mean()); L.append(f"| {k} | {dn} | {len(Q)} | %{100*Q.y.mean():.1f} | %{100*E.y.mean():.1f} | %{100*(Q.net>0).mean():.0f} | %{100*Q.net.mean():+.2f} | %{100*Q.net.median():+.2f} | %{100*ko.mean():+.2f} | {tt(ay.n):.1f} | {tt(ay.f):.1f} | %{100*(ay.n>0).mean():.0f} ({len(ay)}) |")
        g, s = z["gelistirme"], z["sakli"]; o1 = g["net"] > 0 and g["tn"] >= 2 and g["tf"] >= 2.3; o2 = s["net"] > 0 and s["f"] > 0; K.append(f"- {k}: geliştirme {'✅' if o1 else '❌'} · saklı {'✅' if o2 else '❌'} → {'GEÇTİ' if o1 and o2 else 'geçmedi'}")
    G = T[T.ay <= S["donem"]["gelistirme"][1]]; R = G.groupby("t")[F].rank(pct=True); f = (R[G.y == 1].mean() - R[G.y == 0].mean()).drop(SAB).sort_values(key=abs, ascending=False)
    L += ["", "## Patlayanların önceki ortak özellikleri (aynı gündeki diğer coinlere göre sıra farkı, geliştirme)", ""] + [f"- {AD[i]}: {'daha yüksek' if x > 0 else 'daha düşük'} ({100*x:+.0f} puan)" for i, x in f.head(10).items()]
    L += ["", "## ML'in en çok kullandığı", ""] + [f"- {AD[i]}: %{100*x:.0f}" for i, x in (pd.Series(imp, F) / max(imp.sum(), 1)).sort_values(ascending=False).head(8).items()] + ["", "## Karar", ""] + K
    print("\n".join(L))
    if not HT.SAHTE: open(f"{HT.OUT}/hacim_benzer_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
