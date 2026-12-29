# DBS-GIRIS-v1: en iyi giriş yeri ve zamanı. python -m hacim.giris
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from hacim.dbs import ref, AG
from hacim.dbs2 import cik
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_giris.json", "rb").read()).hexdigest()[:12]; CK = ["R3", "K5", "E", "A", "T"]; GR = ["KAPIDA", "AN", "SAAT", "SAAT-H", "SAAT-H3", "GUN", "GUN-H3", "ONAY", "DONUS", "DONUS-H3", "GERI5"]
def iz(D, i0, e, st):
    o, h, l, c = (x[i0:i0 + 720] for x in D)
    if len(c) < 720: return np.nan
    tp = np.maximum.accumulate(np.r_[e, h[:-1]]); sv = np.where(tp >= 1.1 * e, np.maximum(st, .9 * tp), st); p = np.flatnonzero(l <= sv); return ((min(sv[p[0]], o[p[0]]) if len(p) else c[-1]) / e) * .996 - 1.004
def coin(a):
    k, d = a; d = d[~d.index.duplicated(keep="last")].sort_index(); d = d[d.c > 0]
    if len(d) < 24 * 60: return []
    D = tuple(d[s].values for s in "ohlc"); o, h, l, c = D; g = d.resample("D").agg(AG).dropna(); m = pd.concat([g.c.rolling(121).mean(), g.c.rolling(134).mean()], axis=1); mu = m.max(axis=1, skipna=False).shift(1).values; rh, rl, kk, _ = ref(g); kk = np.flatnonzero(kk.values); v14 = g.qv.rolling(14).mean().shift(1).values; q24 = d.qv.rolling(24).sum().values; gi = g.index.get_indexer(d.index.floor("D")); bas = np.searchsorted(d.index.values, g.index.values); n = len(c); R = []
    for x, j in enumerate(kk):
        if j < 35: continue
        RH, RL = rh.values[j], rl.values[j]; son = kk[x + 1] if x + 1 < len(kk) else len(g); a0 = bas[j + 1] if j + 1 < len(g) else n; a1 = bas[son] if son < len(g) else n
        if a0 >= n: continue
        s = slice(a0, a1); P = {}; f = lambda M: a0 + int(np.flatnonzero(M)[0]) if M.any() else None
        ih = f(h[s] >= RH); hk = q24[s] / np.maximum(v14[gi[s]], 1); z = f((h[s] >= .99 * RH) & (c[s] < RH))
        if z is not None and (ih is None or z < ih): P["KAPIDA"] = (z + 1, None)
        if ih is not None: P["AN"] = (ih, max(RH, o[ih]))
        for ad, e_ in (("SAAT", 0), ("SAAT-H", 1.5), ("SAAT-H3", 3)):
            z = f((c[s] > RH) & (hk >= e_)); ilk = f(c[s] > RH)
            if z is not None and z - ilk <= 72: P[ad] = (z + 1, None)
        gd = np.flatnonzero(g.c.values[j + 1:son] > RH)
        if len(gd):
            q = j + 1 + gd[0]; b = bas[q + 1] if q + 1 < len(g) else n; H3 = g.qv.values[q] >= 3 * v14[q]; P["GUN"] = (b, None)
            if H3: P["GUN-H3"] = (b, None)
            if q + 2 < len(g) and g.c.values[q + 1] > g.c.values[q]: P["ONAY"] = (bas[q + 2], None)
            for ad, lim, gun, u in (("DONUS", RH, 5, True), ("DONUS-H3", RH, 5, H3), ("GERI5", .95 * g.c.values[q], 3, True)):
                w = np.flatnonzero(l[b:b + 24 * gun] <= lim)
                if u and len(w): P[ad] = (b + w[0], min(lim, o[b + w[0]]))
        for ad, (i, e) in P.items():
            lim = e is not None
            if i >= n or q24[i - 1] < 2e5: continue
            e = e if lim else o[i]; i1 = i + 1 if lim else i; st = min(max(RL, .85 * e), .985 * e); s5 = min(max(.95 * RH, .85 * e), .985 * e); M_ = mu[gi[i]]; hh = lambda t: h[i1:i1 + t].max() / e - 1 if i1 + t <= n else np.nan
            R.append((k, d.index[min(i, n - 1)], ad, "yok" if not np.isfinite(M_) else "magicma üstünde" if RH > M_ else "magicma altında", 100 * (e / RH - 1), d.index[i].hour, hh(168), hh(720), cik(D, i1, e, st, e + 3 * (e - st), 720), cik(D, i1, e, s5, e + 3 * (e - s5), 720), cik(D, i1, e, .92 * e, 1.25 * e, 168), cik(D, i1, e, .94 * e, 1.1 * e, 24), iz(D, i1, e, st)))
    return R
def main():
    from gil.veri import panel
    kontrol(H, "DBS-GIRIS-v1"); t0 = time.time(); P = {k: d[["o", "h", "l", "c", "qv"]] for k, d in panel().items()}; Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]
    with ThreadPoolExecutor(12) as ex:
        for k, d in zip(ac, ex.map(lambda k: C.kl(k + "USDT", "1h", 1000), ac)):
            if d is not None: d = d[["o", "h", "l", "c", "qv"]]; P[k] = pd.concat([P[k], d]) if k in P else d
    b = P["BTC"]; b = b[~b.index.duplicated(keep="last")].sort_index().c.resample("D").last(); bm = (b > b.ewm(span=50).mean()).shift(1, fill_value=False); X = [(k, d) for k, d in P.items() if k not in A.HARIC and k not in ("BTC", "KGST") and not (k.endswith("B") and 4 <= len(k) <= 7 and d.c.iloc[-1] > 5 and k not in {"ARB", "ORB", "COMB"})]
    with ProcessPoolExecutor(4) as ex: Z = list(ex.map(coin, X, chunksize=6))
    T = pd.DataFrame([r for z in Z for r in z], columns=["coin", "t", "gr", "yer", "uz", "sa", "g7", "g30", *CK]); f = lambda x: f"%{100*x:+.2f}"; a, w = (T.t < "2026-01-01").values, (T.t >= "2026-01-01").values; BM = bm.reindex(T.t.dt.floor("D")).fillna(False).values; Q = []
    L = ["# ⏱️ En iyi giriş yeri ve zamanı", "", f"{len(X)} coin · {T.t.min():%m.%Y}–{T.t.max():%d.%m.%Y} · sınav 2026 · spec `{H}`", ""]
    for yr in ("magicma üstünde", "magicma altında", "hepsi"):
        L += [f"## Direnç {yr}" if yr != "hepsi" else "## Hepsi", "", "| Giriş | Adet ≤2025 / 2026 | Girişte dirence göre | 30g +%50 | R3 | K5 | E | A | T | BTC 50g üstü / altı (R3) |", "|" + "---|" * 10]
        for gr in GR:
            m = ((T.gr == gr) & ((T.yer == yr) if yr != "hepsi" else True)).values; u, v = m & a, m & w
            if u.sum() < 20: continue
            L.append(f"| {gr} | {u.sum():,} / {v.sum():,} | %{T.uz[m].median():+.1f} | %{100*(T.g30[u]>=.5).mean():.0f} / %{100*(T.g30[v]>=.5).mean():.0f} | " + " | ".join(f"{f(T[q][u].mean())} / {f(T[q][v].mean())}" for q in CK) + f" | {f(T.R3[m&BM].mean())} / {f(T.R3[m&~BM].mean())} |")
            for q in CK: z = T[v].groupby("coin")[q].agg(["sum", "count"]).sort_values("sum").iloc[:-3]; Q.append((gr, yr, q, u.sum(), v.sum(), T[q][u].mean(), T[q][v].mean(), z["sum"].sum() / max(z["count"].sum(), 1), (T[q][m] > 0).mean(), T[q][m].median()))
        L.append("")
    Q = sorted([q for q in Q if q[3] >= 100], key=lambda q: -q[5]); ok = lambda q: q[5] > 0 and q[6] > 0 and q[7] > 0 and q[4] >= 50; bs = "| Giriş | Yer | Çıkış | n | ≤2025 | 2026 | 2026, en iyi 3 coin hariç | Artıda | Ortanca |"; sat = lambda q: f"| {q[0]} | {q[1]} | {q[2]} | {q[3]:,} / {q[4]:,} | {f(q[5])} | {f(q[6])} | {f(q[7])} | %{100*q[8]:.0f} | {f(q[9])} |"
    L += ["## Seçimde en iyi 10", "", bs, "|" + "---|" * 9, *map(sat, Q[:10]), "", f"## Karar: {'GEÇTİ' if ok(Q[0]) else 'geçmedi'} ({len(Q)} birleşim) · iki dönemde de artıda olanlar: {sum(map(ok, Q))}", "", bs, "|" + "---|" * 9, *map(sat, sorted(filter(ok, Q), key=lambda q: -min(q[5], q[7]))[:12]), "", "## Kırılışın saati (SAAT girişi, TR; hepsi)", "", "| Saat | Adet | 7g +%20 | R3 ≤2025 / 2026 | E ≤2025 / 2026 |", "|---|---|---|---|---|"]
    m0 = (T.gr == "SAAT").values; S_ = ((T.sa + 3) % 24).values
    for s0 in range(0, 24, 4): m = m0 & (S_ >= s0) & (S_ < s0 + 4); L.append(f"| {s0:02d}-{s0+4:02d} | {m.sum():,} | %{100*(T.g7[m]>=.2).mean():.0f} | {f(T.R3[m&a].mean())} / {f(T.R3[m&w].mean())} | {f(T.E[m&a].mean())} / {f(T.E[m&w].mean())} |")
    L += ["", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_giris_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
