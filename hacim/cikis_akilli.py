# CIKIS-AKILLI-v1: sinyal mi kötü, çıkış mı? python -m hacim.cikis_akilli
import hashlib, itertools, time, numpy as np, pandas as pd, lightgbm as lgb
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_cikis_akilli.json", "rb").read()).hexdigest()[:12]; M = .004; DK = pd.Timedelta(minutes=1); BTC = None; N0 = 1440
KUR = ["M1", "M2"] + [f"V{a}/{b}" for a in (1.5, 3) for b in (3, 6, "iz")] + [f"Z{t}" for t in (15, 30, 60, 120)] + [f"P{a}/{b}" for a in (5, 10) for b in ("20", "iz8")] + ["B15", "B60"]
AD = {"M1": "stop %3, +%3 sonrası tepeden %3 (sessiz coinlerde bugünkü)", "M2": "stop %6, hedef %10 (hareketli coinlerde bugünkü)", "B15": "stop %6 hedef %10; BTC 15 dk'da −%0,4 olursa çık", "B60": "stop %6 hedef %10; BTC 60 dk'da −%0,8 olursa çık"}
def ad(k):
    if k in AD: return AD[k]
    if k[0] == "V": a, b = k[1:].split("/"); return f"oynaklığa göre stop ×{a}, " + ("tepeden aynı kadar düşünce" if b == "iz" else f"hedef ×{b}")
    if k[0] == "Z": return f"{k[1:]} dk'da +%1 görmediyse çık; stop %6 hedef %10"
    if k[0] == "P": a, b = k[1:].split("/"); return f"yarısı +%{a}'te, kalanı " + ("hedef +%20" if b == "20" else "tepeden %8 düşünce") + ", stop girişe"
    return f"öğrenen çıkış (eşik {k[1:]})"
ilk = lambda m: int(np.argmax(m)) if m.any() else 10 ** 6
def tek(o, h, l, c, st, he=None, iz=None, zorla=None):
    """Getiri (masrafsız). st stop, he hedef, iz (başla, geri) , zorla = o dakikanın açılışında çık."""
    g = o[0]; tp = np.maximum.accumulate(np.r_[g, h[:-1]]); sv = np.full(len(o), (1 - st) * g)
    if iz: sv = np.where(tp >= (1 + iz[0]) * g, np.maximum(sv, (1 - iz[1]) * tp), sv)
    a, b = ilk(l <= sv), ilk(h >= (1 + he) * g) if he else 10 ** 6; z = zorla if zorla is not None else 10 ** 6
    if z <= min(a, b) and z < len(o): return o[z] / g - 1
    return min(sv[a], o[a]) / g - 1 if a <= b and a < 10 ** 6 else he if b < 10 ** 6 else c[-1] / g - 1
def hepsi(o, h, l, c, s, b15, b60):
    g = o[0]; R = {"M1": tek(o, h, l, c, .03, None, (.03, .03)), "M2": tek(o, h, l, c, .06, .10)}
    for a in (1.5, 3):
        for b in (3, 6, "iz"): R[f"V{a}/{b}"] = tek(o, h, l, c, a * s, None if b == "iz" else b * s, (a * s, a * s) if b == "iz" else None)
    for t in (15, 30, 60, 120): R[f"Z{t}"] = tek(o, h, l, c, .06, .10, None, t if h[:t].max() < 1.01 * g else None)
    for a in (.05, .10):
        sa, ta = ilk(l <= .94 * g), ilk(h >= (1 + a) * g)
        for b in ("20", "iz8"):
            if ta >= sa or ta >= len(o): r = tek(o, h, l, c, .06)
            else:
                q = slice(ta + 1, None); o2, h2, l2, c2 = o[q], h[q], l[q], c[q]
                if not len(o2): k = a
                else: tp = np.maximum.accumulate(np.r_[max(h[:ta + 1]), h2[:-1]]); sv = np.maximum(g, .92 * tp) if b == "iz8" else np.full(len(o2), g); x, y = ilk(l2 <= sv), ilk(h2 >= 1.2 * g) if b == "20" else 10 ** 6; k = min(sv[x], o2[x]) / g - 1 if x <= y and x < 10 ** 6 else .2 if y < 10 ** 6 else c2[-1] / g - 1
                r = a / 2 + k / 2
            R[f"P{int(100*a)}/{b}"] = r
    for n, b, e in (("B15", b15, -.004), ("B60", b60, -.008)): j = ilk(b <= e); R[n] = tek(o, h, l, c, .06, .10, None, j + 1 if j < len(o) - 1 else None)
    return R
def yol(a):
    coin, t, tur = a; t = pd.Timestamp(t); ix = pd.date_range(t - (N0 - 1) * DK, t + N0 * DK, freq="min")
    try:
        if tur == "canli": d = pd.concat([x for x in (C.kl(coin + "USDT", "1m", 1000, startTime=int((ix[0] + j * 1000 * DK).timestamp() * 1000)) for j in range(3)) if x is not None]); d = d[~d.index.duplicated()]
        else: d = K.oku(coin + "USDT", sorted({x.strftime("%Y-%m-%d") for x in (ix[0], t, ix[-1])}))
        if d is None: return None
        ix = ix[ix <= d.index[-1]]; d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        o, h, l, c = (d[s].values.astype(float) for s in "ohlc"); v, tb = d.qv.fillna(0).values.astype(float), d.tbq.fillna(0).values.astype(float); i = N0
        if len(d) < N0 + 240 or np.isnan(o[i - 720:]).any(): return None
        r60 = c[i - 1::-60][:24]; r60 = r60[~np.isnan(r60)]; s = float(np.clip(np.std(r60[:-1] / r60[1:] - 1), .01, .06)); B = BTC.reindex(ix).ffill(); b5, b15, b60 = (B.pct_change(w).fillna(0).values for w in (5, 15, 60)); R = hepsi(o[i:], h[i:], l[i:], c[i:], s, b15[i:], b60[i:]); g = o[i]
        S = lambda x, w: pd.Series(x).rolling(w).sum().values; v5, v15, v60, t5, t15 = S(v, 5) / 5, S(v, 15) / 15, S(v, 60) / 60, S(tb, 5) / 5, S(tb, 15) / 15; v0 = max(v[i - 15:i].mean(), 1e-9); vn = max(v[i - 720:i - 15].mean(), 1e-9); J = np.arange(i + 4, len(o) - 1, 5); tp = np.maximum.accumulate(np.r_[g, h[i:]])[1:]; F = np.column_stack([c[J] / g - 1, c[J] / tp[J - i] - 1, tp[J - i] / g - 1, J - i, c[J] / c[J - 5] - 1, c[J] / c[J - 15] - 1, c[J] / c[J - 60] - 1, v5[J] / v0, v15[J] / v0, v60[J] / vn, t5[J] / np.maximum(v5[J], 1e-9), t15[J] / np.maximum(v15[J], 1e-9), np.full(len(J), s), b5[J], b60[J]]).astype("float32"); y = c[np.minimum(J + 60, len(c) - 1)] / o[J + 1] - 1
        return R, h[i:].max() / g - 1, l[i:].min() / g - 1, h[i:i + 60].max() / g - 1, F, y.astype("float32"), J - i, o[i:].astype("float32"), l[i:].astype("float32"), c[-1] / g - 1
    except Exception as e: return ("hata", f"{type(e).__name__} {str(e)[:60]}")
def ml_cik(z, p, e):
    _, _, _, _, F, y, J, o, l, sn = z; st = ilk(l <= .94 * o[0]); k = ilk(p < e); jm = J[k] + 1 if k < len(J) else 10 ** 6
    return min(.94 * o[0], o[st]) / o[0] - 1 if st < jm and st < 10 ** 6 else o[jm] / o[0] - 1 if jm < len(o) else sn
def main():
    global BTC
    kontrol(H, "CIKIS-AKILLI-v1"); t0 = time.time(); T = pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"]); T = T[T.model == "eski"]; assert T.coin.nunique() > 100 and "ARB" in set(T.coin) | {"ARB"} and not T.coin.str.fullmatch("C[0-9]+").any(), "deneme verisi"; print(T.groupby(["d", "gr"]).size(), flush=True); T["s"] = T.t + pd.to_timedelta(T.m - 720, unit="min"); R = []
    for _, g in T.sort_values("s").groupby("coin"):
        son = None
        for r in g.itertuples():
            if son is None or r.s >= son + pd.Timedelta(hours=12): son = r.s; R.append(dict(coin=r.coin, s=r.s, w=r.w, gr=r.gr, d=r.d))
    E = pd.read_csv(C.CSV, parse_dates=["t"]); E = E[(E.guc >= 1) & (E.t < C.simdi() - pd.Timedelta(hours=5)) & ~E.coin.str.contains("·α")].sort_values("t")
    for _, g in E.groupby("coin"):
        son = None
        for r in g.itertuples():
            if son is None or r.t >= son + pd.Timedelta(hours=12): son = r.t; R.append(dict(coin=r.coin, s=r.t, w=1., gr=r.grup, d="canli"))
    T = pd.DataFrame(R); T["k"] = 0; rg = np.random.default_rng(11); q = T[T.d != "canli"]; KO = pd.concat([q.assign(k=1, s=q.s + pd.to_timedelta(rg.integers(1440, 5760, len(q)) * rg.choice([-1, 1], len(q)), unit="min")) for _ in range(2)]); KO = KO[KO.s < C.simdi().normalize() - pd.Timedelta(days=2)]; T = pd.concat([T, KO], ignore_index=True)
    gun = pd.date_range(T.s.min().normalize() - pd.Timedelta(days=2), C.simdi().normalize()); 
    with ThreadPoolExecutor(16) as ex: P = [x for x in ex.map(lambda g: K.oku("BTCUSDT", [g.strftime("%Y-%m-%d")]), gun) if x is not None]
    P += [x for j in range(5) if (x := C.kl("BTCUSDT", "1m", 1000, endTime=int((C.simdi() - j * 1000 * DK).timestamp() * 1000))) is not None]; BTC = pd.concat([x.c for x in P]).sort_index(); BTC = BTC[~BTC.index.duplicated()].asfreq("min").ffill(); print(len(T), "yol", BTC.index[0], BTC.index[-1], f"{time.time()-t0:.0f} sn", flush=True)
    is_ = [(r.coin, str(r.s), "canli" if r.d == "canli" else "ars") for r in T.itertuples()]
    with ProcessPoolExecutor(20) as ex: Z = list(ex.map(yol, is_, chunksize=10))
    print("hata", [z for z in Z if z is not None and z[0] == "hata"][:3], sum(z is None for z in Z), flush=True); ok = np.array([z is not None and z[0] != "hata" for z in Z]); T = T[ok].reset_index(drop=True); Z = [z for z, k in zip(Z, ok) if k]
    for k in KUR: T[k] = [z[0][k] - 2 * M for z in Z]
    T["mfe"], T["mae"], T["mfe60"], T["son"] = [z[1] for z in Z], [z[2] for z in Z], [z[3] for z in Z], [z[9] for z in Z]; T["kahin"] = np.maximum(T.mfe - 2 * M, 0)
    par = dict(objective="regression", learning_rate=.03, num_leaves=15, min_data_in_leaf=400, bagging_fraction=.7, bagging_freq=1, feature_fraction=.7, lambda_l2=20, seed=7, num_threads=4, verbose=-1); sg = np.flatnonzero((T.d == "secim") & (T.k == 0)); s_ = sg[np.argsort(T.s.values[sg])]; blk = np.array_split(s_, 3); egt = lambda ii: lgb.train(par, lgb.Dataset(np.vstack([Z[i][4] for i in ii]), np.concatenate([np.clip(Z[i][5], -.05, .08) for i in ii]), weight=np.concatenate([np.full(len(Z[i][5]), T.w[i]) for i in ii])), 250); tam = egt(s_); PR = {i: tam.predict(Z[i][4]) for i in range(len(T)) if not (T.d[i] == "secim" and T.k[i] == 0)}
    for b in range(3): m = egt(np.concatenate([blk[x] for x in range(3) if x != b])); PR.update({i: m.predict(Z[i][4]) for i in blk[b]})
    MLK = []
    for e in (-.003, 0., .003): n = f"L{100*e:+.1f}%"; MLK.append(n); T[n] = [ml_cik(z, PR[i], e) - 2 * M for i, z in enumerate(Z)]
    f = lambda x: f"%{100*x:+.2f}"; ort = lambda x, k: np.average(x[k], weights=x.w) if len(x) else np.nan; dl = {d: T[(T.d == d) & (T.k == 0)] for d in ("secim", "sinav", "canli")}; kn = {d: T[(T.d == d) & (T.k == 1)] for d in ("secim", "sinav")}
    def h3(x, k): t = (x[k] * x.w).groupby(x.coin).sum().nlargest(3).index; return ort(x[~x.coin.isin(t)], k)
    L = ["# 🚪 Sorun sinyalde mi, çıkışta mı?", "", f"Seçim {len(dl['secim'])} · sınav {len(dl['sinav'])} · canlı {len(dl['canli'])} sinyal · rastgele giriş {len(kn['secim'])+len(kn['sinav'])} · spec `{H}` · masraf dahil", "", "## 1. Sinyal rastgeleden iyi mi?", "", "| | Sinyal (seçim) | Rastgele (seçim) | Sinyal (sınav) | Rastgele (sınav) | Canlı |", "|" + "---|" * 6]
    for n, g in (("60 dk'da +%5 gören", lambda x: f"%{100*np.average(x.mfe60 >= .05, weights=x.w):.0f}"), ("24 saatte +%5 gören", lambda x: f"%{100*np.average(x.mfe >= .05, weights=x.w):.0f}"), ("24 saatte +%10 gören", lambda x: f"%{100*np.average(x.mfe >= .1, weights=x.w):.0f}"), ("24 saatte −%5 gören", lambda x: f"%{100*np.average(x.mae <= -.05, weights=x.w):.0f}"), ("24 saat sonra (masrafsız)", lambda x: f(np.average(x.son, weights=x.w))), ("stop %6 hedef %10", lambda x: f(ort(x, "M2"))), ("stop %3 iz süren", lambda x: f(ort(x, "M1"))), ("kusursuz çıkış (tam tepede sat)", lambda x: f(ort(x, "kahin")))): L.append(f"| {n} | {g(dl['secim'])} | {g(kn['secim'])} | {g(dl['sinav'])} | {g(kn['sinav'])} | {g(dl['canli'])} |")
    W = sorted(KUR + MLK, key=lambda k: -ort(dl["secim"], k)); L += ["", "## 2. Çıkışlar", "", "| Çıkış | Seçim | Sınav | Sınav, en iyi 3 coin hariç | Canlı | Sınavda artıda | Rastgele girişte (sınav) |", "|" + "---|" * 7] + [f"| {ad(k)} | {f(ort(dl['secim'], k))} | {f(ort(dl['sinav'], k))} | {f(h3(dl['sinav'], k))} | {f(ort(dl['canli'], k))} | %{100*np.average(dl['sinav'][k] > 0, weights=dl['sinav'].w):.0f} | {f(ort(kn['sinav'], k))} |" for k in W]
    b = W[0]; mv = {d: np.average(np.where(x.gr == "hareketli", x.M2, x.M1), weights=x.w) for d, x in dl.items()}; L += ["", "Bugünkü karışık kuralımız (hareketli %6/%10, sessiz %3): " + " · ".join(f"{a} {f(mv[d])}" for a, d in (("seçim", "secim"), ("sınav", "sinav"), ("canlı", "canli")))]
    g = min(ort(dl["sinav"], b), ort(dl["canli"], b), h3(dl["sinav"], b)) > 0 and ort(dl["sinav"], b) > mv["sinav"] and ort(dl["canli"], b) > mv["canli"]; y = ort(dl["sinav"], b) >= mv["sinav"] + .0015 and ort(dl["canli"], b) >= mv["canli"] + .0015; L += ["", f"## Karar: {'GEÇTİ' if g else 'aday (bugünkünden iyi, ama kârlı değil)' if y else 'geçmedi'} — {ad(b)}", "", "Öğrenen çıkışın baktıkları: " + ", ".join(f"{n} %{100*v:.0f}" for v, n in sorted(zip(tam.feature_importance("gain") / max(tam.feature_importance("gain").sum(), 1e-9), ["sinyalden beri getiri", "tepeden düşüş", "tepe", "süre", "5 dk", "15 dk", "60 dk", "hacim 5", "hacim 15", "hacim 60", "alıcı 5", "alıcı 15", "oynaklık", "BTC 5", "BTC 60"]), reverse=True)[:6]), "", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]
    for gr in ("hareketli", "sessiz"): L.insert(-2, f"- {gr}: seçimde en iyi 3 → " + " · ".join(f"{ad(k)} (seçim {f(ort(x1, k))}, sınav {f(ort(x2, k))}, canlı {f(ort(x3, k))})" for x1, x2, x3 in [[dl[d][dl[d].gr == gr] for d in ("secim", "sinav", "canli")]] for k in sorted(KUR + MLK, key=lambda k: -ort(x1, k))[:3]))
    print("\n".join(L)); open(f"{HT.OUT}/hacim_cikis_akilli_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
