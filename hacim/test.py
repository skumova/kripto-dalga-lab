# HACIM-GRUP-v1: python -m hacim.test   (KDL_SAHTE=1 → sentetik öz test)
import os, json, time, hashlib, numpy as np, pandas as pd
import anlik as A
from elenen_kontrol import kontrol
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = f"{KOK}/sonuc"; SAHTE = os.environ.get("KDL_SAHTE") == "1"
HAM = open(f"{KOK}/spec_hacim.json", "rb").read(); S = json.loads(HAM); H = hashlib.sha256(HAM).hexdigest()[:12]
GR = S["gruplar_24s_hacim_usd"]; MAL = S["maliyet_yon_basi"]; RNG = np.random.default_rng(26122026)
MIDAS = set(open(f"{KOK}/midas_liste.txt").read().split())

def grup(q):
    for g, (a, b) in GR.items():
        if a <= q < b: return g

def sim(o, h, l, c, i, gir, stop, tp1, tp2, limit, m, son=72, bekle=8):
    """i: karar anından sonraki ilk 1h mum. Dönüş: (net getiri, R, dolma, çıkış) ya da None."""
    n = len(c); j = i
    if limit:
        while j < min(i + bekle, n) and l[j] > gir: j += 1
        if j >= min(i + bekle, n): return None
        gir = min(gir, o[j])
    else:
        if j >= n: return None
        gir = o[j]
    if gir <= stop: return None
    kal, kz, st, bit = 1.0, 0.0, stop, min(j + son, n)
    k = j
    while k < bit:
        if l[k] <= st:
            cik = min(st, o[k]) if k > j else st; kz += kal * (cik / gir - 1); kal = 0; break
        if k > j or not limit:                              # dolma mumunda hedef sayılmaz (sıra bilinmez)
            if kal == 1.0 and h[k] >= tp1:
                kz += 0.5 * (tp1 / gir - 1); kal = 0.5; st = gir
                if h[k] >= tp2: kz += 0.5 * (tp2 / gir - 1); kal = 0; break
                k += 1; continue
            if kal == 0.5 and h[k] >= tp2: kz += 0.5 * (tp2 / gir - 1); kal = 0; break
        k += 1
    if kal > 0: k = bit - 1; kz += kal * (c[k] / gir - 1)
    net = kz - 2 * m
    return net, net / (1 - stop / gir), j, k

def sinyaller(coin, d):
    r = d.resample("4h").agg({"o": "first", "h": "max", "l": "min", "c": "last", "qv": "sum"}); say = d["c"].resample("4h").count()
    r = r[say == 4]
    if len(r) < 370: return None
    a = A.atr(r); e20, e50 = A.ema(r.c, 20), A.ema(r.c, 50); q = r.reset_index(drop=True); ax, pdi, mdi = [x.values for x in A.adx(q)]
    kap = r.index + pd.Timedelta(hours=3)                   # bu 4h mumun son 1h mumu
    r1 = A.rsi(d.c).reindex(kap).values; h24 = (d.c / d.c.shift(24) - 1).reindex(kap).values; qv24 = d.qv.rolling(24).sum().reindex(kap).values
    dip = r.l.rolling(12).min(); g = d.resample("1D").agg({"h": "max"}); g.index += pd.Timedelta(days=1)   # yalnız kapanmış günler
    anlar = r.index + pd.Timedelta(hours=4); t7 = g.h.rolling(7).max().reindex(anlar, method="ffill").values; t30 = g.h.rolling(30).max().reindex(anlar, method="ffill").values
    h4 = (r.qv / r.qv.rolling(30).mean().shift(1)).values; hk = (r.qv.rolling(6).sum() / (r.qv.rolling(54).mean().shift(6) * 6)).values; mum = (r.c / r.o - 1).values
    T = pd.DataFrame(dict(t=anlar, c=r.c.values, a=a.values, e20=e20.values, e50=e50.values, adx=ax, p=pdi, m=mdi, r1=r1, h24=h24, qv=qv24, dip=dip.values, t7=t7, t30=t30, h4=h4, hk=hk, mum=mum))
    T["sira"] = np.arange(len(T)); T["coin"] = coin; T = T[(T.sira >= 360) & T.t7.notna() & T.t30.notna() & (T.qv >= 1e5)]
    EV = T[["t", "coin", "qv"]].copy()
    T = T[(T.e20 > T.e50) & (T.c > T.e50) & (T.adx > 25) & (T.p > T.m) & ((T.c - T.e20) / T.a <= 2.5) & (T.r1 < 75) & (T.h4 < 1) & (T.hk < 3)]
    Y = []
    for x in T.itertuples():
        ust = min(x.c, x.e20 + 0.25 * x.a); alt = max(x.e50, x.e20 - 0.5 * x.a)
        if alt >= ust: alt = ust - 0.5 * x.a
        gi = (alt + ust) / 2; stop = min(x.e50 - 0.6 * x.a, x.dip - 0.2 * x.a) if x.dip < gi else x.e50 - 0.6 * x.a; risk = gi - stop
        if risk <= 0 or risk / gi > 0.15 or (x.c - ust) / x.c > 0.03: continue
        hh = sorted(v for v in (x.t7, x.t30) if v > gi + 0.8 * risk); tp1 = min(hh[0], gi + 2 * risk) if hh else gi + 1.5 * risk
        if (tp1 - gi) / risk < 1: continue
        tp2 = min(hh[1], gi + 4 * risk) if len(hh) > 1 and hh[1] > tp1 + 0.5 * risk else min(max(gi + 3 * risk, tp1 + risk), (hh[0] if hh and hh[0] > tp1 + 0.5 * risk else gi + 3 * risk))
        Y.append((x.t, coin, x.qv, ust, stop, tp1, tp2))
    return pd.DataFrame(Y, columns=["t", "coin", "qv", "ust", "stop", "tp1", "tp2"]), EV

def sahte():
    P = {}; ix = pd.date_range("2024-01-01", "2026-11-30 23:00", freq="h")
    for i in range(24):
        g = RNG.standard_normal(len(ix)) * 0.008; c = 100 * np.exp(np.cumsum(g - 0.000032)); o = np.r_[c[0], c[:-1]]; u = np.abs(RNG.standard_normal((2, len(ix)))) * 0.003
        q = 10 ** (3.9 + (i % 4) * 0.62) * np.exp(RNG.standard_normal(len(ix)) * 0.5)
        P["BTC" if i == 0 else f"X{i}"] = pd.DataFrame(dict(o=o, h=np.maximum(o, c) * (1 + u[0]), l=np.minimum(o, c) * (1 - u[1]), c=c, qv=q), index=ix)
    return P

def ozet(X):
    if not len(X): return None
    ay = X.groupby("ay").fark.agg(["mean", "size"]); ay = ay[ay["size"] >= 3]["mean"]; netay = X.groupby("ay").net.mean()
    t = ay.mean() / (ay.std(ddof=1) / np.sqrt(len(ay))) if len(ay) > 2 else np.nan
    return dict(n=len(X), coin=X.coin.nunique(), kaz=(X.net > 0).mean(), net=X.net.mean(), med=X.net.median(), R=X.R.mean(), kon=X.kontrol.mean(), fark=X.fark.mean(), t=t, pay=(netay > 0).mean(), b10=(X.net >= 0.10).mean(), k5=(X.net <= -0.05).mean())

def main():
    kontrol(H, S["surum"])
    t0 = time.time()
    if SAHTE: P = sahte()
    else:
        from gil.veri import panel
        P = panel(); P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}
    P = {k: v[~v.index.duplicated()].asfreq("h").astype(float) for k, v in P.items()}
    for k, v in P.items(): v["c"] = v.c.ffill(); [v.__setitem__(s, v[s].fillna(v.c)) for s in "ohl"]; v["qv"] = v.qv.fillna(0)
    b = P["BTC"].c; kapi = b > A.ema(b, 12); Y, EV = [], []
    for k, v in P.items():
        z = sinyaller(k, v)
        if z: Y.append(z[0]); EV.append(z[1])
    Y = pd.concat(Y).sort_values(["t", "coin"]); EV = pd.concat(EV); EV["g"] = [grup(q) for q in EV.qv]; Y["g"] = [grup(q) for q in Y.qv]
    Y = Y[kapi.reindex(Y.t - pd.Timedelta(hours=1)).fillna(False).astype(bool).values]; EVG = {k: v.values for k, v in EV.groupby(["t", "g"]).coin}
    AR = {k: (v.index, *(v[s].values for s in "ohlc")) for k, v in P.items()}; bitis = {}; R = []
    for x in Y.itertuples():
        if bitis.get(x.coin, pd.Timestamp(0)) > x.t: continue
        ix, o, h, l, c = AR[x.coin]; i = ix.searchsorted(x.t); m = MAL[x.g]
        s = sim(o, h, l, c, i, x.ust, x.stop, x.tp1, x.tp2, True, m)
        if s is None: continue
        bitis[x.coin] = ix[s[3]]; tg = ix[s[2]]; K = []
        hv = EVG.get((x.t, x.g), []); hv = [z for z in hv if z != x.coin]
        for z in (RNG.choice(hv, min(5, len(hv)), replace=False) if len(hv) else []):
            ix2, o2, h2, l2, c2 = AR[z]; j = ix2.searchsorted(tg)
            if j >= len(c2) or ix2[j] != tg: continue
            p = o2[j]; w = sim(o2, h2, l2, c2, j, p, p * x.stop / x.ust, p * x.tp1 / x.ust, p * x.tp2 / x.ust, False, m)
            if w: K.append(w[0])
        if K: R.append(dict(t=x.t, ay=x.t.strftime("%Y-%m"), coin=x.coin, g=x.g, net=s[0], R=s[1], kontrol=np.mean(K)))
    R = pd.DataFrame(R); R["fark"] = R.net - R.kontrol; D = S["donem"]
    GE, SA = R[R.ay.between(*D["gelistirme"])], R[R.ay.between(*D["sakli"])]; AD = {"A": "10M $ üstü", "B": "2–10M $", "C": "0,5–2M $", "D": "0,1–0,5M $"}
    L = ["# Hacim gruplarına göre 4 saatlik ⭐ kuralı", "", f"Spec `{H}` · {len(P)} coin (listeden çıkanlar dahil) · {len(R):,} işlem · {time.time()-t0:.0f} sn", ""]; sonuc = {}
    for ad, X in [("Geliştirme " + "–".join(D["gelistirme"]), GE), ("Saklı sınav " + "–".join(D["sakli"]), SA), ("Yalnız Midas listesi (bilgi; bugünün listesi, yanlı)", R[R.coin.isin(MIDAS)])]:
        L += [f"## {ad}", "", "| Grup | İşlem | Coin | Kazanan | Net/işlem | Medyan | Net R | Rastgele | Fark | t | Artı ay | ≥%10 kazanç | ≤−%5 kayıp |", "|" + "---|" * 13]
        for g in GR:
            z = ozet(X[X.g == g])
            if z is None: continue
            sonuc.setdefault(g, []).append(z); L.append(f"| {AD[g]} | {z['n']} | {z['coin']} | %{100*z['kaz']:.0f} | %{100*z['net']:+.2f} | %{100*z['med']:+.2f} | {z['R']:+.2f} | %{100*z['kon']:+.2f} | %{100*z['fark']:+.2f} | {z['t']:.1f} | %{100*z['pay']:.0f} | %{100*z['b10']:.0f} | %{100*z['k5']:.0f} |")
        L.append("")
    L += ["## Karar (önceden yazılan ölçüt)", ""]
    for g in GR:
        ge, sa = ozet(GE[GE.g == g]), ozet(SA[SA.g == g]); ok1 = bool(ge and ge["n"] >= 200 and ge["net"] > 0 and ge["t"] >= 2.5 and ge["pay"] >= 0.55); ok2 = bool(sa and sa["net"] > 0 and sa["fark"] > 0)
        L.append(f"- {AD[g]}: geliştirme {'✅' if ok1 else '❌'} · saklı {'✅' if ok2 else '❌'} → {'LİSTEYE GİREBİLİR' if ok1 and ok2 else 'girmez'}")
    print("\n".join(L))
    if not SAHTE: open(f"{OUT}/hacim_grup_rapor.md", "w").write("\n".join(L)); R.to_csv(f"{OUT}/hacim_grup_islem.csv.gz", index=False)
if __name__ == "__main__": main()
