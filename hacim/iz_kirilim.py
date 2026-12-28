# IZ-KIRILIM-v1: python -m hacim.iz_kirilim
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.cikis_ogren as Q
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_iz_kirilim.json", "rb").read()).hexdigest()[:12]
def ilk(T):
    T["s"] = T.t + pd.to_timedelta(T.m - 720, unit="min"); R = []
    for _, g in T.sort_values("s").groupby(["model", "gr", "coin"]):
        son = None
        for r in g.itertuples():
            if son is None or r.s >= son + pd.Timedelta(hours=12): son = r.s; R.append(r)
    return pd.DataFrame(R)
def main():
    kontrol(H, "IZ-KIRILIM-v1"); t0 = time.time(); T = ilk(pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"])); an = list(dict.fromkeys(zip(T.coin, T.s)))
    from gil.veri import panel
    P = {k: d[["h", "c"]] for k, d in panel().items() if k in set(T.coin)}
    def son(c):
        k = A.get("klines", {"symbol": c + "USDT", "interval": "1h", "limit": 1000}); d = pd.DataFrame([[int(x[0]), float(x[2]), float(x[4])] for x in k or []], columns=["t", "h", "c"]); d.index = pd.to_datetime(d.pop("t"), unit="ms"); return c, d
    with ThreadPoolExecutor(12) as ex:
        for c, d in ex.map(son, sorted(set(T.coin))): P[c] = pd.concat([P[c], d]) if c in P else d
    P = {k: d[~d.index.duplicated(keep="last")].sort_index() for k, d in P.items()}
    with ProcessPoolExecutor(24) as ex: Y = dict(zip(an, ex.map(yol2, an, chunksize=10)))
    R = []
    for r in T.itertuples():
        y = Y[(r.coin, r.s)]; d = P.get(r.coin)
        if y is None or d is None: continue
        h = r.s.floor("h"); a = d.h[(d.index >= h - pd.Timedelta(hours=72)) & (d.index < h - pd.Timedelta(hours=4))]; b = d.h[(d.index >= h - pd.Timedelta(days=10)) & (d.index < h - pd.Timedelta(hours=24))]
        if len(a) < 50 or len(b) < 150: continue
        R.append(dict(model=r.model, gr=r.gr, d=r.d, w=r.w, net=y[1 if r.gr == "hareketli" else 0], tepe=y[2], k3=y[3] > a.max(), k10=y[3] > b.max()))
    R = pd.DataFrame(R); o = lambda x: f"{len(x)} | %{100*np.average(x.net, weights=x.w):+.2f} | %{100*np.average(x.net > 0, weights=x.w):.0f} | %{100*np.average(x.tepe >= .05, weights=x.w):.0f} | %{100*np.average(x.tepe >= .10, weights=x.w):.0f}" if len(x) else "0 | — | — | — | —"; L = ["# İz + kırılım: birlikte daha mı iyi?", "", f"{len(R):,} geçmiş sinyal · spec `{H}` · masraf dahil", ""]
    for mo in ("yeni", "eski"):
        for gr in (("sessiz", "hareketli"), ("hareketli",), ("sessiz",)):
            L += [f"## {'Yeni' if mo == 'yeni' else 'Bugünkü'} model · {' + '.join(gr)}", "", "| Dönem | Durum | Sinyal | Net/işlem | Artıda | +%5 gören | +%10 gören |", "|---|---|---|---|---|---|---|"]
            for d in ("secim", "sinav"):
                x = R[(R.model == mo) & R.gr.isin(gr) & (R.d == d)]
                for ad, m in (("kırılım yok", ~x.k3 & ~x.k10), ("yalnız 3 günlük kırılım", x.k3 & ~x.k10), ("3 ve 10 günlük kırılım", x.k3 & x.k10)): L.append(f"| {d} | {ad} | {o(x[m])} |")
            L.append("")
    x = R[R.model == "yeni"]; f = lambda d, k: x[(x.d == d) & ((x.k3 & x.k10) if k else ~(x.k3 & x.k10))]; g = lambda z: np.average(z.net, weights=z.w); a, b, c, e = f("sinav", 1), f("sinav", 0), f("secim", 1), f("secim", 0); L += [f"## Karar: {'GEÇTİ' if len(a) >= 30 and g(a) > 0 and g(a) - g(b) >= .005 and g(c) > g(e) else 'geçmedi'}", "", f"{time.time()-t0:.0f} sn"]; print("\n".join(L)); open(f"{HT.OUT}/iz_kirilim_rapor.md", "w").write("\n".join(L))
def yol2(a):
    coin, t = a
    try:
        ix = pd.date_range(t + pd.Timedelta(minutes=1), periods=1440, freq="min"); d = Q.K.oku(coin + "USDT", sorted({x.strftime("%Y-%m-%d") for x in (ix[0], ix[-1])}))
        if d is None: return None
        d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        d = d.dropna(subset=["o"])
        if len(d) < 300: return None
        o, h, l, c = (d[s].values for s in "ohlc"); return Q.cikis(o, h, l, c, (.03, .03, .03, 1440)), Q.cikis(o, h, l, c, (.04, .02, .05, 1440)), h.max() / o[0] - 1, o[0]
    except Exception: return None
if __name__ == "__main__": main()
