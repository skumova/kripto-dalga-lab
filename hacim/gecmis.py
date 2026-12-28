# GECMIS-v1: python -m hacim.gecmis
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.iz_kirilim as IK, hacim.hedef as HD
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_gecmis.json", "rb").read()).hexdigest()[:12]; AD = dict(tut="önceki sıçramaların tutunması", g7="7 günlük getiri", g14="14 günlük getiri", hac="hacim (7g / önceki 30g)", tepe30="30 günlük tepeye uzaklık", sic="14 günde sıçrama sayısı"); KI = 1 + HD.GR.index(("T4", .10))
def ozet(d, t):
    """d: saatlik (dizin t), yalnız t'den önce KAPANMIŞ mumlar"""
    d = d[d.index < t.floor("h")]
    if len(d) < 24 * 38: return None
    c = d.c.values; n = len(c); y = np.flatnonzero((d.h / d.c.shift(1) - 1).values >= .08); y14 = y[y >= n - 336]; e = [i for i in y14 if i + 24 < n]; tut = np.mean([c[i + 24] / c[i - 1] - 1 for i in e]) if e else np.nan; q = d.qv.values
    return dict(tut=tut, g7=c[-1] / c[-169] - 1, g14=c[-1] / c[-337] - 1, hac=q[-168:].mean() / max(q[-888:-168].mean(), 1), tepe30=c[-1] / d.h.values[-720:].max() - 1, sic=len(y14))
def main():
    kontrol(H, "GECMIS-v1"); t0 = time.time(); T = IK.ilk(pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"])); T = T[(T.model == "eski") & (T.gr == "hareketli")].reset_index(drop=True); an = list(dict.fromkeys(zip(T.coin, T.s)))
    with ProcessPoolExecutor(24) as ex: Y = dict(zip(an, ex.map(HD.yol, an, chunksize=10)))
    from gil.veri import panel
    P = {k: d[["o", "h", "l", "c", "qv"]] for k, d in panel().items()}; Yh = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]
    def son(c):
        k = A.get("klines", {"symbol": c + "USDT", "interval": "1h", "limit": 1000}); d = pd.DataFrame([[int(x[0]), *map(float, (x[1], x[2], x[3], x[4], x[7]))] for x in k or []], columns=["t", "o", "h", "l", "c", "qv"]); d.index = pd.to_datetime(d.pop("t"), unit="ms"); return c, d
    ac = [x["baseAsset"] for x in Yh if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and (x["baseAsset"] not in A.HARIC or x["baseAsset"] == "BTC") and x["baseAsset"].isascii()]
    with ThreadPoolExecutor(12) as ex:
        for c, d in ex.map(son, sorted(set(ac) | {"BTC"})): P[c] = pd.concat([P[c], d]) if c in P else d
    P = {k: d[~d.index.duplicated(keep="last")].sort_index().asfreq("h") for k, d in P.items() if len(d)}
    for d in P.values(): d["c"] = d.c.ffill(); d["h"] = d.h.fillna(d.c); d["qv"] = d.qv.fillna(0)
    b = P["BTC"].c; bg = b[b.index.hour == 23]; be = (bg > bg.ewm(span=50, adjust=False).mean()); be.index = be.index + pd.Timedelta(hours=1); be = be.reindex(b.index, method="ffill"); gen = pd.DataFrame({k: (d.c > d.c.ewm(span=200, adjust=False).mean()).where(d.c.notna()).astype(float) for k, d in P.items()}).mean(axis=1); R = []
    for r in T.itertuples():
        y = Y[(r.coin, r.s)]; d = P.get(r.coin)
        if y is None or d is None: continue
        z = ozet(d, r.s)
        if z is None: continue
        h = r.s.floor("h") - pd.Timedelta(hours=1); R.append(dict(d=r.d, w=r.w, coin=r.coin, s=r.s, net=y[KI], tepe=y[-1], btc=bool(be.get(h, False)), gen=gen.get(h, np.nan), **z))
    R = pd.DataFrame(R); R["merdiven"] = (R.tut > 0) & (R.g7 >= .20) & (R.hac >= 1.5); R["zemin"] = R.btc | (R.gen >= .6); f = lambda x: f"{len(x)} | %{100*np.average(x.net, weights=x.w):+.2f} | %{100*np.average(x.tepe >= .10, weights=x.w):.0f} | %{100*np.average(x.tepe >= .20, weights=x.w):.0f}" if len(x) >= 10 else f"{len(x)} | — | — | —"
    L = ["# Coinin geçmişi ve piyasa zemini sinyali ayırt ediyor mu?", "", f"{len(R)} geçmiş ilk sinyal (hareketli) · spec `{H}` · çıkış: +%10'da sat, stop %6 · masraf dahil", ""]; kar = []
    for ad, k in (("Merdiven (sıçramalarını koruyan, 7 günde ≥%20, hacmi ≥1,5 kat)", "merdiven"), ("Zemin iyi (BTC 50g ort. üstünde ya da coinlerin ≥%60'ı yükselişte)", "zemin")):
        L += [f"## {ad}", "", "| Dönem | Durum | Sinyal | Net/işlem | +%10 gören | +%20 gören |", "|---|---|---|---|---|---|"]; g = {}
        for d in ("secim", "sinav"):
            for v in (True, False): x = R[(R.d == d) & (R[k] == v)]; L.append(f"| {'önceki 5 ay' if d == 'secim' else 'son 45 gün'} | {'var' if v else 'yok'} | {f(x)} |"); g[d, v] = (np.average(x.net, weights=x.w) if len(x) else np.nan, len(x))
        ok = all(g[d, True][0] > 0 and g[d, True][0] - g[d, False][0] >= .005 and g[d, True][1] >= 30 for d in ("secim", "sinav")); kar.append((k, ok)); L += ["", f"→ {'✅ GEÇTİ' if ok else 'geçmedi'}", ""]
    L += ["## Tek tek geçmiş özellikleri (üçte birlik dilimler: düşük / orta / yüksek, net %)", "", "| Özellik | önceki 5 ay | son 45 gün | sınırlar |", "|---|---|---|---|"]
    for k, a in AD.items():
        s = R[R[k].notna()]; q = s[k].quantile([1/3, 2/3]).values; dl = np.digitize(s[k], q); h = lambda d: " / ".join(f"{100*np.average(s.net[(s.d==d)&(dl==i)], weights=s.w[(s.d==d)&(dl==i)]):+.2f}" if ((s.d == d) & (dl == i)).sum() >= 10 else "—" for i in range(3)); L.append(f"| {a} | {h('secim')} | {h('sinav')} | {q[0]:.2f}, {q[1]:.2f} |")
    nt = R[R.tut.isna()]; L += ["", f"Son 14 günde önceki sıçraması olmayanlar: seçim {f(nt[nt.d=='secim'])} · sınav {f(nt[nt.d=='sinav'])}", "", "## Bugünkü coinler", "", "| Coin | Midas | Tutunma | 7 gün | 14 gün | Hacim | 30g tepeye | Sıçrama | Merdiven |", "|---|---|---|---|---|---|---|---|---|"]; sm = pd.Timestamp.now("UTC").tz_localize(None); Z = {c: ozet(P[c], sm) for c in ac if c in P}; Z = {c: z for c, z in Z.items() if z}; md = lambda z: z["tut"] > 0 and z["g7"] >= .2 and z["hac"] >= 1.5; g = lambda c, z: f"| {c} | {'✅' if c in HT.MIDAS else '—'} | {'%'+format(100*z['tut'],'+.0f') if z['tut']==z['tut'] else '—'} | %{100*z['g7']:+.0f} | %{100*z['g14']:+.0f} | ×{z['hac']:.1f} | %{100*z['tepe30']:.0f} | {z['sic']} | {'✅' if md(z) else '—'} |"; bs = ["FRAX", "HOME", "BANK", "HOLO", "BEL", "HYPER", "INIT", "MEME", "DIA", "BARD"]; L += [g(c, Z[c]) for c in bs if c in Z] + ["", "**Şu an merdiven kalıbındaki bütün coinler:** " + (", ".join(c for c, z in sorted(Z.items(), key=lambda x: -x[1]["g7"]) if md(z)) or "yok"), "", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/iz_gecmis_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
