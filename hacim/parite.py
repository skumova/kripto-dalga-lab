# PARITE-IZ-v1: python -m hacim.parite   (KDL_SAHTE=1 → öz test)
import json, time, hashlib, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.ipucu as IP
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_parite.json", "rb").read(); H = hashlib.sha256(HAM).hexdigest()[:12]; Q = ["TRY", "USDC", "BTC", "FDUSD"]
AD = {**{f"{a}_{q}": f"{q} paritesi {n}" for q in Q for a, n in dict(v1="hacim 1s", v3="hacim 3s", v24="hacim 24s", a3="alıcı payı 3s", pr="fiyat farkı").items()}, "pay": "diğer paritelerin hacim payı 3s", "payd": "diğer paritelerin pay artışı (3s-7g)", "gen": "canlanan parite sayısı", "one": "diğer pariteler USDT'den önde mi (3s)"}
def the():
    L = ["# THE, 27.12 19:10: hangi paritede ne zaman başladı?", ""]; bas = int(pd.Timestamp("2026-12-27 15:00").timestamp() * 1000)
    for coin in ("THE",):
        S = [x["symbol"] for x in A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"] if x["baseAsset"] == coin and x["status"] == "TRADING"]; L += [f"{coin} pariteleri: {', '.join(S)}", ""]; T = {}
        for s in S:
            k = A.get("klines", {"symbol": s, "interval": "1m", "startTime": bas, "limit": 120}) or []; T[s] = pd.DataFrame([[pd.to_datetime(int(x[0]), unit="ms") + pd.Timedelta(hours=3), float(x[4]), float(x[7]), int(x[8]), float(x[10])] for x in k], columns=["t", "c", "qv", "n", "tb"]).set_index("t")
        L += ["| Dakika (TR) |" + "|".join(f" {s} işlem / hacim / fiyat " for s in S) + "|", "|" + "---|" * (len(S) + 1)]
        for t in pd.date_range("2026-12-27 18:50", "2026-12-27 19:25", freq="min"): L.append(f"| {t:%H:%M} |" + "|".join(f" {int(T[s].n.get(t,0))} / {T[s].qv.get(t,0):,.6g} / {T[s].c.get(t,float('nan')):.6g} " for s in S) + "|")
    open(f"{HT.OUT}/hacim_parite_the.md", "w").write("\n".join(L)); print("\n".join(L), flush=True)
def temiz(P):
    P = {k: v[~v.index.duplicated()].asfreq("h").astype("float64") for k, v in P.items()}
    for v in P.values():
        v["c"] = v.c.ffill()
        for s in "ohl": v[s] = v[s].fillna(v.c)
        for s in ("qv", "n", "tbq"): v[s] = v[s].fillna(0)
    return P
def auc(y, p): r = pd.Series(p).rank().values; y = np.asarray(y).astype(bool); n1 = y.sum(); return (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(y) - n1))
def main():
    kontrol(H, "PARITE-IZ-v1"); t0 = time.time(); import lightgbm as lgb
    if HT.SAHTE:
        P = HT.sahte(); r = np.random.default_rng(5)
        for v in P.values(): v["qv"] *= 30; v["n"] = 100. + r.integers(0, 50, len(v)); v["tbq"] = v.qv * r.uniform(.3, .7, len(v)); z = np.log(v.c / v.c.iloc[0]) * 2; [v.__setitem__(s, v[s] * np.exp(z)) for s in "ohlc"]
        D = {(k, q): v.assign(qv=v.qv * r.uniform(0, .5, len(v))) for k, v in P.items() for q in Q if r.random() < .6 and k != "BTC"}; kur = {"TRY": pd.Series(1., P["BTC"].index), "BTC": pd.Series(1., P["BTC"].index)}
    else:
        the(); from gil.veri import panel, sembol
        from lab.veri import s3_liste
        P = panel(); P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}; on, _ = s3_liste("data/spot/monthly/klines/"); hep = {p.split("/")[-2] for p in on}; is_ = [(k, q) for k in P for q in Q if k + q in hep and k != q]
        def f(a):
            try: d = sembol(a[0] + a[1]); return a, d.set_index("t") if d is not None and len(d) > 720 else None
            except Exception: return a, None
        with ThreadPoolExecutor(24) as ex: D = {a: d for a, d in ex.map(f, is_) if d is not None}
        ut = sembol("USDTTRY").set_index("t").c.astype(float); kur = {"TRY": 1 / ut, "BTC": P["BTC"].c.astype(float)}; print(f"{len(D)} ek parite ({', '.join(q+' '+str(sum(a[1]==q for a in D)) for q in Q)}) · {time.time()-t0:.0f} sn", flush=True)
    P, D = temiz(P), temiz(D); T = IP.tablo(P); X = []
    for k in T.coin.unique():
        d = P[k]; Z = pd.DataFrame(index=d.index); u3, u168 = d.qv.rolling(3).sum(), d.qv.rolling(168).sum(); dt3 = pd.Series(0., d.index); dt168 = dt3.copy(); gen = dt3.copy(); var = False
        for q in Q:
            e = D.get((k, q))
            if e is None: continue
            var = True; e = e.reindex(d.index); kr = kur[q].reindex(d.index).ffill() if q in kur else 1.; v = e.qv; m7 = v.rolling(168).mean().replace(0, np.nan)
            for a, w in (("v1", 1), ("v3", 3), ("v24", 24)): Z[f"{a}_{q}"] = v.rolling(w).mean() / m7
            Z[f"a3_{q}"] = e.tbq.rolling(3).sum() / v.rolling(3).sum().replace(0, np.nan); Z[f"pr_{q}"] = (e.c * kr / d.c - 1).where(v > 0).clip(-.1, .1); us = (v * kr).fillna(0); dt3 += us.rolling(3).sum().fillna(0); dt168 += us.rolling(168).sum().fillna(0); gen += (Z[f"v3_{q}"] >= 3).astype(float)
        if not var: continue
        Z["pay"] = dt3 / (dt3 + u3).replace(0, np.nan); Z["payd"] = Z.pay - dt168 / (dt168 + u168).replace(0, np.nan); Z["gen"] = gen; Z["one"] = (dt3 / dt168.replace(0, np.nan)) / (u3 / u168.replace(0, np.nan)).replace(0, np.nan); Z["coin"] = k; Z["t"] = Z.index + pd.Timedelta(hours=1); X.append(Z[Z.t.dt.hour % 4 == 0])
    X = pd.concat(X, ignore_index=True)
    for a in AD:
        if a not in X: X[a] = np.nan
        X[a] = X[a].astype("float32")
    F0 = list(IP.AD); X = X.rename(columns={a: "p_" + a for a in AD}); F2 = ["p_" + a for a in AD]; T = T.merge(X, on=["t", "coin"], how="inner"); F1 = F0 + F2; print(f"{len(T):,} an · {T.coin.nunique()} coin · {time.time()-t0:.0f} sn", flush=True)
    e, g, s = T.t < "2025-11-30", T.t.between("2025-12-01", "2026-05-31"), T.t.between("2026-06-01", "2026-11-30"); par = dict(objective="binary", learning_rate=.05, num_leaves=31, min_data_in_leaf=500, bagging_fraction=.7, bagging_freq=1, feature_fraction=.6, lambda_l2=10, seed=7, num_threads=4, verbose=-1)
    for ad, F in (("p0", F0), ("p1", F1)): T[ad] = lgb.train(par, lgb.Dataset(T.loc[e, F], T.y[e].astype(int)), num_boost_round=300).predict(T[F])
    L = ["# Ayak izi diğer paritelerde mi?", "", f"Spec `{H}` · {T.coin.nunique()} coin · {len(D)} ek parite · {len(T):,} an", "", "| Sınav | Dönem | Taban | USDT ile yakalama | + diğer pariteler | AUC USDT | AUC + |", "|" + "---|" * 7]
    for sn, w in (("Fırtına (hepsi)", T.t.notna()), ("Sessizlikten çıkan", T.ses >= 24)):
        for ad, d in (("geliştirme", g), ("saklı", s)):
            E = T[w & d]; y = [100 * E.sort_values(p, ascending=False, kind="stable").groupby("t").head(3).y.mean() for p in ("p0", "p1")]; L.append(f"| {sn} | {ad} | %{100*E.y.mean():.2f} | %{y[0]:.1f} | %{y[1]:.1f} | {auc(E.y,E.p0):.3f} | {auc(E.y,E.p1):.3f} |")
    U = T[g | s].sort_values("p0", ascending=False, kind="stable").groupby("t").head(6).reset_index(drop=True); U["net"] = IP.islem(P, U); FY = F2 + ["r1", "r6", "r24", "p0"]; a, b = U.t < "2026-05-31", U.t >= "2026-06-01"; m = lgb.train(dict(objective="regression", learning_rate=.02, num_leaves=8, min_data_in_leaf=150, bagging_fraction=.7, bagging_freq=1, feature_fraction=.6, lambda_l2=20, seed=7, num_threads=4, verbose=-1), lgb.Dataset(U.loc[a, FY], U.net[a].clip(-.1, .15)), num_boost_round=150); E = U[b].copy(); E["th"] = m.predict(E[FY]); E["dl"] = pd.qcut(E.th.rank(method="first"), 5, labels=False); K = E[E.dl == 4]; ay = K.groupby(K.t.dt.strftime("%Y-%m")).net.mean(); t = ay.mean() / (ay.std(ddof=1) / len(ay) ** .5)
    L += ["", "## Yön sınavı (saklı 2026-06..11, fırtına listesindeki ilk 6)", "", "| Dilim | İşlem | +%12 yapan | Kazanan | Net/işlem |", "|---|---|---|---|---|"] + [f"| {k+1} | {len(x)} | %{100*x.y.mean():.0f} | %{100*(x.net>0).mean():.0f} | %{100*x.net.mean():+.2f} |" for k, x in E.groupby("dl")] + ["", f"Tümü net %{100*E.net.mean():+.2f} · sıra korelasyonu {E.th.corr(E.net, method='spearman'):+.3f} · en iyi dilim aylık t {t:.1f}, artı ay {(ay>0).sum()}/{len(ay)}", "", "## Tek tek izler", "", "| İz | Patlamadan önceki yeri (0,50 sıradan) | Sessizlikte | Yön: eğitim | Yön: saklı |", "|---|---|---|---|---|"]
    rk = T.groupby("t")[F2].rank(pct=True); se = T.ses >= 24; rs = T[se].groupby("t")[F2].rank(pct=True); R = pd.DataFrame({f: (rk.loc[T.y == 1, f].mean(), rs.loc[T.y[se] == 1, f].mean(), U.loc[a, f].corr(U.net[a], method="spearman"), U.loc[b, f].corr(U.net[b], method="spearman")) for f in F2}).T; L += [f"| {AD[f[2:]]} | {r[0]:.2f} | {r[1]:.2f} | {r[2]:+.3f} | {r[3]:+.3f} |" for f, r in R.sort_values(1, key=lambda x: (x - .5).abs(), ascending=False).iterrows()]
    L += ["", f"## Karar (yön): {'GEÇTİ' if K.net.mean() > 0 and t >= 2 else 'geçmedi'}", "", f"{time.time()-t0:.0f} sn"]; print("\n".join(L))
    if not HT.SAHTE: open(f"{HT.OUT}/hacim_parite_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
