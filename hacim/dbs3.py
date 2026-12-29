# DBS-v3: direnç + magicma üst üste. python -m hacim.dbs3
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from hacim.dbs import ref, AG
from hacim.dbs2 import cik
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_dbs3.json", "rb").read()).hexdigest()[:12]; CK = ["A", "E", "R3", "K"]
def coin(a):
    k, d = a; d = d[~d.index.duplicated(keep="last")].sort_index(); d = d[d.c > 0]
    if len(d) < 24 * 150: return [], None
    D = tuple(d[s].values for s in "ohlc"); ix = d.index.values; G1 = d.resample("D").agg(AG).dropna(); m1, m2 = G1.c.rolling(121).mean(), G1.c.rolling(134).mean(); mu, ma = np.maximum(m1, m2), np.minimum(m1, m2); mu[m2.isna()] = np.nan; ma[m2.isna()] = np.nan; R = []; an = None
    for tf in ("1D", "4H"):
        g = G1 if tf == "1D" else d.resample("4h").agg(AG).dropna(); ad = 1 if tf == "1D" else 6; rh, rl, kk, _ = ref(g); M, m_ = ((mu, ma) if tf == "1D" else (x.shift(1).reindex(g.index.floor("D")).set_axis(g.index) for x in (mu, ma))); c, RH, RL, MM, Ma, K_ = g.c.values, rh.values, rl.values, M.values, m_.values, kk.values; hk = (g.qv / g.qv.rolling(14).mean().shift(1)).values; q24 = g.qv.rolling(ad).sum().values; onde = False; n = len(g)
        for i in range(40, n):
            if K_[i]: onde = c[i] <= RH[i]
            if not onde or not np.isfinite(MM[i]): continue
            U = max(RH[i], MM[i])
            if not (c[i] > U and (c[i - 5:i] <= np.fmax(RH[i], MM[i - 5:i])).all()): continue
            if q24[i] < 2e5 or i + 1 >= n: continue
            i0 = np.searchsorted(ix, g.index[i + 1].to_datetime64())
            if i0 >= len(ix): continue
            e = D[0][i0]; s1 = min(max(RL[i], .85 * e), .985 * e); s2 = min(max(.97 * min(RH[i], Ma[i]), .85 * e), .985 * e); hh = lambda s: D[1][i0:i0 + s].max() / e - 1 if i0 + s <= len(ix) else np.nan
            R.append((k, g.index[i], tf, abs(RH[i] / MM[i] - 1), hk[i], hh(24), hh(168), hh(720), D[2][i0:i0 + 168].min() / e - 1, cik(D, i0, e, .94 * e, 1.1 * e, 24), cik(D, i0, e, .92 * e, 1.25 * e, 168), cik(D, i0, e, s1, e + 3 * (e - s1), 720), cik(D, i0, e, s2, e + 3 * (e - s2), 720)))
        if tf == "1D" and np.isfinite(mu.iloc[-1]): an = dict(k=k, c=c[-1], rh=RH[-1], rl=RL[-1], mu=mu.iloc[-1], ma=ma.iloc[-1], onde=bool(onde), hk=d.qv.iloc[-24:].sum() / max(g.qv.iloc[-15:-1].mean(), 1), q=d.qv.iloc[-24:].sum(), g7=c[-1] / c[-8] - 1, tar=str(g.index[K_][-1].date()) if K_.any() else "")
    return R, an
def main():
    from gil.veri import panel
    kontrol(H, "DBS-v3"); t0 = time.time(); P = {k: d[["o", "h", "l", "c", "qv"]] for k, d in panel().items()}; Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]
    with ThreadPoolExecutor(12) as ex:
        for k, d in zip(ac, ex.map(lambda k: C.kl(k + "USDT", "1h", 1000), ac)):
            if d is not None: d = d[["o", "h", "l", "c", "qv"]]; P[k] = pd.concat([P[k], d]) if k in P else d
    X = [(k, d) for k, d in P.items() if k not in A.HARIC and k not in ("BTC", "KGST") and not (k.endswith("B") and 4 <= len(k) <= 7 and d.c.iloc[-1] > 5 and k not in {"ARB", "ORB", "COMB"})]
    with ProcessPoolExecutor(4) as ex: Z = list(ex.map(coin, X, chunksize=6))
    T = pd.DataFrame([r for z in Z for r in z[0]], columns=["coin", "t", "tf", "ara", "hk", "g1", "g7", "g30", "d7", *CK]); f = lambda x: f"%{100*x:+.2f}"; a, w = (T.t < "2026-01-01").values, (T.t >= "2026-01-01").values; Q = []
    L = ["# 🎯 Direnç ve magicma üst üste, ikisi birden kırılıyor", "", f"{len(X)} coin · {T.t.min():%m.%Y}–{T.t.max():%d.%m.%Y} · sınav 2026 · spec `{H}`", "", "| Zaman | Fark | Hacim | Adet ≤2025 / 2026 | 24s +%20 | 7g +%20 | 30g +%50 | 7g −%10 | A | E | R3 | K |", "|" + "---|" * 12]
    for tf in ("1D", "4H"):
        for lo, x in ((0, .03), (0, .05), (0, .10), (.15, 99)):
            for hk in (0, 1.5, 3, 5):
                m = ((T.tf == tf) & (T.ara >= lo) & (T.ara <= x) & (T.hk >= hk)).values; u, v = m & a, m & w; o = lambda q, e: f"%{100*(T[q][u]>=e).mean():.0f} / %{100*(T[q][v]>=e).mean():.0f}"
                if u.sum() < 10: continue
                L.append(f"| {tf} | {'>%15 (kıyas)' if lo else f'≤%{100*x:.0f}'} | ≥{hk} | {u.sum():,} / {v.sum():,} | {o('g1',.2)} | {o('g7',.2)} | {o('g30',.5)} | %{100*(T.d7[m]<=-.1).mean():.0f} | " + " | ".join(f"{f(T[q][u].mean())} / {f(T[q][v].mean())}" for q in CK) + " |")
                if not lo and u.sum() >= 60:
                    for q in CK: z = T[v].groupby("coin")[q].agg(["sum", "count"]).sort_values("sum").iloc[:-3]; Q.append((tf, x, hk, q, u.sum(), v.sum(), T[q][u].mean(), T[q][v].mean(), z["sum"].sum() / max(z["count"].sum(), 1), (T[q][m] > 0).mean()))
    Q.sort(key=lambda z: -z[6]); L += ["", "| Zaman | Fark | Hacim | Çıkış | n | Seçim | Sınav | En iyi 3 coin hariç | Artıda |", "|" + "---|" * 9] + [f"| {t} | ≤%{100*x:.0f} | ≥{h} | {q} | {n1} / {n2} | {f(p)} | {f(r)} | {f(s)} | %{100*y:.0f} |" for t, x, h, q, n1, n2, p, r, s, y in Q[:8]]; z = Q[0]; L += ["", f"## Karar: {'GEÇTİ' if z[6] > 0 and z[7] > 0 and z[8] > 0 and z[5] >= 30 else 'geçmedi'} ({len(Q)} birleşim) · iki dönemde de artıda: {sum(q[6] > 0 and q[7] > 0 and q[8] > 0 and q[5] >= 30 for q in Q)}", "", "Son örnekler (günlük, fark ≤%5, hacim ≥1,5):", ""]
    e = T[(T.tf == "1D") & (T.ara <= .05) & (T.hk >= 1.5)].sort_values("t").tail(14); L += [f"- {r.coin} {r.t:%d.%m.%Y}: hacim {r.hk:.1f} kat, 7g tepe %{100*r.g7:.0f}, 30g tepe %{100*r.g30:.0f}, 7g dip %{100*r.d7:.0f}" for r in e.itertuples()]
    S = [z[1] for z in Z if z[1] and z[1]["k"] in ac and z[1]["q"] >= 2e5]; W = []
    for s in S:
        U, lo = max(s["rh"], s["mu"]), min(s["rh"], s["ma"]); s["ara"] = abs(s["rh"] / s["mu"] - 1); s["uz"] = U / s["c"] - 1
        if s["onde"] and s["ara"] <= .15 and -.05 <= s["uz"] <= .25: W.append(s)
    L += ["", f"## Şu an bu kapıya yakın olanlar ({pd.Timestamp.now('UTC').tz_localize(None)+C.TR:%d.%m %H:%M}): {len(W)}", "", "| Coin | Midas | Fiyat | Günlük direnç | Magicma | İki çizgi farkı | İkisini geçmek için | Referans dibi | 24s hacim kat | Hacim $ | 7g |", "|" + "---|" * 11] + [f"| {s['k']} | {'✅' if s['k'] in HT.MIDAS else '—'} | {s['c']:.5g} | {s['rh']:.5g} | {s['ma']:.5g}–{s['mu']:.5g} | %{100*s['ara']:.0f} | {'GEÇTİ' if s['uz'] < 0 else '%%%.0f' % (100*s['uz'])} | {s['rl']:.5g} | {s['hk']:.1f} | {s['q']/1e6:.1f} mn | {100*s['g7']:+.0f}% |" for s in sorted(W, key=lambda s: s["uz"] + s["ara"])]
    L += ["", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_dbs3_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
