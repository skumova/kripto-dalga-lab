# HEDEF-v1 + FRAX benzerliği: python -m hacim.hedef
import json, time, pickle, hashlib, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K, hacim.iz_kirilim as IK, hacim.iz_ogren as O, hacim.canli_iz as C
H = hashlib.sha256(open(f"{HT.KOK}/spec_hedef.json", "rb").read()).hexdigest()[:12]; TB = {"T1": (.04, .02, .05, 1440), "T2": (.06, .08, .02, 1440), "T3": (.04, 9, .5, 1440), "T4": (.06, 9, .5, 1440)}; HD = [None, .08, .10, .12, .15, .20]; GR = [(a, h) for a in TB for h in HD]; M = .004; MEV0 = (.03, .03, .03, 1440)
def cik(o, h, l, c, q, tg):
    st, ak, iz, sr = q; g = o[0]; tp = np.maximum.accumulate(np.r_[g, h[:-1]]); sv = np.where(tp >= (1 + ak) * g, np.maximum((1 - st) * g, (1 - iz) * tp), (1 - st) * g); a = np.flatnonzero(l <= sv); b = np.flatnonzero(h >= (1 + tg) * g) if tg else np.array([], int); a, b = a[0] if len(a) else 10 ** 6, b[0] if len(b) else 10 ** 6
    return (min(sv[a], o[a]) / g if a <= b and a < 10 ** 6 else 1 + tg if b < 10 ** 6 else c[-1] / g) - 1 - 2 * M
def yol(a):
    coin, t = a
    try:
        ix = pd.date_range(t + pd.Timedelta(minutes=1), periods=1440, freq="min"); d = K.oku(coin + "USDT", sorted({x.strftime("%Y-%m-%d") for x in (ix[0], ix[-1])}))
        if d is None: return None
        d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        d = d.dropna(subset=["o"])
        if len(d) < 300: return None
        o, h, l, c = (d[s].values for s in "ohlc"); return [cik(o, h, l, c, MEV0, None)] + [cik(o, h, l, c, TB[a], t_) for a, t_ in GR] + [h.max() / o[0] - 1]
    except Exception: return None
def main():
    t0 = time.time(); T = IK.ilk(pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"])); an = list(dict.fromkeys(zip(T.coin, T.s)))
    with ProcessPoolExecutor(24) as ex: Y = dict(zip(an, ex.map(yol, an, chunksize=10)))
    T = T[[Y[x] is not None for x in zip(T.coin, T.s)]].reset_index(drop=True); N = np.array([Y[x] for x in zip(T.coin, T.s)], float); L = ["# %10–15'te çıkmak daha mı iyi?", "", f"{len(T):,} geçmiş ilk sinyal · spec `{H}` · masraf dahil", ""]; ad = lambda g: {"T1": "stop %4 + tepeden %5", "T2": "stop %6 + %8 sonrası tepeden %2", "T3": "yalnız stop %4", "T4": "yalnız stop %6"}[g[0]] + (f" + hedef %{100*g[1]:.0f}" if g[1] else ", hedefsiz"); sonuc = {}
    for mo in ("eski", "yeni"):
        for gr in ("hareketli", "sessiz"):
            i, j = (((T.model == mo) & (T.gr == gr) & (T.d == d)).values for d in ("secim", "sinav")); wi, wj = T.w.values[i], T.w.values[j]; a = np.average(N[i][:, 1:-1], axis=0, weights=wi); b = np.average(N[j][:, 1:-1], axis=0, weights=wj); k = int(a.argmax()); mv = 0 if gr == "sessiz" else 1 + GR.index(("T1" if mo == "eski" else "T2", None)); ma, mb = np.average(N[i][:, mv], weights=wi), np.average(N[j][:, mv], weights=wj); ter = b[k] >= mb + .0015 and j.sum() >= 50; sonuc[f"{mo}/{gr}"] = dict(taban=TB[GR[k][0]], hedef=GR[k][1], terfi=bool(ter)); tp = N[j][:, -1]
            L += [f"## {'Bugünkü' if mo == 'eski' else 'Yarınki'} model · {gr}", "", f"- Seçilen: **{ad(GR[k])}** → seçim %{100*a[k]:+.2f}, sınav **%{100*b[k]:+.2f}** · yürürlükteki: seçim %{100*ma:+.2f}, sınav %{100*mb:+.2f} → {'✅ geçti' if ter else 'geçmedi'}", "- Sınavda gören: " + " · ".join(f"+%{x}: %{100*np.average(tp >= x/100, weights=wj):.0f}" for x in (5, 8, 10, 12, 15, 20)), "", "| Taban | hedefsiz | %8 | %10 | %12 | %15 | %20 |", "|---|---|---|---|---|---|---|"] + [f"| {ad((q, None))[:-10]} | " + " | ".join(f"{100*a[GR.index((q, h))]:+.2f} / {100*b[GR.index((q, h))]:+.2f}" for h in HD) + " |" for q in TB] + ["", "<sub>hücre: seçim / sınav, %</sub>", ""]
    json.dump(sonuc, open(f"{HT.OUT}/iz_hedef.json", "w"), indent=1); print("\n".join(L), f"\n{time.time()-t0:.0f} sn", flush=True)
    # --- FRAX benzerliği
    ex = ThreadPoolExecutor(16); Yh = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; hep = {x["symbol"] for x in Yh if x["status"] == "TRADING"}; ac = [x["baseAsset"] for x in Yh if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; S = C.sessizler(ex, ac); pr = {c: [q for q in K.Q if c + q in hep] for c in S}
    son = C.simdi().floor("min") - C.DK; ts = pd.Timestamp("2026-12-28 15:10"); n = int((son - ts) / C.DK) + 800; ix = pd.date_range(son - pd.Timedelta(minutes=n), son, freq="min")
    def cek(s): a = C.kl(s, "1m", 1000); return s, (pd.concat([C.kl(s, "1m", 1000, endTime=int(a.index[0].timestamp() * 1000) - 1), a]) if n > 1000 and a is not None else a)
    buf = {s: d for s, d in ex.map(cek, ["BTCUSDT"] + [c + q for c in pr for q in pr[c]]) if d is not None}; btc = buf["BTCUSDT"].c.asfreq("min").ffill(); F = [f for f in O.F2 if f not in ("sa", "dk15", "lq")]; X = {c: C.puanla(None, buf, c, pr[c], ix, btc, S)[0] for c in pr if c + "USDT" in buf}; fx = X["FRAX"].loc[ts, F].astype(float)
    depo = pickle.load(open(O.DEPO, "rb")); V, W = [], []
    BB = pd.concat([K.zip_oku(x.content).set_index("t").c for a in pd.period_range("2024-07", "2026-11", freq="M") if (x := K.al(f"{K.ARSIV}/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{a}.zip")) is not None]); BB = BB[~BB.index.duplicated()].asfreq("min").ffill(); b5, b60 = BB.pct_change(5), BB.pct_change(60); say = {}
    for z in depo.values():
        if z is None: continue
        c, t, ol, at, q, net, pat, sonp = z
        if ol == 1 and at < 0: continue
        m = np.arange(15, 75, 6); d = pd.DataFrame(q[m], columns=O.KOL + O.YK); tt = t + pd.to_timedelta(m - 15, unit="min"); d["btc5"], d["btc60"], d["pat30"], d["sonp"] = b5.reindex(tt).values, b60.reindex(tt).values, pat, sonp; ses = q[15][O.KOL.index("oy")]; d["ol"], d["A"], d["B"], d["u"], d["coin"], d["t"] = ol, net[m, 0], net[m, 1], len(V), c, t; V.append(d)
    V = pd.concat(V, ignore_index=True).replace([np.inf, -np.inf], np.nan); V["w"] = np.where(V.ol == 1, 1., 30.)      # olay saatleri fazla örneklendi: yaklaşık ağırlık
    R = V[F].rank(pct=True); rf = pd.Series({f: (V[f].dropna() < fx[f]).mean() if np.isfinite(fx[f]) else np.nan for f in F}); u = [f for f in F if np.isfinite(rf[f])]; ds = ((R[u].fillna(.5) - rf[u]) ** 2).mean(axis=1) ** .5; y = V.assign(ds=ds).sort_values("ds").drop_duplicates("u").head(300); o = lambda z, k, e: 100 * np.average(z[k] >= e, weights=z.w); L += ["# FRAX'ın sinyal anındaki izi (18:10)", "", "| İz | Değer | Geçmişte bundan düşük olan anlar |", "|---|---|---|"] + [f"| { {**K.AD, **O.YENI}[f]} | {fx[f]:.4g} | %{100*rf[f]:.0f} |" for f in sorted(u, key=lambda f: -abs(rf[f] - .5))[:14]]
    L += ["", f"## Geçmişte en benzer 300 an → sonraki 60 dakika", "", "| | Benzer anlar | Bütün anlar |", "|---|---|---|", f"| +%5'i −%3'ten önce gören | %{o(y,'B',.04):.1f} | %{o(V,'B',.04):.1f} |", f"| +%10'u −%4'ten önce gören | %{o(y,'A',.09):.1f} | %{o(V,'A',.09):.1f} |", f"| Ortalama net (stop %4, hedef %10) | %{100*np.average(y.A.fillna(0),weights=y.w):+.2f} | %{100*np.average(V.A.fillna(0),weights=V.w):+.2f} |", "", f"## Şu an FRAX'ın o anına en çok benzeyenler ({son+C.TR:%H:%M})", "", "| Coin | Midas | Benzerlik | Fiyat | Son 60 dk | Hacim artışı 15 dk | 12s dipten |", "|---|---|---|---|---|---|---|"]
    Z = []
    for c, x in X.items():
        v = x.iloc[-1]; r = np.array([(V[f].values < v[f]).mean() if np.isfinite(v[f]) else .5 for f in u]); Z.append((float(((r - rf[u].values) ** 2).mean() ** .5), c, v))
    esik = np.quantile(ds, .01); Z.sort(key=lambda z: z[0]); L += [f"| {c} | {'✅' if c in HT.MIDAS else '—'} | %{100*(1-d):.0f}{' ⭐' if d <= y.ds.max() else ''} | {buf[c+'USDT'].c.iloc[-1]:.5g} | %{100*v.d60:+.1f} | ×{v.h15:.1f} | %{100*v.dip12:+.1f} |" for d, c, v in Z[:8]] + ["", f"<sub>⭐ = geçmişteki en benzer 300 an kadar yakın · {time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L[-40:])); open(f"{HT.OUT}/iz_hedef_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
