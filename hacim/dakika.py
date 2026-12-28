# DAKIKA-IZ-v1: python -m hacim.dakika
import json, time, hashlib, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT
from elenen_kontrol import kontrol
from gil.veri import zip_oku
from lab.veri import al, s3_liste, ARSIV
import os
V2 = os.environ.get("DAKIKA_V") == "2"; EKI = "2" if V2 else ""
HAM = open(f"{HT.KOK}/spec_dakika{EKI}.json", "rb").read(); H = hashlib.sha256(HAM).hexdigest()[:12]; Q = ["USDT", "TRY", "USDC"]; M = .004
AD = {"h5": "USDT hacmi son 5 dk", "h15": "USDT hacmi son 15 dk", "h60": "USDT hacmi son 60 dk", "n15": "USDT işlem sayısı son 15 dk", "a15": "USDT alıcı payı 15 dk", "a60": "USDT alıcı payı 60 dk", "d5": "fiyat 5 dk", "d15": "fiyat 15 dk", "d60": "fiyat 60 dk", "oy": "oynaklık son 60 dk / önceki 11 saat", "bos": "işlemsiz dakika payı (60 dk)", "bos12": "işlemsiz dakika payı (12 saat)", "tek": "USDT tek büyük alım (30 dk)", "dh15": "TRY/USDC hacmi son 15 dk", "dh60": "TRY/USDC hacmi son 60 dk", "dtek": "TRY/USDC tek büyük alım (30 dk)", "satt": "tek büyük satış (30 dk)", "fark": "TRY/USDC fiyatı önde mi", "btc5": "BTC 5 dk", "btc60": "BTC 60 dk", "dk15": "çeyrek saate göre dakika", "sa": "saat", "lq": "12 saatlik hacim"}
def oku(sym, gunler):
    p = []
    for g in gunler:
        r = al(f"{ARSIV}/data/spot/daily/klines/{sym}/1m/{sym}-1m-{g}.zip")
        if r is not None and getattr(r, "status_code", 200) == 200: p.append(zip_oku(r.content))
    return pd.concat(p).drop_duplicates("t").set_index("t") if p else None
def ozellik(D, ix):
    u = D["USDT"]
    X = pd.DataFrame(index=ix); r = lambda x, w: x.rolling(w, min_periods=1).sum(); taban = lambda x: r(x, 720).clip(lower=1e-9) / 720
    for w in (5, 15, 60): X[f"h{w}"] = r(u.qv, w) / w / taban(u.qv)
    X["n15"] = r(u.n, 15) / 15 / taban(u.n)
    for w in (15, 60): X[f"a{w}"] = r(u.tbq, w) / r(u.qv, w).replace(0, np.nan)
    for w in (5, 15, 60): X[f"d{w}"] = u.c / u.c.shift(w) - 1
    rg = (u.h / u.l - 1); X["oy"] = rg.rolling(60, min_periods=1).mean() / rg.rolling(720, min_periods=1).mean().clip(lower=1e-6); X["bos"] = (u.n == 0).rolling(60, min_periods=1).mean(); X["bos12"] = (u.n == 0).rolling(720, min_periods=1).mean()
    def tek(d, alis=True): p = d.tbq / d.qv.replace(0, np.nan); z = d.qv.where((d.n <= 5) & ((p > .9) if alis else (p < .1)), 0); return z.rolling(30, min_periods=1).max() / (taban(d.qv) * 60)
    X["tek"], X["satt"] = tek(u), tek(u, False); dg = [D[q] for q in ("TRY", "USDC") if q in D]
    for w in (15, 60): X[f"dh{w}"] = pd.concat([r(d.qv, w) / w / taban(d.qv) for d in dg], axis=1).max(axis=1) if dg else np.nan
    X["dtek"] = pd.concat([tek(d) for d in dg], axis=1).max(axis=1) if dg else np.nan; X["fark"] = pd.concat([d.c / d.c.shift(30) - u.c / u.c.shift(30) for d in dg], axis=1).max(axis=1) if dg else np.nan; X["lq"] = np.log10(r(u.qv, 720).clip(lower=1)); X["dk15"] = (ix.minute + 1) % 15; X["sa"] = ix.hour
    return X
def birim(a):
    coin, t, olay, semb = a; t = pd.Timestamp(t); ix = pd.date_range(t - pd.Timedelta(hours=12), t + pd.Timedelta(minutes=124), freq="min"); gun = sorted({x.strftime("%Y-%m-%d") for x in (ix[0], ix[-1])}); D = {}
    try:
        for q in semb:
            d = oku(coin + q, gun)
            if d is None:
                if q == "USDT": return None
                continue
            d = d.reindex(ix); d["c"] = d.c.ffill()
            for s in "ohl": d[s] = d[s].fillna(d.c)
            for s in ("qv", "n", "tbq"): d[s] = d[s].fillna(0)
            D[q] = d
        u = D["USDT"]
        if u.c.isna().sum() > 600: return None
        X = ozellik(D, ix)
        o, h, l, c = (u[s].values for s in "ohlc"); J = np.arange(705, 780); at = -1; hr = h[720:780]; on = c[715:775]; k = np.flatnonzero(hr >= 1.03 * on); at = 720 + int(k[0]) if len(k) else -1; net = np.full(len(J), np.nan)
        for i, j in enumerate(J):
            g = o[j + 1]; e = c[j + 60] / g - 1
            alt, ust = np.flatnonzero(l[j + 1:j + 61] <= .96 * g), np.flatnonzero(h[j + 1:j + 61] >= 1.10 * g); a_, b_ = (alt[0] if len(alt) else 99), (ust[0] if len(ust) else 99)
            if a_ <= b_ and a_ < 99: e = min(.96, o[j + 1 + a_] / g) - 1
            elif b_ < 99: e = .10
            net[i] = e - 2 * M
        return coin, t, olay, at, X.iloc[705:780].reindex(columns=[k for k in AD if not k.startswith("btc")]).values.astype("float32"), net.astype("float32")
    except Exception as x: return ("hata", str(x)[:80])
def main():
    kontrol(H, f"DAKIKA-IZ-v{EKI or 1}"); t0 = time.time(); import lightgbm as lgb
    from gil.veri import panel
    P = panel(); on, _ = s3_liste("data/spot/monthly/klines/"); hep = {p.split("/")[-2] for p in on}; O, N = [], []
    for k, d in P.items():
        if k in ("BTC", "ETH", "BNB") or (k.endswith("B") and 4 <= len(k) <= 7 and d.c.iloc[-1] > 5 and k not in {"ARB", "ORB", "COMB"}): continue
        d = d[~d.index.duplicated()].asfreq("h"); rg = d.h / d.l - 1; mx = rg.fillna(0).rolling(24).max().shift(1); ses = ((mx >= .03) if V2 else (mx < .03)) & (d.qv.fillna(0).rolling(24).sum().shift(1) >= 3e4) & (d.index.hour <= 20) & (d.index >= "2024-07-01") & (d.index < "2026-12-01") & d.o.notna() & (np.arange(len(d)) > 720); y = d.h / d.o >= 1.08; O += [(k, t) for t in d.index[ses & y]]; N += [(k, t) for t in d.index[ses & ~y]]
    del P; r = np.random.default_rng(11); BL = pd.Timestamp("2025-12-01"); Oe, Os = [x for x in O if x[1] < BL], [x for x in O if x[1] >= BL]; Ne, Ns = [x for x in N if x[1] < BL], [x for x in N if x[1] >= BL]; sec = lambda L, n: [L[i] for i in r.permutation(len(L))[:n]]; ne, ns = sec(Ne, 4000), sec(Ns, 9000); oe, os_ = sec(Oe, 2000), sec(Os, 2000); print(f"sessizken patlayan saat {len(Oe):,}+{len(Os):,} · patlamayan sessiz saat {len(Ne):,}+{len(Ns):,} · {time.time()-t0:.0f} sn", flush=True)
    isl = [(k, str(t), ol, [q for q in Q if k + q in hep]) for L, ol in ((oe, 1), (os_, 1), (ne, 0), (ns, 0)) for k, t in L]
    with ProcessPoolExecutor(24) as ex:
        R = []
        for i, z in enumerate(ex.map(birim, isl, chunksize=20)):
            R.append(z)
            if i % 2000 == 1999: print(f"{i+1}/{len(isl)} · {time.time()-t0:.0f} sn", flush=True)
    hata = [z for z in R if z and z[0] == "hata"]; R = [z for z in R if z and z[0] != "hata"]; print(f"okunan {len(R)}/{len(isl)} · hata {len(hata)} {hata[:2]}", flush=True)
    B = pd.concat([zip_oku(x.content) for a in pd.period_range("2024-07", "2026-11", freq="M") if (x := al(f"{ARSIV}/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{a}.zip")) is not None]).drop_duplicates("t").set_index("t").c.asfreq("min").ffill(); b5, b60 = B.pct_change(5), B.pct_change(60)
    KOL = [k for k in AD if not k.startswith("btc")]; F = KOL + ["btc5", "btc60"]; T = []
    for i, (k, t, ol, at, X, net) in enumerate(R):
        ix = pd.date_range(t - pd.Timedelta(minutes=15), periods=75, freq="min"); z = pd.DataFrame(X, columns=KOL); z["btc5"], z["btc60"] = b5.reindex(ix).values, b60.reindex(ix).values; z["u"], z["coin"], z["t"], z["ol"], z["m"], z["at"], z["net"] = i, k, t, ol, np.arange(705, 780), at, net; T.append(z)
    T = pd.concat(T, ignore_index=True).replace([np.inf, -np.inf], np.nan); T["on"] = T["at"] - T.m; T = T[~((T.ol == 1) & (T["at"] < 0))]; sak = T.t >= BL
    poz = (T.ol == 1) & T.on.isin([1, 3, 5, 10]); neg = (T.ol == 0) & (T.m >= 720) & (T.m % 7 == 0); E = T[~sak & (poz | neg)]; w = np.where(E.ol == 1, (E.ol == 0).sum() / max((E.ol == 1).sum(), 1), 1.); m = lgb.train(dict(objective="binary", learning_rate=.03, num_leaves=15, min_data_in_leaf=100, bagging_fraction=.7, bagging_freq=1, feature_fraction=.6, lambda_l2=10, seed=7, num_threads=4, verbose=-1), lgb.Dataset(E[F], E.ol, weight=w), num_boost_round=250); T["p"] = m.predict(T[F])
    def auc(y, p): r_ = pd.Series(p).rank().values; y = np.asarray(y) == 1; n1 = y.sum(); return (r_[y].sum() - n1 * (n1 + 1) / 2) / (n1 * (len(y) - n1))
    S = T[sak]; g = S[(S.ol == 0) & (S.m >= 720)]; L = ["# Patlamadan önceki dakikalar", "", f"Spec `{H}` · {"hareketliyken" if V2 else "sessizken"} patlayan {T[T.ol==1].u.nunique():,} saat, karşılaştırma {T[T.ol==0].u.nunique():,} sessiz saat · 2,5 yılda gerçek sıklık: {len(N)//max(len(O),1):,} sessiz saatte 1", "", "## İz ne kadar önce görünüyor? (saklı dönem; 0,50 = hiç yok, 1,00 = kusursuz)", ""]
    L += [f"- Yükselişten {x} dk önce: {auc(np.r_[np.ones(len(z)), np.zeros(len(g))], np.r_[z.p, g.p]):.3f} (n={len(z)})" for x in (1, 2, 3, 5, 10, 15) if len(z := S[(S.ol == 1) & (S.on == x)])]
    L += ["", "## Tek tek izler: yükselişten 1 dk ve 10 dk önce, sıradan sessiz dakikaya göre (0,50 = fark yok)", "", "| İz | eğitim 1 dk | saklı 1 dk | saklı 10 dk |", "|---|---|---|---|"]; EE = T[~sak]; ge = EE[(EE.ol == 0) & (EE.m >= 720)]
    def ua(Z, G, f, x): a_ = Z[(Z.ol == 1) & (Z.on == x)][f].dropna(); b_ = G[f].dropna(); return auc(np.r_[np.ones(len(a_)), np.zeros(len(b_))], np.r_[a_, b_]) if len(a_) > 20 else np.nan
    V = {f: (ua(EE, ge, f, 1), ua(S, g, f, 1), ua(S, g, f, 10)) for f in F}; L += [f"| {AD[f]} | {a_:.2f} | {b_:.2f} | {c_:.2f} |" for f, (a_, b_, c_) in sorted(V.items(), key=lambda x: -abs(x[1][1] - .5))]
    for f, ad in (("dtek", "TRY/USDC"), ("tek", "USDT")): L += ["", f"**Ölü anda tek büyük alım ({ad}, son 30 dk'da, saatlik ortalama hacmin en az 2 katı):** patlamadan 1 dk önce %{100*(S[(S.ol==1)&(S.on==1)][f]>=2).mean():.1f} · sıradan sessiz dakikada %{100*(g[f]>=2).mean():.1f}"]
    ia = T[(T.ol == 1) & (T.on == 1)]; dk = (ia["at"] - 720).value_counts(); L += ["", f"**Ateşleme dakikası:** tam saat başında (ilk 2 dk) %{100*dk.reindex(range(2)).sum()/dk.sum():.0f} (rastgele olsa %3) · çeyrek başlarında (:00/:15/:30/:45 + 1 dk) %{100*dk.reindex([0,1,15,16,30,31,45,46]).sum()/dk.sum():.0f} (rastgele %13)"]
    we, wn = len(Os) / max(S[S.ol == 1].u.nunique(), 1), len(Ns) / max(S[S.ol == 0].u.nunique(), 1); Z = S[S.m >= 720].copy(); gun = 365; L += ["", "## Alarm verseydik (saklı 12 ay, gerçek sıklıkla ağırlıklı)", "", "| Günde alarm | Patlamadan önce yakalanan | 100 alarmda gerçek patlama | Net/işlem | Patlamalar neti | Boş alarm neti | Örnek alarm (patlama/boş) |", "|" + "---|" * 7]; ok = []
    en = Z.groupby("u").p.max(); ol = Z.groupby("u").ol.first(); ag = np.where(ol == 1, we, wn); sr = np.argsort(-en.values); ku = np.cumsum(ag[sr])
    for A_ in (20, 100, 500):
        es = en.values[sr][min(np.searchsorted(ku, A_ * gun), len(sr) - 1)]; a_ = Z[Z.p >= es].groupby("u").head(1); once = a_[(a_.ol == 1) & (a_.on > 0)]; wg = np.where(a_.ol == 1, we, wn); nt = np.average(a_.net, weights=wg); L.append(f"| {A_} | %{100*len(once)/S[S.ol==1].u.nunique():.1f} | {100*wg[a_.ol==1].sum()/wg.sum():.1f} | %{100*nt:+.2f} | %{100*a_[a_.ol==1].net.mean():+.2f} | %{100*a_[a_.ol==0].net.mean():+.2f} | {(a_.ol==1).sum()}/{(a_.ol==0).sum()} |"); ok.append(A_ <= 100 and nt > 0 and len(a_) >= 30)
    L += ["", f"## Karar: {'GEÇTİ' if any(ok) else 'geçmedi'}", "", f"{time.time()-t0:.0f} sn"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_dakika{EKI}_rapor.md", "w").write("\n".join(L)); m.save_model(f"{HT.OUT}/hacim_dakika{EKI}_model.txt")
if __name__ == "__main__": main()
