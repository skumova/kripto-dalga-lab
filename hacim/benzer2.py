# BENZERLIK-v2: python -m hacim.benzer2   (KDL_SAHTE=1 → öz test)
import json, time, hashlib, numpy as np, pandas as pd
import hacim.test as HT, hacim.benzer as B1
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_benzer2.json", "rb").read(); S = json.loads(HAM); H = hashlib.sha256(HAM).hexdigest()[:12]; kontrol(H, S["surum"]); M = 0.003
def puan(T):
    import lightgbm as lgb
    F = list(B1.AD); SAB = ["btc7", "btct", "gen"]; KF = [f for f in F if f not in SAB]; T["ay"] = T.t.dt.strftime("%Y-%m"); X = pd.concat([T.groupby("t")[KF].rank(pct=True).fillna(.5), T[SAB]], axis=1); T["ML"] = np.nan
    for a in [a for a in sorted(T.ay.unique()) if a >= S["donem"]["gelistirme"][0]]:
        te = T.ay == a; tr = T.t < pd.Timestamp(a + "-01") - pd.Timedelta(days=3)
        if tr.sum() < 1000 or T.y[tr].sum() < 20: continue
        m = lgb.train(dict(objective="binary", learning_rate=.03, num_leaves=15, min_data_in_leaf=200, bagging_fraction=.7, bagging_freq=1, feature_fraction=.6, lambda_l2=10, seed=7, num_threads=4, verbose=-1), lgb.Dataset(X[tr], T.y[tr].astype(int)), num_boost_round=250); T.loc[te, "ML"] = m.predict(X[te])
    return T[T.ML.notna()].copy()
def cik(o, h, l, c, j, tip):
    g = o[j]; st = .92 * g; b = min(j + (72 if tip == "SABIT" else 168), len(c)); tepe = g
    for k in range(j, b):
        if l[k] <= st: return (min(st, o[k]) if k > j else st) / g - 1 - 2 * M, k
        if tip == "SABIT":
            if h[k] >= 1.2 * g: return .20 - 2 * M, k
        else: tepe = max(tepe, c[k]); st = max(st, .92 * tepe)
    return c[b - 1] / g - 1 - 2 * M, b - 1
def main():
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
    T = puan(B1.tablo(P)); T["sira"] = T.groupby("t").ML.rank(ascending=False, method="first"); T["liste"] = T.sira <= 10; print(f"{len(T):,} coin-gün, {T.t.nunique()} gün · {time.time()-t0:.0f} sn", flush=True)
    AR = {k: (v.index, *(v[s].values for s in ("o", "h", "l", "c", "qv"))) for k, v in P.items()}; R = []; TS = []
    for ck in S["cikis"]:
        for tk in S["tetik"]:
            bit = {}
            for x in T.sort_values("t").itertuples():
                ix, o, h, l, c, q = AR[x.coin]; i = ix.searchsorted(x.t)
                if i < 24 or i + 25 >= len(c) or bit.get(x.coin, -1) >= i: continue
                tp = h[i - 24:i].max(); w = np.flatnonzero(c[i:i + 24] > tp)
                if tk == "KIRILIM_HACIM": w = [z for z in w if q[i + z] >= 3 * q[i + z - 24:i + z].mean()]
                if ck == "SABIT": TS.append((tk, x.ay, x.liste, len(w) > 0))
                if len(w) == 0: continue
                j = i + w[0] + 1
                if o[j] > 1.10 * o[i]: continue
                n, k = cik(o, h, l, c, j, ck); bit[x.coin] = k; R.append((tk, ck, x.t, x.ay, x.coin, x.liste, n))
    R = pd.DataFrame(R, columns=["tetik", "cikis", "t", "ay", "coin", "liste", "net"]); TS = pd.DataFrame(TS, columns=["tetik", "ay", "liste", "v"]); tt = lambda s: s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 2 else np.nan
    L = ["# Benzerlik + yön onayı", "", f"Spec `{H}` · {T.coin.nunique()} coin · 4 deneme", "", "| Tetik | Çıkış | Dönem | İşlem | Kazanan | Net/işlem | Medyan | Liste dışı | Fark | t net | t fark | Artı ay |", "|" + "---|" * 12]; K = []
    for tk in S["tetik"]:
        for ck in S["cikis"]:
            z = {}
            for dn, (a0, a1) in S["donem"].items():
                E = R[(R.tetik == tk) & (R.cikis == ck) & R.ay.between(a0, a1)]; Q, U = E[E.liste], E[~E.liste]
                if len(Q) < 5: L.append(f"| {tk} | {ck} | {dn} | az veri |" + " |" * 8); continue
                an = Q.groupby("ay").net.mean(); af = (an - U.groupby("ay").net.mean()).dropna(); z[dn] = dict(n=len(Q), net=Q.net.mean(), tn=tt(an), tf=tt(af), f=Q.net.mean() - U.net.mean())
                L.append(f"| {tk} | {ck} | {dn} | {len(Q)} | %{100*(Q.net>0).mean():.0f} | %{100*Q.net.mean():+.2f} | %{100*Q.net.median():+.2f} | %{100*U.net.mean():+.2f} | %{100*z[dn]['f']:+.2f} | {tt(an):.1f} | {tt(af):.1f} | %{100*(an>0).mean():.0f} ({len(an)}) |")
            g, s = z.get("gelistirme"), z.get("sakli"); o1 = bool(g and g["n"] >= 300 and g["net"] > 0 and g["tn"] >= 2.5 and g["tf"] >= 2); o2 = bool(s and s["n"] >= 60 and s["net"] > 0 and s["f"] > 0); K.append(f"- {tk} + {ck}: geliştirme {'✅' if o1 else '❌'} · saklı {'✅' if o2 else '❌'} → {'GEÇTİ' if o1 and o2 else 'geçmedi'}")
    L += ["", "Tetiklenme oranı (liste / liste dışı): " + " · ".join(f"{k} %{100*g[g.liste].v.mean():.0f} / %{100*g[~g.liste].v.mean():.0f}" for k, g in TS.groupby("tetik")), "", "## Karar", ""] + K + ["", f"{time.time()-t0:.0f} sn"]
    print("\n".join(L))
    if not HT.SAHTE: open(f"{HT.OUT}/hacim_benzer2_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
