# DBS-v2: yeni açılan direncin ilk hacimli kırılışı. python -m hacim.dbs2
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from hacim.dbs import ref, AG
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_dbs2.json", "rb").read()).hexdigest()[:12]; N = lambda r: r * .996 - 1.004; CK = ["A", "E", "R", "MG"]; YR = ["hepsi", "altında", "üstünde", "birlikte"]
def cik(D, i0, e, st, he, sr):
    o, h, l, c = (x[i0:i0 + sr] for x in D)
    if len(c) < sr: return np.nan
    p, q = np.flatnonzero(l <= st), np.flatnonzero(h >= he); p, q = p[0] if len(p) else 10 ** 6, q[0] if len(q) else 10 ** 6; return N(min(st, o[p] if p else st) / e if p <= q and p < 10 ** 6 else he / e if q < 10 ** 6 else c[-1] / e)
def coin(a):
    k, d = a; d = d[~d.index.duplicated(keep="last")].sort_index(); d = d[d.c > 0]
    if len(d) < 24 * 60: return [], [], None
    D = tuple(d[s].values for s in "ohlc"); ix = d.index.values; G1 = d.resample("D").agg(AG).dropna(); m1, m2 = G1.c.rolling(121).mean(), G1.c.rolling(134).mean(); mu, ma = np.maximum(m1, m2), np.minimum(m1, m2); mu[m2.isna()] = np.nan; ma[m2.isna()] = np.nan; R, MT, an = [], [], {}
    for tf in ("1D", "4H"):
        g = G1 if tf == "1D" else d.resample("4h").agg(AG).dropna(); ad = 1 if tf == "1D" else 6; rh, rl, kk, yon = ref(g); M, Ma = ((mu, ma) if tf == "1D" else (x.shift(1).reindex(g.index.floor("D")).set_axis(g.index) for x in (mu, ma))); c, l = g.c.values, g.l.values; RH, RL, MM = rh.values, rl.values, M.values; hk = (g.qv / g.qv.rolling(14).mean().shift(1)).values; q24 = g.qv.rolling(ad).sum().values; bek = False; ac_ = -1; n = len(g); son = None
        for i in range(34, n):
            if kk.values[i]: bek = c[i] <= RH[i]; ac_ = i; continue
            if not bek or not c[i] > RH[i]: continue
            bek = False; son = i
            if q24[i] < 2e5 or i + 1 >= n: continue
            mm = MM[i]; yer = "yok" if not np.isfinite(mm) else "altında" if c[i] < mm / 1.10 else "üstünde" if c[i] > mm and c[i - 1] > mm else "birlikte" if c[i] > mm else "yakın"
            i0 = np.searchsorted(ix, g.index[i + 1].to_datetime64())
            if i0 >= len(ix): continue
            for gi in ("hemen", "donus"):
                j0, e = i0, D[0][i0]
                if gi == "donus":
                    w = D[2][i0:i0 + 240 // (6 if ad == 6 else 1)]; z = np.flatnonzero(w <= RH[i])
                    if not len(z): continue
                    j0 = i0 + z[0]; e = min(RH[i], D[0][j0]); j0 += 1
                    if j0 >= len(ix): continue
                st = max(RL[i], .85 * e); st = min(st, .985 * e); rk = e - st; he = {"A": 1.1 * e, "E": 1.25 * e, "R": e + 2 * rk, "MG": mm if np.isfinite(mm) and mm > 1.03 * e else e + 3 * rk}; r = [cik(D, j0, e, *q) for q in ((.94 * e, he["A"], 24), (.92 * e, he["E"], 168), (st, he["R"], 336), (st, he["MG"], 720))]; hh = lambda s: D[1][j0:j0 + s].max() / e - 1 if j0 + s <= len(ix) else np.nan
                R.append((k, g.index[i], tf, gi, yer, hk[i], (i - ac_) / ad, yon.values[i], hh(24), hh(168), hh(720), D[2][j0:j0 + 168].min() / e - 1, *r))
        an[tf] = dict(c=c[-1], rh=RH[-1], rl=RL[-1], bek=bool(bek), kir=(n - 1 - son) if son is not None and son >= ac_ else None, hk=hk[son] if son is not None else np.nan, mu=mu.iloc[-1], ma=ma.iloc[-1], q=q24[-1 - ad] if n > ad + 1 else 0)
    c, lo, hi, MU, MA = G1.c.values, G1.l.values, G1.h.values, mu.shift(1).values, ma.shift(1).values
    for i in range(140, len(G1) - 8):
        if not np.isfinite(MU[i]) or G1.qv.values[i] < 2e5: continue
        us, al = (c[i - 5:i] > MU[i - 5:i]).all(), (c[i - 5:i] < MA[i - 5:i]).all(); t = "destek" if us and lo[i] <= 1.02 * MU[i] else "direnç" if al and hi[i] >= .98 * MA[i] else "rastgele üstte" if us and i % 7 == 0 else "rastgele altta" if al and i % 7 == 0 else None
        if t: MT.append((k, G1.index[i], t, c[i] > MU[i] if us else c[i] > MA[i], c[i + 7] / c[i] - 1, hi[i + 1:i + 8].max() / c[i] - 1, lo[i + 1:i + 8].min() / c[i] - 1))
    return R, MT, (k, an)
def main():
    from gil.veri import panel
    kontrol(H, "DBS-v2"); t0 = time.time(); P = {k: d[["o", "h", "l", "c", "qv"]] for k, d in panel().items()}; Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]
    with ThreadPoolExecutor(12) as ex:
        for k, d in zip(ac, ex.map(lambda k: C.kl(k + "USDT", "1h", 1000), ac)):
            if d is not None: d = d[["o", "h", "l", "c", "qv"]]; P[k] = pd.concat([P[k], d]) if k in P else d
    X = [(k, d) for k, d in P.items() if k not in A.HARIC and k != "BTC" and not (k.endswith("B") and 4 <= len(k) <= 7 and d.c.iloc[-1] > 5 and k not in {"ARB", "ORB", "COMB"})]
    with ProcessPoolExecutor(4) as ex: Z = list(ex.map(coin, X, chunksize=6))
    T = pd.DataFrame([r for z in Z for r in z[0]], columns=["coin", "t", "tf", "gi", "yer", "hk", "yas", "yon", "g1", "g7", "g30", "d7", *CK]); MT = pd.DataFrame([r for z in Z for r in z[1]], columns=["coin", "t", "tip", "tut", "g7", "h7", "l7"]); f = lambda x: f"%{100*x:+.2f}"; a, w = (T.t < "2026-01-01").values, (T.t >= "2026-01-01").values
    L = ["# 🧭 Yeni açılan direncin ilk hacimli kırılışı", "", f"{len(X)} coin · {T.t.min():%m.%Y}–{T.t.max():%d.%m.%Y} · sınav 2026 · spec `{H}`", "", "## Magicma destek / direnç mi? (günlük, sonraki 7 gün)", "", "| Durum | Adet | O gün tuttu | 7 gün sonra ort. | ortanca | 7 günde +%10 gören | −%10 gören |", "|---|---|---|---|---|---|---|"]
    for t in ("destek", "rastgele üstte", "direnç", "rastgele altta"): m = MT[MT.tip == t]; L.append(f"| {t} | {len(m):,} | {'%%%.0f' % (100*(m.tut if t == 'destek' else ~m.tut.astype(bool)).mean()) if t in ('destek','direnç') else '—'} | {f(m.g7.mean())} | {f(m.g7.median())} | %{100*(m.h7>=.1).mean():.0f} | %{100*(m.l7<=-.1).mean():.0f} |")
    for t, u, ad in (("destek", True, "destek tutunca"), ("destek", False, "destek kırılınca"), ("direnç", True, "direnç aşılınca"), ("direnç", False, "dirençten dönünce")): m = MT[(MT.tip == t) & (MT.tut == u)]; L.append(f"| {ad} | {len(m):,} | — | {f(m.g7.mean())} | {f(m.g7.median())} | %{100*(m.h7>=.1).mean():.0f} | %{100*(m.l7<=-.1).mean():.0f} |")
    L += ["", "## Hacimli ilk kırılış sonrası", "", "| Zaman | Hacim | Magicma | Adet ≤2025 / 2026 | 24s +%20 | 7g +%20 | 30g +%50 | 7g −%10 | A | E | R | MG |", "|" + "---|" * 12]; Q = []
    for tf in ("1D", "4H"):
        for gi in ("hemen", "donus"):
            for hk in (0, 1.5, 3, 5):
                for yr in YR:
                    m = ((T.tf == tf) & (T.gi == gi) & (T.hk >= hk) & ((T.yer == yr) if yr != "hepsi" else True)).values; u, v = m & a, m & w; o = lambda q, e: f"%{100*(T[q][u]>=e).mean():.0f} / %{100*(T[q][v]>=e).mean():.0f}"
                    if u.sum() < 30: continue
                    if gi == "hemen" and (yr == "hepsi" or hk == 3): L.append(f"| {tf} | ≥{hk} | {yr} | {u.sum():,} / {v.sum():,} | {o('g1',.2)} | {o('g7',.2)} | {o('g30',.5)} | %{100*(T.d7[m]<=-.1).mean():.0f} | " + " | ".join(f"{f(T[q][u].mean())} / {f(T[q][v].mean())}" for q in CK) + " |")
                    for q in CK:
                        z = T[v].groupby("coin")[q].agg(["sum", "count"]).sort_values("sum").iloc[:-3]; Q.append((tf, gi, hk, yr, q, u.sum(), v.sum(), T[q][u].mean(), T[q][v].mean(), z["sum"].sum() / max(z["count"].sum(), 1), (T[q][m] > 0).mean(), T[q][m].median()))
    n_ = len(Q); Q = sorted([x for x in Q if x[5] >= 100], key=lambda x: -x[7]); L += ["", "## Seçimde en iyi 10", "", "| Zaman | Giriş | Hacim | Magicma | Çıkış | n | Seçim | Sınav | Sınav, en iyi 3 coin hariç | Artıda | Ortanca |", "|" + "---|" * 11] + [f"| {tf} | {gi} | ≥{hk} | {yr} | {q} | {n1:,} / {n2:,} | {f(x)} | {f(y)} | {f(z)} | %{100*p:.0f} | {f(o)} |" for tf, gi, hk, yr, q, n1, n2, x, y, z, p, o in Q[:10]]; x = Q[0]; L += ["", f"## Karar: {'GEÇTİ' if x[7] > 0 and x[8] > 0 and x[9] > 0 and x[6] >= 50 else 'geçmedi'} ({len(Q)} birleşim) · ikisi de artıda olan: {sum(q[7] > 0 and q[8] > 0 and q[9] > 0 and q[6] >= 50 for q in Q)}", ""]
    S = [z[2] for z in Z if z[2] and z[2][0] in ac]; me = lambda k: "✅" if k in HT.MIDAS else "—"; L += ["## Şu an: yeni hacimli kırılış (hacim ≥3 kat; günlükte son 3 gün, 4 saatlikte son 24 saat)", "", "| Coin | Midas | Zaman | Fiyat | Kırdığı direnç | Dip | Hacim kat | Magicma |", "|---|---|---|---|---|---|---|---|"]
    for tf, son in (("1D", 3), ("4H", 6)):
        for k, n in S:
            z = n[tf]
            if z["kir"] is not None and z["kir"] <= son and z["hk"] >= 3 and z["c"] > z["rh"] and z["q"] >= 2e5: L.append(f"| {k} | {me(k)} | {tf} | {z['c']:.5g} | {z['rh']:.5g} | {z['rl']:.5g} | {z['hk']:.1f} | {'üstünde' if z['c'] > z['mu'] else 'altında'} ({100*(z['mu']/z['c']-1):+.0f}%) |")
    L += ["", "## Kapıda bekleyenler: yeni direnç önünde, %3'ten yakın (Midas)", "", "| Coin | Zaman | Fiyat | Direnç | Uzaklık | Magicma |", "|---|---|---|---|---|---|"]
    for tf in ("1D", "4H"):
        for k, n in sorted(S, key=lambda z: z[1][tf]["rh"] / z[1][tf]["c"]):
            z = n[tf]
            if z["bek"] and 0 <= z["rh"] / z["c"] - 1 <= .03 and z["q"] >= 5e5 and k in HT.MIDAS: L.append(f"| {k} | {tf} | {z['c']:.5g} | {z['rh']:.5g} | %{100*(z['rh']/z['c']-1):.1f} | {100*(z['mu']/z['c']-1):+.0f}% |")
    for k in ("PHA", "BARD"): L += ["", f"{k}: " + str({tf: {q: (round(float(v), 5) if isinstance(v, float) else v) for q, v in dict(S)[k][tf].items()} for tf in ("1D", "4H")})]
    L += ["", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_dbs2_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
