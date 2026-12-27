# VADELI-YON-v1: python -m hacim.vadeli
import io, os, json, time, zipfile, hashlib, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import hacim.test as HT, hacim.ipucu as IP
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_vadeli.json", "rb").read(); S = json.loads(HAM); H = hashlib.sha256(HAM).hexdigest()[:12]
AD = dict(oi1="açık pozisyon değişimi 1s", oi4="açık pozisyon değişimi 4s", oi24="açık pozisyon değişimi 24s", uy4="fiyat çıkarken pozisyon artışı (4s)", oih="açık pozisyon / günlük hacim", bp="büyük hesapların long ağırlığı", bp4="büyük hesap long değişimi 4s", bp24="büyük hesap long değişimi 24s", kl="kalabalığın long ağırlığı", kl4="kalabalık long değişimi 4s", kl24="kalabalık long değişimi 24s", fark="büyük hesap - kalabalık farkı", tk1="vadelide agresif alıcı 1s", tk4="vadelide agresif alıcı 4s", r1="spot getiri 1s", r6="spot getiri 6s", r24="spot getiri 24s", p="ipucu puanı")
SES = requests.Session(); SES.mount("https://", requests.adapters.HTTPAdapter(pool_connections=48, pool_maxsize=48))
def indir(a):
    s, g = a
    for i in range(3):
        try:
            r = SES.get(f"https://data.binance.vision/data/futures/um/daily/metrics/{s}/{s}-metrics-{g}.zip", timeout=30)
            if r.status_code == 404: return a, None
            if r.status_code == 200:
                z = zipfile.ZipFile(io.BytesIO(r.content)); d = pd.read_csv(z.open(z.namelist()[0])); d["t"] = pd.to_datetime(d.create_time); return a, d.drop(columns=["create_time", "symbol"]).apply(lambda c: c if c.name == "t" else pd.to_numeric(c, errors="coerce"))
        except Exception: time.sleep(1 + i)
    return a, None
def main():
    kontrol(H, S["surum"]); t0 = time.time(); import lightgbm as lgb
    from gil.veri import panel
    P = panel(); P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}; P = {k: v[~v.index.duplicated()].asfreq("h").astype("float64") for k, v in P.items()}
    for v in P.values():
        v["c"] = v.c.ffill()
        for s in "ohl": v[s] = v[s].fillna(v.c)
        for s in ("qv", "n", "tbq"): v[s] = v[s].fillna(0)
    T = IP.tablo(P); T = T[T.t.between("2025-12-01", "2026-11-30")].copy(); T["p"] = lgb.Booster(model_file=f"{HT.OUT}/hacim_ipucu_model.txt").predict(T[list(IP.AD)]); U = T.sort_values("p", ascending=False, kind="stable").groupby("t").head(6).reset_index(drop=True); U["net"] = IP.islem(P, U); print(f"{len(U):,} sinyal · {U.coin.nunique()} coin · {time.time()-t0:.0f} sn", flush=True)
    ek = {}
    for c in U.coin.unique():
        g = U.t[U.coin == c].iloc[0].strftime("%Y-%m-%d")
        for s in (c + "USDT", "1000" + c + "USDT"):
            if indir((s, g))[1] is not None: ek[c] = s; break
        else:
            g2 = U.t[U.coin == c].iloc[-1].strftime("%Y-%m-%d")
            if indir((c + "USDT", g2))[1] is not None: ek[c] = c + "USDT"
    is_ = {(ek[r.coin], (r.t - pd.Timedelta(days=k)).strftime("%Y-%m-%d")) for r in U.itertuples() if r.coin in ek for k in (0, 1)}; print(f"vadelisi olan {len(ek)} coin · {len(is_):,} dosya", flush=True)
    with ThreadPoolExecutor(40) as ex: D = {a: d for a, d in ex.map(indir, is_) if d is not None}
    print(f"indirilen {len(D):,} · {time.time()-t0:.0f} sn", flush=True); R = []
    for r in U.itertuples():
        if r.coin not in ek: continue
        d = [D.get((ek[r.coin], (r.t - pd.Timedelta(days=k)).strftime("%Y-%m-%d"))) for k in (1, 0)]; d = [x for x in d if x is not None]
        if not d: continue
        d = pd.concat(d).sort_values("t"); d = d[d.t <= r.t - pd.Timedelta(minutes=5)]
        if len(d) < 200 or (r.t - d.t.iloc[-1]) > pd.Timedelta(minutes=40): continue
        x = d.set_index("t"); g = lambda c, h: x[c].asof(r.t - pd.Timedelta(hours=h)) if h else x[c].iloc[-1]; oi, bp, kl, tk = "sum_open_interest", "sum_toptrader_long_short_ratio", "count_long_short_ratio", x["sum_taker_long_short_vol_ratio"]; lo = lambda c, h: np.log(max(g(c, h), 1e-9)); z = dict(oi1=lo(oi, 0) - lo(oi, 1), oi4=lo(oi, 0) - lo(oi, 4), oi24=lo(oi, 0) - lo(oi, 23), oih=np.log(max(g("sum_open_interest_value", 0), 1) / max(r.q24, 1)), bp=lo(bp, 0), bp4=lo(bp, 0) - lo(bp, 4), bp24=lo(bp, 0) - lo(bp, 23), kl=lo(kl, 0), kl4=lo(kl, 0) - lo(kl, 4), kl24=lo(kl, 0) - lo(kl, 23), tk1=tk.iloc[-12:].mean(), tk4=tk.iloc[-48:].mean()); z["fark"] = z["bp"] - z["kl"]; z["uy4"] = z["oi4"] * np.sign(r.r3); R.append(dict(t=r.t, coin=r.coin, net=r.net, r1=r.r1, r6=r.r6, r24=r.r24, p=r.p, y=r.y, **z))
    R = pd.DataFrame(R).replace([np.inf, -np.inf], np.nan); F = list(AD); e, s = R.t < "2026-05-31", R.t >= "2026-06-01"; m = lgb.train(dict(objective="regression", learning_rate=.02, num_leaves=8, min_data_in_leaf=150, bagging_fraction=.7, bagging_freq=1, feature_fraction=.6, lambda_l2=20, seed=7, num_threads=4, verbose=-1), lgb.Dataset(R.loc[e, F], R.net[e].clip(-.1, .15)), num_boost_round=150); R["th"] = m.predict(R[F]); E = R[s].copy(); es = R.th[e].quantile(.8); ic = E.th.corr(E.net, method="spearman"); E["dl"] = pd.qcut(E.th.rank(method="first"), 5, labels=False); Q = E[E.dl == 4]; ay = Q.groupby(Q.t.dt.strftime("%Y-%m")).net.mean(); t = ay.mean() / (ay.std(ddof=1) / len(ay) ** .5)
    L = ["# Vadeli pozisyonlar yönü söylüyor mu?", "", f"Spec `{H}` · {len(R):,} 'fırtına' sinyali ({R.coin.nunique()} coin) · eğitim {int(e.sum()):,} · saklı sınav {int(s.sum()):,}", "", "## Saklı sınav (2026-06..11), tahmine göre beşte birlik dilimler", "", "| Dilim | İşlem | +%12 yapan | Kazanan | Net/işlem |", "|---|---|---|---|---|"] + [f"| {'en kötü' if k == 0 else 'en iyi' if k == 4 else k+1} | {len(g)} | %{100*g.y.mean():.0f} | %{100*(g.net>0).mean():.0f} | %{100*g.net.mean():+.2f} |" for k, g in E.groupby("dl")] + ["", f"Tümü: net %{100*E.net.mean():+.2f} · sıra korelasyonu {ic:+.3f} · en iyi dilim aylık t {t:.1f}, artı ay {(ay>0).sum()}/{len(ay)}", "", "## Tek tek izler (sıra korelasyonu: eğitim / saklı; + = yükselince sonuç iyi)", ""]
    c = pd.DataFrame({k: (R.loc[e, k].corr(R.net[e], method="spearman"), R.loc[s, k].corr(R.net[s], method="spearman")) for k in F}).T; L += [f"- {AD[k]}: {a:+.3f} / {b_:+.3f}{'  ← iki dönemde aynı yön' if a * b_ > 0 and min(abs(a), abs(b_)) >= .03 else ''}" for k, (a, b_) in c.sort_values(0, key=abs, ascending=False).iterrows()]
    ok = Q.net.mean() > 0 and t >= 2 and ic > .03; L += ["", f"## Karar: {'GEÇTİ' if ok else 'geçmedi'}", "", f"{time.time()-t0:.0f} sn"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_vadeli_rapor.md", "w").write("\n".join(L)); R.to_csv(f"{HT.OUT}/hacim_vadeli.csv.gz", index=False)
if __name__ == "__main__": main()
