# Canlı benzerlik taraması: patlama öncesi ortak izleri taşıyan, HENÜZ yükselmemiş coinler. python -m hacim.izleme
# BENZERLIK-v1 modeli (tüm geçmişle) → son günlük kapanış. İzleme listesidir; alım kuralı testleri (v1–v3) geçmedi.
import os, time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.benzer as B
MOD = f"{HT.OUT}/hacim_izleme_model.txt"; SAB = ["btc7", "btct", "gen"]; KF = [f for f in B.AD if f not in SAB]
def X_(T): return pd.concat([T.groupby("t")[KF].rank(pct=True).fillna(.5), T[SAB]], axis=1)
def egit():
    import lightgbm as lgb
    from gil.veri import panel
    P = panel(); P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}; P = {k: v[~v.index.duplicated()].asfreq("h").astype(float) for k, v in P.items()}
    for v in P.values():
        v["c"] = v.c.ffill()
        for s in "ohl": v[s] = v[s].fillna(v.c)
        for s in ("qv", "n", "tbq"): v[s] = v[s].fillna(0)
    T = B.tablo(P); m = lgb.train(dict(objective="binary", learning_rate=.03, num_leaves=15, min_data_in_leaf=200, bagging_fraction=.7, bagging_freq=1, feature_fraction=.6, lambda_l2=10, seed=7, num_threads=4, verbose=-1), lgb.Dataset(X_(T), T.y.astype(int)), num_boost_round=250); m.save_model(MOD)
def gunluk(s):
    k = A.get("klines", {"symbol": s, "interval": "1d", "limit": 1000})
    if not k: return None
    d = pd.DataFrame([[int(x[0]), *map(float, (x[1], x[2], x[3], x[4], x[7], x[8], x[10])), int(x[6])] for x in k], columns=["t", "o", "h", "l", "c", "qv", "n", "tbq", "ct"]); d = d[d.ct <= time.time() * 1000]; d.index = pd.to_datetime(d.t, unit="ms"); return s[:-4], d.drop(columns=["t", "ct"]).astype(float)
def main():
    import lightgbm as lgb
    if not os.path.exists(MOD): egit()
    m = lgb.Booster(model_file=MOD)
    ac = [x["symbol"] for x in A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"] if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]
    with ThreadPoolExecutor(8) as ex: P = dict(r for r in ex.map(gunluk, ac) if r and len(r[1]))
    P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}
    T = B.tablo({k: v.iloc[-1000:] for k, v in P.items()}, canli=True); T = T[T.t == T.t.max()].reset_index(drop=True); T["puan"] = m.predict(X_(T)); T["fiyat"] = [P[c].c.iloc[-1] for c in T.coin]; T["midas"] = T.coin.isin(HT.MIDAS)
    T = T.sort_values("puan", ascending=False).reset_index(drop=True); g = T.t.iloc[0]; f = lambda x: f"{x:.5g}"
    L = [f"# Benzerlik izleme listesi — {g:%d.%m.%Y} kapanışı", "", f"{len(P)} coin tarandı, henüz yükselmemiş {len(T)} coin puanlandı (ortanca puan %{100*T.puan.median():.1f}).", "", "| Sıra | Coin | Midas | Fiyat | Puan | Günlük oynama | 90 günde sıçrama | Son sıçrama | 30g tepeye | 30g dipten | 7g | Hacim M$ | Hacim artışı |", "|" + "---|" * 13]
    for i, r in T.head(25).iterrows(): L.append(f"| {i+1} | {r.coin} | {'✅' if r.midas else '—'} | {f(r.fiyat)} | %{100*r.puan:.0f} | %{100*r.oyn:.1f} | {int(r.pat)} | {int(r.songun)} gün | %{100*r.tepe30:.0f} | %{100*r.dip30:+.0f} | %{100*r.g7:+.1f} | {r.qv/1e6:.1f} | ×{r.h3:.1f} |")
    L += ["", "<sub>Bilgi listesidir. Yatırım tavsiyesi değildir.</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_izleme_rapor.md", "w").write("\n".join(L))
    yol = f"{HT.OUT}/hacim_izleme_gunluk.csv"; Y = T.head(25)[["t", "coin", "midas", "fiyat", "puan"]].copy(); Y["t"] = Y.t.astype(str); E = pd.read_csv(yol) if os.path.exists(yol) else pd.DataFrame(columns=Y.columns); pd.concat([E[E.t.astype(str) != Y.t.iloc[0]], Y]).to_csv(yol, index=False)
if __name__ == "__main__": main()
