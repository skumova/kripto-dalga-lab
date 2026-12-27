# REJIM-CIKIS-v1: python -m hacim.rejim   (KDL_SAHTE=1 → sentetik öz test)
import json, time, hashlib, numpy as np, pandas as pd
import anlik as A, hacim.test as HT
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_rejim.json", "rb").read(); S = json.loads(HAM); H = hashlib.sha256(HAM).hexdigest()[:12]; RNG = np.random.default_rng(27122026)
def iz(o, h, l, c, i, gir, stop, ap, limit, m, son=336, bekle=8):
    n = len(c); j = i
    if limit:
        while j < min(i + bekle, n) and l[j] > gir: j += 1
        if j >= min(i + bekle, n): return None
        gir = min(gir, o[j])
    else:
        if j >= n: return None
        gir = o[j]
    if gir <= stop: return None
    st, tepe, bit = stop, gir, min(j + son, n)
    for k in range(j, bit):
        if l[k] <= st:
            cik = min(st, o[k]) if k > j else st; net = cik / gir - 1 - 2 * m; return net, net / (1 - stop / gir), j, k
        tepe = max(tepe, c[k]); st = max(st, tepe - 3 * ap * gir)
    net = c[bit - 1] / gir - 1 - 2 * m; return net, net / (1 - stop / gir), j, bit - 1
def ozet(X):
    if len(X) < 5: return None
    a = X.groupby("ay").agg(net=("net", "mean"), fark=("fark", "mean"), n=("net", "size")); a = a[a.n >= 3]; t = lambda s: s.mean() / (s.std(ddof=1) / np.sqrt(len(s))) if len(s) > 2 else np.nan
    return dict(n=len(X), ay=len(a), kaz=(X.net > 0).mean(), net=X.net.mean(), med=X.net.median(), kon=X.kontrol.mean(), fark=X.fark.mean(), tn=t(a.net), tf=t(a.fark), pay=(a.net > 0).mean())
def main():
    kontrol(H, S["surum"])
    t0 = time.time()
    if HT.SAHTE: P = HT.sahte()
    else:
        from gil.veri import panel
        P = panel(); P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}
    P = {k: v[~v.index.duplicated()].asfreq("h").astype(float) for k, v in P.items()}
    for v in P.values():
        v["c"] = v.c.ffill()
        for s in "ohl": v[s] = v[s].fillna(v.c)
        v["qv"] = v.qv.fillna(0)
    b = P["BTC"].c; kapi = b > A.ema(b, 12); g = b.resample("1D").last(); g.index += pd.Timedelta(days=1); RB = (g > A.ema(g, 50)) & (A.ema(g, 20) > A.ema(g, 50))
    Y, EV, US = [], [], {}
    for k, v in P.items():
        z = HT.sinyaller(k, v)
        if z is None: continue
        r = v.resample("4h").agg({"h": "max", "l": "min", "c": "last"}); r.index += pd.Timedelta(hours=4); y = z[0]; y["ap"] = (A.atr(r) / r.c).reindex(y.t).values
        Y.append(y); EV.append(z[1]); u = (r.c > A.ema(r.c, 50)); US[k] = u[u.index.isin(z[1].t)]
    genis = pd.DataFrame(US).astype(float).mean(axis=1)
    Y = pd.concat(Y).sort_values(["t", "coin"]); EV = pd.concat(EV); Y = Y[Y.qv >= 2e6]; EV = EV[EV.qv >= 2e6]; Y["g"] = [HT.grup(q) for q in Y.qv]; EV["g"] = [HT.grup(q) for q in EV.qv]
    Y = Y[kapi.reindex(Y.t - pd.Timedelta(hours=1)).fillna(False).astype(bool).values]; EVG = {k: v.values for k, v in EV.groupby(["t", "g"]).coin}
    Y["BTC"] = RB.reindex(Y.t, method="ffill").fillna(False).astype(bool).values; Y["GENIS"] = (genis.reindex(Y.t) >= 0.60).values; Y["IKISI"] = Y.BTC & Y.GENIS
    AR = {k: (v.index, *(v[s].values for s in "ohlc")) for k, v in P.items()}; D = S["donem"]
    L = ["# Piyasa durumu ve çıkış denemesi (4 saatlik ⭐ kural)", "", f"Spec `{H}` · {len(P)} coin · 6 deneme · hacim ≥2M $", "", "| Piyasa | Çıkış | Dönem | İşlem | Kazanan | Net/işlem | Medyan | Rastgele | Fark | t net | t fark | Artı ay |", "|" + "---|" * 12]; K = []
    for rj in S["rejimler"]:
        for ck in S["cikislar"]:
            bitis, R = {}, []
            for x in Y[Y[rj]].itertuples():
                if bitis.get(x.coin, pd.Timestamp(0)) > x.t: continue
                ix, o, h, l, c = AR[x.coin]; i = ix.searchsorted(x.t); m = HT.MAL[x.g]
                s = HT.sim(o, h, l, c, i, x.ust, x.stop, x.tp1, x.tp2, True, m) if ck == "HEDEF" else iz(o, h, l, c, i, x.ust, x.stop, x.ap, True, m)
                if s is None: continue
                bitis[x.coin] = ix[s[3]]; tg = ix[s[2]]; hv = [z for z in EVG.get((x.t, x.g), []) if z != x.coin]; W = []
                for z in (RNG.choice(hv, min(5, len(hv)), replace=False) if hv else []):
                    ix2, o2, h2, l2, c2 = AR[z]; j = ix2.searchsorted(tg)
                    if j >= len(c2) or ix2[j] != tg: continue
                    p = o2[j]; q = p / x.ust; w = HT.sim(o2, h2, l2, c2, j, p, q * x.stop, q * x.tp1, q * x.tp2, False, m) if ck == "HEDEF" else iz(o2, h2, l2, c2, j, p, q * x.stop, x.ap, False, m)
                    if w: W.append(w[0])
                if W: R.append((x.t.strftime("%Y-%m"), x.coin, s[0], np.mean(W)))
            R = pd.DataFrame(R, columns=["ay", "coin", "net", "kontrol"]); R["fark"] = R.net - R.kontrol; z = {}
            for dn, (a0, a1) in D.items():
                q = z[dn] = ozet(R[R.ay.between(a0, a1)])
                L.append(f"| {rj} | {ck} | {dn} | " + (f"{q['n']} | %{100*q['kaz']:.0f} | %{100*q['net']:+.2f} | %{100*q['med']:+.2f} | %{100*q['kon']:+.2f} | %{100*q['fark']:+.2f} | {q['tn']:.1f} | {q['tf']:.1f} | %{100*q['pay']:.0f} ({q['ay']}) |" if q else "az veri |" + " |" * 8))
            ge, sa = z["gelistirme"], z["sakli"]; ok1 = bool(ge and ge["n"] >= 200 and ge["net"] > 0 and ge["tn"] >= 2.6 and ge["tf"] >= 2.6 and ge["pay"] >= .5); ok2 = bool(sa and sa["n"] >= 30 and sa["net"] > 0 and sa["fark"] > 0)
            K.append(f"- {rj} + {ck}: geliştirme {'✅' if ok1 else '❌'} · saklı {'✅' if ok2 else '❌'} → {'GEÇTİ' if ok1 and ok2 else 'geçmedi'}")
    L += ["", "## Karar", ""] + K + ["", f"{time.time()-t0:.0f} sn"]; print("\n".join(L))
    if not HT.SAHTE: open(f"{HT.OUT}/hacim_rejim_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
