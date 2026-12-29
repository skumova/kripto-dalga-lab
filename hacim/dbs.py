# DBS-v1: referans mum + magicma. python -m hacim.dbs
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_dbs.json", "rb").read()).hexdigest()[:12]; N = lambda r: r * .996 - 1.004; AG = {"o": "first", "h": "max", "l": "min", "c": "last", "qv": "sum"}; SG = ["DBS", "DBS+M", "DBS+M+H", "DBS+M+BTC", "M", "rastgele"]; CK = ["S", "SM", "A", "E"]
def ref(g):
    f = g.c.rolling(9).mean() - g.c.rolling(34).mean(); y = np.sign(f); k = (y != y.shift(1)) & f.notna() & f.shift(1).notna() & (y != 0); return g.h.where(k).ffill(), g.l.where(k).ffill(), k, y
def coin(a):
    k, d, bm = a; d = d[~d.index.duplicated(keep="last")].sort_index(); d = d[d.c > 0]
    if len(d) < 24 * 60: return [], None
    G1 = d.resample("D").agg(AG).dropna(); m1, m2 = G1.c.rolling(121).mean(), G1.c.rolling(134).mean(); mu, ma = pd.concat([m1, m2], axis=1).max(axis=1, skipna=False), pd.concat([m1, m2], axis=1).min(axis=1, skipna=False); R = []; an = {}
    for tf in ("1D", "4H"):
        g = G1 if tf == "1D" else d.resample("4h").agg(AG).dropna(); rh, rl, kk, _ = ref(g); M = (mu if tf == "1D" else mu.shift(1).reindex(g.index.floor("D")).set_axis(g.index)); B = bm.reindex(g.index.floor("D")).fillna(False).values; hk = g.qv / g.qv.rolling(14).mean().shift(1); q24 = g.qv.rolling(1 if tf == "1D" else 6).sum().values; c, o, h, l = (g[s].values for s in "cohl"); RH, RL, MM = rh.values, rl.values, M.values; ust = c > RH; once = np.r_[False, ust[:-1]]; ys = kk.values
        mb = c > MM; mo = np.r_[False, mb[:-1]] | ~np.isfinite(np.r_[np.nan, MM[:-1]]); il = ust & (~once | np.r_[False, ys[1:] & False]); kir = il; s = {"DBS": kir, "DBS+M": ust & mb & ~(once & np.r_[False, mb[:-1]]), "M": mb & ~mo}; s["DBS+M+H"] = s["DBS+M"] & (hk.values >= 1.5); s["DBS+M+BTC"] = s["DBS+M"] & B; r_ = np.random.default_rng(len(g)).random(len(g)); s["rastgele"] = r_ < (.02 if tf == "1D" else .004); ad = 1 if tf == "1D" else 6; n = len(g)
        for sn in SG:
            for cx in CK:
                bos = -1
                for i in np.flatnonzero(s[sn] & (q24 >= 2e5) & np.isfinite(RL)):
                    if i <= bos or i + 1 >= n or i < 34: continue
                    if sn in ("M",) and not np.isfinite(MM[i]): continue
                    e = o[i + 1]
                    if cx in "SSM" and cx in ("S", "SM"):
                        j = i + 1
                        while j < n and not (c[j] < RL[j] or (cx == "SM" and np.isfinite(MM[j]) and c[j] < MM[j])): j += 1
                        acik = j >= n - 1; x = c[-1] if acik else o[j + 1]; r = N(x / e); bos = j
                    else:
                        st, he, sr = ((.06, .10, 1) if cx == "A" else (.08, .25, 7)); w = d[(d.index >= g.index[i + 1])].iloc[:24 * sr] if False else None; i0 = np.searchsorted(d.index.values, g.index[i + 1].to_datetime64()); hh, ll, oo, cc = d.h.values[i0:i0 + 24 * sr], d.l.values[i0:i0 + 24 * sr], d.o.values[i0:i0 + 24 * sr], d.c.values[i0:i0 + 24 * sr]
                        if len(hh) < 24 * sr: continue
                        p, q = np.flatnonzero(ll <= (1 - st) * e), np.flatnonzero(hh >= (1 + he) * e); p, q = p[0] if len(p) else 10 ** 6, q[0] if len(q) else 10 ** 6; r = N(min(1 - st, oo[p] / e) if p <= q and p < 10 ** 6 else 1 + he if q < 10 ** 6 else cc[-1] / e); bos = i + ad * sr; acik = False
                    t30 = h[i + 1:i + 1 + 30 * ad].max() / e - 1; t7 = h[i + 1:i + 1 + 7 * ad].max() / e - 1; R.append((k, g.index[i], tf, sn, cx, r, t7, t30, l[i + 1:i + 1 + 7 * ad].min() / e - 1, acik))
        an[tf] = dict(ust=bool(ust[-1]), rh=RH[-1], rl=RL[-1], c=c[-1], mu=mu.iloc[-1], ma=ma.iloc[-1], hk=float(hk.iloc[-2:].max()), yas=int(np.argmax(~ust[::-1])) if not ust.all() else len(ust), q=q24[-2] if n > 2 else 0)
    return R, (k, an)
def main():
    from gil.veri import panel
    kontrol(H, "DBS-v1"); t0 = time.time(); P = {k: d[["o", "h", "l", "c", "qv"]] for k, d in panel().items()}; Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]
    with ThreadPoolExecutor(12) as ex:
        for k, d in zip(ac, ex.map(lambda k: C.kl(k + "USDT", "1h", 1000), ac)):
            if d is not None: d = d[["o", "h", "l", "c", "qv"]]; P[k] = pd.concat([P[k], d]) if k in P else d
    b = P["BTC"]; b = b[~b.index.duplicated(keep="last")].sort_index().c.resample("D").last(); bm = ((b > b.rolling(121).mean()) & (b > b.rolling(134).mean())).shift(1, fill_value=False); X = [(k, d, bm) for k, d in P.items() if k not in A.HARIC and not (k.endswith("B") and 4 <= len(k) <= 7 and d.c.iloc[-1] > 5 and k not in {"ARB", "ORB", "COMB"})]; print(len(X), f"{time.time()-t0:.0f} sn", flush=True)
    with ProcessPoolExecutor(4) as ex: Z = list(ex.map(coin, X, chunksize=6))
    T = pd.DataFrame([r for z in Z for r in z[0]], columns=["coin", "t", "tf", "sn", "ck", "net", "t7", "t30", "d7", "acik"]); f = lambda x: f"%{100*x:+.2f}"; T.to_pickle("/tmp/dbs.pkl"); a, w = (T.t < "2026-01-01").values, (T.t >= "2026-01-01").values; BM = bm.reindex(T.t.dt.floor("D")).fillna(False).values
    L = ["# 🧭 Referans mum + magicma sistemi", "", f"{len(X)} coin · {T.t.min():%m.%Y}–{T.t.max():%d.%m.%Y} · sınav 2026 · spec `{H}` · {time.time()-t0:.0f} sn · BTC şu an magicma {'üstünde' if bm.iloc[-1] else 'altında'}", "", "## Kıranlar yükseliyor mu? (girişten sonra görülen tepe)", "", "| Zaman | Sinyal | Adet ≤2025 / 2026 | 7 günde +%20 | 30 günde +%20 | 30 günde +%50 | 7 günde −%10 |", "|---|---|---|---|---|---|---|"]
    for tf in ("1D", "4H"):
        for s in SG: m = ((T.tf == tf) & (T.sn == s) & (T.ck == "A")).values; L.append(f"| {tf} | {s} | {(m&a).sum():,} / {(m&w).sum():,} | " + " | ".join(f"%{100*(T[q][m&a]>=e).mean():.0f} / %{100*(T[q][m&w]>=e).mean():.0f}" for q, e in (("t7", .2), ("t30", .2), ("t30", .5))) + f" | %{100*(T.d7[m]<=-.1).mean():.0f} |")
    L += ["", "## İşlem sonucu (ortalama net, ≤2025 / 2026)", "", "| Zaman | Sinyal | S: referans dibi | SM: dip ya da magicma | A: 6/10 24s | E: 8/25 7g |", "|---|---|---|---|---|---|"]; Q = []
    for tf in ("1D", "4H"):
        for s in SG:
            r = []
            for cx in CK:
                m = ((T.tf == tf) & (T.sn == s) & (T.ck == cx)).values; u, v = m & a, m & w; x, y = T.net[u].mean(), T.net[v].mean(); r.append(f"{f(x)} / {f(y)}"); z = T[v].groupby("coin").net.agg(["sum", "size"]).sort_values("sum").iloc[:-3]
                if u.sum() >= 100: Q.append(dict(tf=tf, s=s, ck=cx, n1=u.sum(), n2=v.sum(), x=x, y=y, h=z["sum"].sum() / max(z["size"].sum(), 1), art=(T.net[m] > 0).mean(), med=T.net[m].median(), bu=T.net[m & BM].mean(), ba=T.net[m & ~BM].mean(), yil=T[m].groupby(T.t[m].dt.year).net.mean()))
            L.append(f"| {tf} | {s} | " + " | ".join(r) + " |")
    R0 = {(q["tf"], q["ck"]): q for q in Q if q["s"] == "rastgele"}; QQ = sorted([q for q in Q if q["s"] != "rastgele"], key=lambda q: -q["x"]); L += ["", "## Seçimde en iyi 8", "", "| Zaman | Sinyal | Çıkış | n | Seçim | Sınav | Sınav, en iyi 3 coin hariç | Rastgele sınav | Artıda | Ortanca | BTC magicma üstü / altı | Yıl yıl |", "|" + "---|" * 12]
    for q in QQ[:8]: L.append(f"| {q['tf']} | {q['s']} | {q['ck']} | {q['n1']:,} / {q['n2']:,} | {f(q['x'])} | {f(q['y'])} | {f(q['h'])} | {f(R0[(q['tf'],q['ck'])]['y'])} | %{100*q['art']:.0f} | {f(q['med'])} | {f(q['bu'])} / {f(q['ba'])} | " + " ".join(f"{str(k)[2:]}:{100*v:+.1f}" for k, v in q["yil"].items()) + " |")
    q = QQ[0]; ok = q["x"] > 0 and q["y"] > 0 and q["h"] > 0 and q["n2"] >= 50 and q["y"] > R0[(q["tf"], q["ck"])]["y"]; L += ["", f"## Karar: {'GEÇTİ' if ok else 'geçmedi'} ({len(QQ)} birleşim)", ""]
    S = [z[1] for z in Z if z[1] and z[1][0] in ac]; v = [(k, an) for k, an in S if an["1D"]["ust"] and an["1D"]["mu"] == an["1D"]["mu"] and an["1D"]["c"] > an["1D"]["mu"] and an["4H"]["ust"] and an["1D"]["q"] >= 2e5]; L += [f"## Şu an günlük + 4 saatlik direncin ve magicma'nın üstünde: {len(v)} / {len(S)}", "", "| Coin | Midas | Fiyat | Günlük direnç | Destek | Magicma | Kaç gündür üstünde | Hacim kat |", "|---|---|---|---|---|---|---|---|"] + [f"| {k} | {'✅' if k in HT.MIDAS else '—'} | {n['1D']['c']:.5g} | {n['1D']['rh']:.5g} | {n['1D']['rl']:.5g} | {n['1D']['mu']:.5g} | {n['1D']['yas']} | {n['1D']['hk']:.1f} |" for k, n in sorted(v, key=lambda z: z[1]["1D"]["yas"])[:40]]
    for k in ("PHA", "BARD", "BANANA", "BANK", "HOME", "CETUS", "BTC"):
        n = dict(S).get(k)
        if n: L.append(f"\n{k}: fiyat {n['1D']['c']:.5g} · günlük direnç {n['1D']['rh']:.5g}/{n['1D']['rl']:.5g} · 4H direnç {n['4H']['rh']:.5g}/{n['4H']['rl']:.5g} · magicma {n['1D']['ma']:.5g}–{n['1D']['mu']:.5g}")
    L += ["", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_dbs_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
