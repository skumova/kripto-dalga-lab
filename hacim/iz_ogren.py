# IZ-OGREN-v1: python -m hacim.iz_ogren  → sonuc/iz_ogren_rapor.md
import os, json, time, hashlib, pickle, numpy as np, pandas as pd, lightgbm as lgb
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K
SPEC = open(f"{HT.KOK}/spec_iz_ogren.json", "rb").read(); H = hashlib.sha256(SPEC).hexdigest()[:12]; M = .004; DEPO = f"{HT.KOK}/veri/gil/iz_ogren.pkl"; DK = pd.Timedelta(minutes=1); RNG = 23
YENI = {"h1": "hacim son 1 dk", "n1": "işlem sayısı son 1 dk", "d1": "fiyat son 1 dk", "hiz": "hacim hızlanması (5 dk / 60 dk)", "yes": "yeşil dakika payı (15 dk)", "mxr": "en sert dakika (15 dk)", "dip12": "12 saatlik dipten uzaklık", "tep12": "12 saatlik tepeye uzaklık", "cek": "5 dk tepesinden geri çekilme", "sur": "hacimli dakika sayısı (15 dk)", "buy5": "ortalama işlem büyüklüğü artışı (5 dk)", "pat30": "30 günde patlama sayısı", "sonp": "son patlamadan beri saat"}
KOL = [k for k in K.AD if not k.startswith("btc")]; ESKI = KOL + ["btc5", "btc60"]; YK = [k for k in YENI if k not in ("pat30", "sonp")]; F2 = ESKI + list(YENI); CK = ["A", "B", "C"]
def ek(u):
    X = pd.DataFrame(index=u.index); r = lambda x, w: x.rolling(w, min_periods=1).sum(); tb, tn = r(u.qv, 720).clip(lower=1e-9) / 720, r(u.n, 720).clip(lower=1e-9) / 720; X["h1"], X["n1"], X["d1"] = u.qv / tb, u.n / tn, u.c.pct_change(); X["hiz"] = (r(u.qv, 5) / 5) / (r(u.qv, 60) / 60).clip(lower=1e-9); X["yes"] = (u.c > u.o).rolling(15, min_periods=1).mean(); rg = u.h / u.l - 1; X["mxr"] = rg.rolling(15, min_periods=1).max(); X["dip12"] = u.c / u.l.rolling(720, min_periods=1).min() - 1; X["tep12"] = u.c / u.h.rolling(720, min_periods=1).max() - 1; X["cek"] = u.c / u.h.rolling(5, min_periods=1).max() - 1; X["sur"] = (u.qv > 3 * tb).rolling(15, min_periods=1).sum(); X["buy5"] = (r(u.qv, 5) / r(u.n, 5).replace(0, np.nan)) / (tb / tn); return X[YK]
def sonuclar(o, h, l, c, J):
    R = np.full((len(J), 3), np.nan)
    for i, j in enumerate(J):
        g = o[j + 1]; O_, H_, L_, C_ = o[j + 1:j + 61], h[j + 1:j + 61], l[j + 1:j + 61], c[j + 1:j + 61]
        for k, (st, he) in enumerate(((.96, 1.10), (.97, 1.05))):
            a, b = np.flatnonzero(L_ <= st * g), np.flatnonzero(H_ >= he * g); a, b = a[0] if len(a) else 99, b[0] if len(b) else 99; R[i, k] = min(st, O_[a] / g) - 1 if a <= b and a < 99 else he - 1 if b < 99 else C_[-1] / g - 1
        tp = np.maximum.accumulate(np.r_[g, H_[:-1]]); a = np.flatnonzero(L_ <= .97 * tp); R[i, 2] = (min(.97 * tp[a[0]], O_[a[0]]) if len(a) else C_[-1]) / g - 1
    return R - 2 * M
def birim(a):
    coin, t, ol, semb, pat, sonp = a; t = pd.Timestamp(t); ix = pd.date_range(t - pd.Timedelta(hours=12), t + pd.Timedelta(minutes=139), freq="min"); D = {}
    try:
        for q in semb:
            d = K.oku(coin + q, sorted({x.strftime("%Y-%m-%d") for x in (ix[0], ix[-1])}))
            if d is None:
                if q == "USDT": return None
                continue
            d = d.reindex(ix); d["c"] = d.c.ffill()
            for s in "ohl": d[s] = d[s].fillna(d.c)
            for s in ("qv", "n", "tbq"): d[s] = d[s].fillna(0)
            D[q] = d
        u = D["USDT"]
        if u.c.isna().sum() > 600 or np.isnan(u.o.iloc[706]): return None
        X = pd.concat([K.ozellik(D, ix).reindex(columns=KOL), ek(u)], axis=1).iloc[705:780]; hr, on = u.h.values[720:780], u.c.values[715:775]; k = np.flatnonzero(hr >= 1.03 * on); at = 720 + int(k[0]) if len(k) else -1
        return coin, t, ol, at, X.values.astype("float32"), sonuclar(*(u[s].values for s in "ohlc"), np.arange(705, 780)).astype("float32"), pat, sonp
    except Exception as x: return ("hata", str(x)[:80])
def saatler():
    """Her coin-saat için grup, olay, geçmiş patlama; panel (arşiv) + son 41 gün (API)."""
    from gil.veri import panel
    P = {k: d[["o", "h", "l", "c", "qv"]] for k, d in panel().items()}; Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]
    def son(c):
        k = A.get("klines", {"symbol": c + "USDT", "interval": "1h", "limit": 1000}); d = pd.DataFrame([[int(x[0]), *map(float, (x[1], x[2], x[3], x[4], x[7]))] for x in k or []], columns=["t", "o", "h", "l", "c", "qv"]); d.index = pd.to_datetime(d.pop("t"), unit="ms"); return c, d
    with ThreadPoolExecutor(12) as ex:
        for c, d in ex.map(son, [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]): P[c] = pd.concat([P[c], d]) if c in P else d
    R = []; bit = pd.Timestamp.now("UTC").tz_localize(None).normalize() - pd.Timedelta(days=1)
    for k, d in P.items():
        if k in ("BTC", "ETH", "BNB") or not len(d) or (k.endswith("B") and 4 <= len(k) <= 7 and d.c.iloc[-1] > 5 and k not in {"ARB", "ORB", "COMB"}): continue
        d = d[~d.index.duplicated(keep="last")].sort_index().asfreq("h"); y = d.h / d.o >= 1.08; mx = (d.h / d.l - 1).fillna(0).rolling(24).max().shift(1); n = np.arange(len(d)); X = pd.DataFrame(dict(ses=mx < .03, y=y, pat=y.astype(float).shift(1).rolling(720, min_periods=1).sum(), sonp=np.minimum(n - pd.Series(np.where(y, n, np.nan), d.index).shift(1).ffill().fillna(-2000), 2000)), d.index); X = X[(d.qv.fillna(0).rolling(24).sum().shift(1) >= 3e4) & (d.index.hour <= 20) & (d.index >= "2024-07-01") & (d.index < bit) & d.o.notna() & (n > 720)]; X["coin"] = k; R.append(X.reset_index(names="t"))
    return pd.concat(R, ignore_index=True)
def main():
    t0 = time.time(); S = saatler(); son = S.t.max().normalize(); T1, T0_ = son - pd.Timedelta(days=44), son - pd.Timedelta(days=194); dn = lambda t: np.where(t >= T1, "sinav", np.where(t >= T0_, "secim", "egitim")); S["gr"], S["d"] = np.where(S.ses, "sessiz", "hareketli"), dn(S.t); say = S.groupby(["gr", "d", "y"]).size(); print(say, f"\n{time.time()-t0:.0f} sn", flush=True)
    depo = pickle.load(open(DEPO, "rb")) if os.path.exists(DEPO) else {}; hep = {p.split("/")[-2] for p in K.s3_liste("data/spot/monthly/klines/")[0]}; is_ = []; KOTA = {("egitim", True): 2500, ("egitim", False): 3500, ("secim", True): 1200, ("secim", False): 3500, ("sinav", True): 1200, ("sinav", False): 3500}
    S["r"] = pd.util.hash_pandas_object(S.coin + S.t.astype(str), index=False).values      # günden güne sabit rastgelelik → depo yeniden kullanılır
    sec = pd.concat([g.nsmallest(KOTA[(d, bool(y))], "r") for (gr, d, y), g in S.groupby(["gr", "d", "y"])]); is_ = [(r.coin, str(r.t), int(r.y), [q for q in K.Q if r.coin + q in hep or q == "USDT"], r.pat, r.sonp) for r in sec.itertuples() if (r.coin, str(r.t)) not in depo]; print(f"{len(sec):,} saat · {len(is_):,} yeni indirilecek", flush=True); yeni = len(is_)
    with ProcessPoolExecutor(24) as ex:
        for i, (a, z) in enumerate(zip(is_, ex.map(birim, is_, chunksize=20))):
            if z is None or z[0] != "hata": depo[(a[0], a[1])] = z
            if i % 4000 == 3999: print(f"{i+1}/{len(is_)} · {time.time()-t0:.0f} sn", flush=True)
    al = {(r.coin, str(r.t)): (r.gr, r.d) for r in sec.itertuples()}; depo = {k: v for k, v in depo.items() if k in al}; pickle.dump(depo, open(DEPO, "wb"), protocol=4)
    ay = pd.period_range("2024-07", son.to_period("M"), freq="M"); B = [K.zip_oku(x.content) for a in ay if (x := K.al(f"{K.ARSIV}/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{a}.zip")) is not None]; eks = pd.date_range(max(b.t.max() for b in B).normalize() + pd.Timedelta(days=1), son); g_ = K.oku("BTCUSDT", [x.strftime("%Y-%m-%d") for x in eks]) if len(eks) else None; B = pd.concat([b.set_index("t").c for b in B] + ([g_.c] if g_ is not None else [])); B = B[~B.index.duplicated()].sort_index().asfreq("min").ffill(); b5, b60 = B.pct_change(5), B.pct_change(60); T = []
    for i, (k, z) in enumerate(depo.items()):
        if z is None: continue
        c, t, ol, at, X, net, pat, sonp = z; ix = pd.date_range(t - 15 * DK, periods=75, freq="min"); q = pd.DataFrame(X, columns=KOL + YK); q["btc5"], q["btc60"], q["pat30"], q["sonp"] = b5.reindex(ix).values, b60.reindex(ix).values, pat, sonp; q["u"], q["coin"], q["t"], q["ol"], q["m"], q["at"], (q["gr"], q["d"]) = i, c, t, ol, np.arange(705, 780), at, al[k]
        for j, a in enumerate(CK): q[a] = net[:, j]
        T.append(q)
    T = pd.concat(T, ignore_index=True).replace([np.inf, -np.inf], np.nan); T = T[~((T.ol == 1) & (T["at"] < 0))]; T["on"] = T["at"] - T.m; sy = T.groupby(["gr", "d", "ol"]).u.nunique(); T["w"] = T.set_index(["gr", "d", "ol"]).index.map({k: say.get((k[0], k[1], bool(k[2])), 0) / v for k, v in sy.items()}).astype(float); print(f"{len(T):,} dakika · {time.time()-t0:.0f} sn", flush=True)
    par = dict(learning_rate=.03, num_leaves=15, min_data_in_leaf=100, bagging_fraction=.7, bagging_freq=1, feature_fraction=.6, lambda_l2=10, seed=7, num_threads=4, verbose=-1); L = ["# 🧠 İz sistemi: kendi kendine öğrenme", "", f"{son+pd.Timedelta(days=0):%d.%m.%Y} gününe kadar · {T.u.nunique():,} örnek saat ({yeni:,} yeni) · spec `{H}`", "", "Rakip model eskiyi hiç görmediği son 45 günde geçerse terfi eder. Sayılar masraf dahil, işlem başı.", ""]; TER = {}; ALR = []
    def olc(Z, s, ck, gun, A_=100):
        Z = Z[Z.m >= 720]; en = Z.assign(s=s).dropna(subset=["s"]); mx = en.groupby("u").s.max().sort_values(ascending=False); w = en.groupby("u").w.first().reindex(mx.index).cumsum().values; es = mx.values[min(np.searchsorted(w, A_ * gun), len(mx) - 1)]; a = en[en.s >= es].groupby("u").head(1); return dict(net=np.average(a[ck], weights=a.w), isabet=a.w[a.ol == 1].sum() / a.w.sum(), n=len(a), once=(a.on > 0)[a.ol == 1].mean(), es=es, art=np.average(a[ck] > 0, weights=a.w), a=a[["coin", "t", "m", "w", "ol"]])
    for gr in ("sessiz", "hareketli"):
        G = T[T.gr == gr]; E, V, Q_ = (G[G.d == x] for x in ("egitim", "secim", "sinav")); mE = f"{HT.OUT}/hacim_dakika{'' if gr == 'sessiz' else '2'}_model.txt"; ms = lgb.Booster(model_file=mE); SJ = f"{HT.OUT}/iz_sampiyon.json"; SM = json.load(open(SJ)) if os.path.exists(SJ) else {}; cv = SM.get(gr); cm = {t_: lgb.Booster(model_file=f"{HT.OUT}/iz_sampiyon_{gr}_{t_}.txt") for t_ in ("p", "net")} if cv else None; tr = E[((E.ol == 1) & E.on.isin([1, 3, 5, 10])) | ((E.ol == 0) & (E.m >= 720) & (E.m % 7 == 0))]; m1 = lgb.train(dict(par, objective="binary"), lgb.Dataset(tr[F2], tr.ol, weight=np.where(tr.ol == 1, (tr.ol == 0).sum() / max((tr.ol == 1).sum(), 1), 1.)), 300); bas = lambda Z: (Z.h5 >= 3) & (Z.d5 >= .002); t2 = E[bas(E) & (E.m % 2 == 0)]; m2 = {ck: lgb.train(dict(par, objective="regression", min_data_in_leaf=300, num_leaves=8), lgb.Dataset(t2[F2], t2[ck].clip(-.05, .11), weight=t2.w), 200) for ck in CK}; gv, gs = 150, 45; pv = pd.Series(m1.predict(V[F2]), V.index); q5 = olc(V, pv, "A", gv, 500)["es"]
        def sk(Z, tip, ck):
            if tip == "p": return pd.Series(m1.predict(Z[F2]), Z.index)
            r = pd.Series(m2[ck].predict(Z[F2]), Z.index).where(bas(Z)); return r if tip == "net" else r.where(m1.predict(Z[F2]) >= q5)
        def cs(Z):
            if not cv: return pd.Series(ms.predict(Z[ESKI]), Z.index)
            p_ = cm["p"].predict(Z[F2])
            if cv["tip"] == "p": return pd.Series(p_, Z.index)
            r = pd.Series(cm["net"].predict(Z[F2]), Z.index).where(bas(Z)); return r.where(p_ >= cv["on_esik"]) if cv["tip"] == "iki" else r
        SV, SQ = cs(V), cs(Q_); res = {(tp, ck): olc(V, sk(V, tp, ck), ck, gv) for tp in ("p", "net", "iki") for ck in CK}; sv = {ck: olc(V, SV, ck, gv) for ck in CK}; tp, ck = max(res, key=lambda k: res[k]["net"]); r, s0 = olc(Q_, sk(Q_, tp, ck), ck, gs), olc(Q_, SQ, ck, gs); sA = olc(Q_, SQ, "A", gs); ter = r["net"] >= s0["net"] + .0015 and res[(tp, ck)]["net"] > sv[ck]["net"] and r["n"] >= 30; ALR += [x["a"].assign(gr=gr, d=d, model=mo) for x, d, mo in ((res[(tp, ck)], "secim", "yeni"), (r, "sinav", "yeni"), (sv[ck], "secim", "eski"), (s0, "sinav", "eski"))]; TER[gr] = dict(terfi=bool(ter), tip=tp, cikis=ck, on_esik=float(q5), sinav=r["net"], sampiyon=s0["net"], isabet=r["isabet"])
        f = lambda x: f"%{100*x['net']:+.2f} (artıda biten %{100*x['art']:.0f}, patlama %{100*x['isabet']:.0f}, önceden %{100*x['once']:.0f}, n={x['n']})"; ADT = dict(p="yeni izlerle aynı yöntem", net="sonucu doğrudan öğrenen", iki="iki aşamalı"); L += [f"## {gr.capitalize()} coinler", "", f"- Seçilen rakip: **{ADT[tp]}**, çıkış {ck}", f"- Şampiyon (sınav, çıkış A): {f(sA)}", f"- Şampiyon (sınav, çıkış {ck}): {f(s0)}", f"- **Rakip (sınav, çıkış {ck}): {f(r)}**", f"- Sonuç: {'✅ TERFİ' if ter else 'şampiyon yerinde kaldı'}", "", "Seçim dönemi (net): " + " · ".join(f"{a}/{b} %{100*x['net']:+.2f}" for (a, b), x in res.items()) + " · şampiyon " + " ".join(f"{b} %{100*x['net']:+.2f}" for b, x in sv.items()), "", "Rakibin en çok baktığı izler: " + ", ".join(f"{ {**K.AD, **YENI}[a]} %{100*x:.0f}" for a, x in (lambda z: (pd.Series(z.feature_importance('gain'), F2) / max(z.feature_importance('gain').sum(), 1e-9)).nlargest(7).items())(m1 if tp == "p" else m2[ck])), ""]
        m1.save_model(f"{HT.OUT}/iz_rakip_{gr}_p.txt"); m2[ck].save_model(f"{HT.OUT}/iz_rakip_{gr}_net.txt")
        if ter and not HT.SAHTE:
            import shutil
            for t_ in ("p", "net"): shutil.copy(f"{HT.OUT}/iz_rakip_{gr}_{t_}.txt", f"{HT.OUT}/iz_sampiyon_{gr}_{t_}.txt")
            SM[gr] = dict(tip=tp, on_esik=float(q5), surum=str(son.date()), kural=(cv or {}).get("kural"), baslangic=str(pd.Timestamp.now("UTC").tz_localize(None).floor("min"))); json.dump(SM, open(SJ, "w"), indent=1)
    pd.concat(ALR).to_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", index=False)
    json.dump(TER, open(f"{HT.OUT}/iz_ogren_terfi.json", "w"), indent=1); G_ = f"{HT.OUT}/iz_ogren_gunluk.csv"; pd.DataFrame([dict(gun=str(son.date()), grup=g, **v) for g, v in TER.items()]).to_csv(G_, mode="a", header=not os.path.exists(G_), index=False); L += [f"<sub>{time.time()-t0:.0f} sn · izleme sistemidir, alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/iz_ogren_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
