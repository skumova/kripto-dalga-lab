# GUNLUK-DIRENC-v1: python -m hacim.direnc
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_direnc.json", "rb").read()).hexdigest()[:12]; RL = ["T20", "T55", "PIV"]; N = lambda r: r * .996 - 1.004
def cik(o, h, l, c, i, R):
    g = o[i]; ilk = lambda m: int(np.flatnonzero(m)[0]) if m.any() else 10 ** 6; z = []
    for st, he, sr in ((.06, .10, 24), (.08, .25, 168), (.10, 99, 72)):
        HH, L = h[i:i + sr], l[i:i + sr]; x, y = ilk(L <= (1 - st) * g), ilk(HH >= (1 + he) * g); z.append(N(min((1 - st) * g, o[i + x]) / g if x <= y and x < 10 ** 6 else 1 + he if y < 10 ** 6 else c[min(i + sr - 1, len(c) - 1)] / g))
    HH, L = h[i:i + 240], l[i:i + 240]; tp = np.maximum.accumulate(np.r_[g, HH[:-1]]); sv = np.maximum(min(.97 * R, .995 * g), .85 * tp); x = ilk(L <= sv); f = N(min(sv[x], o[i + x]) / g if x < 10 ** 6 else c[min(i + 239, len(c) - 1)] / g); return [z[0], z[1], f, z[2]]
def coin(a):
    k, d = a; d = d[~d.index.duplicated(keep="last")].sort_index().asfreq("h"); d["c"] = d.c.ffill(limit=6)
    for s in "ohl": d[s] = d[s].fillna(d.c)
    d["qv"] = d.qv.fillna(0); d = d.dropna(subset=["c"])
    if len(d) < 24 * 70: return [], []
    d = d.asfreq("h").ffill(); g = d.resample("D").agg({"o": "first", "h": "max", "l": "min", "c": "last", "qv": "sum"}); hg, cg = g.h.values, g.c.values; n = len(g); T20 = g.h.rolling(20).max().shift(1).values; T55 = g.h.rolling(55, min_periods=50).max().shift(1).values; pv = np.array([i >= 3 and i + 3 < n and hg[i] == hg[i - 3:i + 4].max() for i in range(n)]); PIV = np.full(n, np.nan)
    for i in range(20, n):
        j = np.arange(max(0, i - 120), i - 3); q = hg[j][pv[j] & (hg[j] > cg[i - 1])]; PIV[i] = q.min() if len(q) else np.nan
    v20 = g.qv.rolling(20).mean().shift(1).values; gi = np.searchsorted(g.index.values, d.index.floor("D").values); o, h, l, c = (d[s].values for s in "ohlc"); q24 = d.qv.rolling(24).sum().values; R = []
    for r, S in zip(RL, (T20, T55, PIV)):
        L = S[gi]; sa = (c > L) & (np.r_[np.nan, c[:-1]] <= L); on = np.r_[np.nan, cg[:-1]][gi]; gu = (d.index.hour.values == 23) & (c > L) & (on <= L)
        for tip, m in (("saat", sa), ("gun", gu)):
            son = -999
            for i in np.flatnonzero(m):
                if i < 24 * 25 or i - son < 120 or q24[i] < 2e5 or i + 1 >= len(c) or d.index[i] < pd.Timestamp("2024-07-01"): continue
                son = i
                if i + 241 >= len(c): continue
                e = o[i + 1]; R.append((k, d.index[i], r, tip, q24[i] / max(v20[gi[i]], 1), 100 * (c[i] / L[i] - 1), h[i + 1:i + 25].max() / e - 1, h[i + 1:i + 169].max() / e - 1, l[i + 1:i + 169].min() / e - 1, *cik(o, h, l, c, i + 1, L[i])))
    B = [(k, g.index[i], g.h.values[i] >= T20[i], g.h.values[i] >= PIV[i], g.qv.values[i] / max(v20[i], 1)) for i in range(56, n) if g.h.values[i] / g.o.values[i] >= 1.3 and g.index[i] >= pd.Timestamp("2024-07-01") and g.qv.values[i] >= 2e5]
    ry = np.random.default_rng(len(d)).integers(24 * 60, len(d) - 242, 40) if len(d) > 24 * 72 else []; R += [(k, d.index[i], "rastgele", "saat", 1., 0., h[i + 1:i + 25].max() / o[i + 1] - 1, h[i + 1:i + 169].max() / o[i + 1] - 1, l[i + 1:i + 169].min() / o[i + 1] - 1, *cik(o, h, l, c, i + 1, .9 * o[i + 1])) for i in ry if q24[i] >= 2e5 and d.index[i] >= pd.Timestamp("2024-07-01")]; return R, B
def main():
    from gil.veri import panel
    kontrol(H, "GUNLUK-DIRENC-v1"); t0 = time.time(); P = {k: d[["o", "h", "l", "c", "qv"]] for k, d in panel().items()}; Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]
    with ThreadPoolExecutor(12) as ex:
        ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]
        for k, d in zip(ac, ex.map(lambda k: C.kl(k + "USDT", "1h", 1000), ac)):
            if d is not None: d = d[["o", "h", "l", "c", "qv"]]; P[k] = pd.concat([P[k], d]) if k in P else d
    btc = P["BTC"][~P["BTC"].index.duplicated()].c.resample("D").last(); zm = (btc > btc.ewm(span=50).mean()).shift(1); X = [(k, d) for k, d in P.items() if k not in ("BTC", "ETH", "BNB") and k not in A.HARIC and not (k.endswith("B") and 4 <= len(k) <= 7 and d.c.iloc[-1] > 5 and k not in {"ARB", "ORB", "COMB"})]
    with ProcessPoolExecutor(4) as ex: Z = list(ex.map(coin, X, chunksize=8))
    T = pd.DataFrame([r for z in Z for r in z[0]], columns=["coin", "t", "r", "tip", "hk", "ust", "g1", "g7", "dip7", "A", "E", "F", "G"]); B = pd.DataFrame([r for z in Z for r in z[1]], columns=["coin", "t", "T20", "PIV", "hk"]); ks = T.t.max() - pd.Timedelta(days=90); a, b = (T.t < ks - pd.Timedelta(days=7)).values, (T.t >= ks).values; T["zm"] = zm.reindex(T.t.dt.floor("D")).values; f = lambda x: f"%{100*x:+.2f}"
    L = ["# 🧱 Günlük direnci hacimle kıran coinler", "", f"{len(X)} coin (listeden çıkanlar dahil) · {T.t.min():%m.%Y}–{T.t.max():%d.%m.%Y} · sınav son 90 gün · spec `{H}`", "", "## Büyük yükselişlerin kaçı direnç kırdı?", "", f"Bir günde +%30 gören {len(B):,} coin-gün: 20 günlük tepeyi kıran %{100*B.T20.mean():.0f} · yakın günlük direnci kıran %{100*B.PIV.mean():.0f} · hacmi ≥3 kat %{100*(B.hk>=3).mean():.0f} · 20g tepe + hacim ≥3 kat %{100*(B['T20']&(B.hk>=3)).mean():.0f}", "", "## Direnci kıranların kaçı yükseldi?", "", "| Direnç | Kırılım | Hacim | Adet seçim / sınav | 24s'te +%20 | 7 günde +%20 | 7 günde +%50 | 7 günde −%10 | A | E | F | G |", "|" + "---|" * 12]; Q = []
    G = [("rastgele", "saat", 0)] + [(r, t, hk) for r in RL for t in ("saat", "gun") for hk in (0, 1, 3, 5, 10)]
    for r, t, hk in G:
        m = ((T.r == r) & (T.tip == t) & ((T.hk < 1) if hk == 0 and r != "rastgele" else (T.hk >= hk))).values; u, w = m & a, m & b; L.append(f"| {r} | {t} | {'<1' if hk == 0 and r != 'rastgele' else '≥%g' % hk} | {u.sum():,} / {w.sum():,} | %{100*(T.g1[u]>=.2).mean():.1f} / %{100*(T.g1[w]>=.2).mean():.1f} | %{100*(T.g7[u]>=.2).mean():.0f} / %{100*(T.g7[w]>=.2).mean():.0f} | %{100*(T.g7[u]>=.5).mean():.1f} / %{100*(T.g7[w]>=.5).mean():.1f} | %{100*(T.dip7[m]<=-.1).mean():.0f} | " + " | ".join(f"{f(T[q][u].mean())} / {f(T[q][w].mean())}" for q in "AEFG") + " |")
        if r != "rastgele" and hk and u.sum() >= 100:
            for q in "AEFG": z = T[w].groupby("coin")[q].agg(["sum", "size"]).sort_values("sum").iloc[:-3]; zi = (T.zm == True).values; Q.append((r, t, hk, q, u.sum(), w.sum(), T[q][u].mean(), T[q][w].mean(), z["sum"].sum() / max(z["size"].sum(), 1), T[q][m & zi].mean(), T[q][m & ~zi].mean()))
    Q.sort(key=lambda x: -x[6]); L += ["", "## Seçimde en iyi 8", "", "| Direnç | Kırılım | Hacim | Çıkış | n | Seçim | Sınav | Sınav, en iyi 3 coin hariç | BTC 50g ort. üstünde | altında |", "|" + "---|" * 10] + [f"| {r} | {t} | ≥{hk} | {q} | {n1} / {n2} | {f(x)} | {f(y)} | {f(z)} | {f(p)} | {f(s)} |" for r, t, hk, q, n1, n2, x, y, z, p, s in Q[:8]]; x = Q[0]; L += ["", f"## Karar: {'GEÇTİ' if x[6] > 0 and x[7] > 0 and x[8] > 0 and x[5] >= 50 else 'geçmedi'} ({len(Q)} birleşim)", "", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_direnc_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
