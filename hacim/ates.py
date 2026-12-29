# ATES-v1: yükseliş nasıl başlıyor, devam mı fitil mi? python -m hacim.ates (tetik/ates.txt ilk satır: örnek coinler)
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_ates.json", "rb").read()).hexdigest()[:12]; KN = open(f"{HT.KOK}/tetik/ates.txt").read().split("\n")[0].split(); GUN = 60
F0 = {"iv": "hacim ivmesi (3. mum / 1. mum)", "art": "üç mumda hacim hep artıyor", "nv": "işlem sayısı ivmesi", "kat": "15 dk hacim / 12s ort.", "al": "alıcı payı 15 dk", "kp": "kapanış mumun neresinde (1=tepe)", "yes": "yeşil mum sayısı (3'te)", "imp": "ilk hamle boyu %", "boy": "ortalama işlem büyüklüğü artışı", "on6": "önceki 6s bant %", "on24": "önceki 24s değişim %", "b24": "önceki 24s bant %", "t24": "24s tepeye uzaklık %", "t72": "3g tepeye uzaklık %", "h24": "önceki 24s hacim / 7g ort.", "pat": "30 günde sert sıçrama", "e50": "1H EMA50'ye uzaklık %", "g7": "son 7 gün %", "btc": "BTC son 1s %", "lq": "24s hacim (mn $)"}
FS = {"geri": "hamlenin ne kadarı geri verildi", "kal": "hacim kalıcılığı (sonraki / ilk hamle)", "al2": "alıcı payı (sonraki mumlar)", "yt": "fiyat ateş kapanışının üstünde %", "dip": "en dip hamlenin neresinde (1=tepe)", "yv": "yeşil mum payı (sonraki)"}
def cek(s, iv, n):
    p = []; son = None
    for _ in range(n):
        d = C.kl(s, iv, 1000, **({"endTime": son} if son else {}))
        if d is None or not len(d): break
        p.append(d); son = int(d.index[0].timestamp() * 1000) - 1
        if len(d) < 1000: break
    if not p: return None
    d = pd.concat(p); d = d[~d.index.duplicated()].sort_index().asfreq("5min" if iv == "5m" else "h"); d["c"] = d.c.ffill()
    for k in "ohl": d[k] = d[k].fillna(d.c)
    return d.fillna({"qv": 0, "n": 0, "tbq": 0})
def islem(o, h, l, c, i, st):
    g = o[i]; HH, L = h[i:i + 288], l[i:i + 288]; a, z = np.flatnonzero(L <= st), np.flatnonzero(HH >= 1.1 * g); a, z = a[0] if len(a) else 9999, z[0] if len(z) else 9999
    return (min(st, o[i + a]) / g if a <= z and a < 9999 else 1.1 if z < 9999 else c[min(i + 287, len(c) - 1)] / g) * .996 - 1.004
def etiket(h, l, g, s, i):
    a, z = np.flatnonzero(l[i:i + 48] <= s), np.flatnonzero(h[i:i + 48] >= 1.08 * g); a, z = a[0] if len(a) else 99, z[0] if len(z) else 99; return 1 if z < a else -1 if a < 99 else 0
def coin(k):
    d = cek(k + "USDT", "5m", GUN * 288 // 1000 + 3)
    if d is None or len(d) < 3000: return None
    o, h, l, c, v, n, tb = (d[x].values.astype(float) for x in ("o", "h", "l", "c", "qv", "n", "tbq")); S = lambda x, w: pd.Series(x).rolling(w, min_periods=w // 2).sum().values; v3, n3, t3 = S(v, 3), S(n, 3), S(tb, 3); b12 = pd.Series(S(v, 144) / 48).shift(3).values; bn = pd.Series(S(n, 144) / 48).shift(3).values; r15 = c / np.r_[[np.nan] * 3, c[:-3]] - 1; q24, q7 = S(v, 288), S(v, 2016) / 7; mx = lambda w: pd.Series(h).rolling(w, min_periods=w // 2).max().shift(3).values; mn = lambda w: pd.Series(l).rolling(w, min_periods=w // 2).min().shift(3).values; h24, h72, l24, h6, l6 = mx(288), mx(864), mn(288), mx(72), mn(72); hr = d.resample("h").agg({"o": "first", "h": "max", "c": "last"}); pat = (hr.h / hr.o >= 1.08).rolling(720, min_periods=1).sum().shift(1).reindex(d.index, method="ffill").values; em = d.c.ewm(span=600).mean().values
    ok = (r15 >= .03) & (v3 >= 5 * b12) & (q24 >= 1e5); R = []; son = -999; bt = BTC.reindex(d.index, method="ffill").values
    for i in np.flatnonzero(ok):
        if i < 2016 or i - son < 72 or i + 8 >= len(c): continue
        son = i; s = l[i - 5:i + 1].min(); hh = h[i - 2:i + 1].max(); ll = l[i - 2:i + 1].min(); p = i - 3
        r = dict(coin=k, t=d.index[i], s=s, f=c[i], iv=v[i] / max(v[i - 2], 1), art=float(v[i - 2] < v[i - 1] < v[i]), nv=n[i] / max(n[i - 2], 1), kat=v3[i] / b12[i], al=t3[i] / v3[i], kp=(c[i] - ll) / max(hh - ll, 1e-12), yes=float((c[i - 2:i + 1] > o[i - 2:i + 1]).sum()), imp=100 * (c[i] / s - 1), boy=(v3[i] / n3[i]) / (b12[i] / bn[i]), on6=100 * (h6[i] / l6[i] - 1), on24=100 * (c[p] / c[p - 288] - 1), b24=100 * (h24[i] / l24[i] - 1), t24=100 * (c[i] / h24[i] - 1), t72=100 * (c[i] / h72[i] - 1), h24=q24[p] / q7[p], pat=pat[i], e50=100 * (c[p] / em[p] - 1), g7=100 * (c[p] / c[p - 2010] - 1), btc=100 * (bt[i] / bt[i - 12] - 1), lq=q24[p] / 1e6, tam=i + 300 < len(c), y0=etiket(h, l, o[i + 1], s, i + 1), A0=islem(o, h, l, c, i + 1, .94 * o[i + 1]), B0=islem(o, h, l, c, i + 1, s), tepe=100 * (h[i + 1:i + 289].max() / o[i + 1] - 1), vs=[v[j] / (b12[i] / 3) for j in range(i - 5, min(i + 7, len(v)))], yol=c[i - 578:i - 1:12] / c[i - 578])
        for a, m in (("15", 3), ("30", 6)):
            j = i + m; q = slice(i + 1, j + 1); T = h[i - 2:j + 1].max(); r |= {f"geri{a}": (T - c[j]) / (T - s), f"kal{a}": v[q].mean() / (v3[i] / 3), f"al2{a}": tb[q].sum() / max(v[q].sum(), 1), f"yt{a}": 100 * (c[j] / c[i] - 1), f"dip{a}": (l[q].min() - s) / max(T - s, 1e-12), f"yv{a}": float((c[q] > o[q]).mean()), f"y{a}": etiket(h, l, o[j + 1], s, j + 1) if l[q].min() > s else -1, f"A{a}": islem(o, h, l, c, j + 1, .94 * o[j + 1]), f"B{a}": islem(o, h, l, c, j + 1, min(s, .995 * o[j + 1]))}
        R.append(r)
    ry = np.random.default_rng(abs(hash(k)) % 2 ** 32).integers(2016, len(c) - 300, 15); return R, [c[i - 578:i - 1:12] / c[i - 578] for i in ry]
def auc(x, y): z = np.isfinite(x); x, y = x[z], y[z]; n1 = y.sum(); return (pd.Series(x).rank().values[y].sum() - n1 * (n1 + 1) / 2) / max(n1 * (~y).sum(), 1)
def main():
    global BTC
    kontrol(H, "ATES-v1"); t0 = time.time(); Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; BTC = cek("BTCUSDT", "5m", GUN * 288 // 1000 + 3).c
    def g(k):
        try: return coin(k)
        except Exception as e: print("hata", k, type(e).__name__, str(e)[:80], flush=True)
    with ThreadPoolExecutor(10) as ex: Z = [z for z in ex.map(g, ac) if z]
    T = pd.DataFrame([r for z in Z for r in z[0]]); RY = [y for z in Z for y in z[1]]; f = lambda x: f"%{100*x:+.2f}"; L = ["# 🔥 Yükseliş nasıl başlıyor, devam mı fitil mi?", "", f"{len(Z)} coin, son {GUN} gün, 5 dk mumlar · {len(T):,} ani çıkış · spec `{H}` · {time.time()-t0:.0f} sn", "", "## Örnek coinler (60 günün en büyük çıkışı)", "", "| Coin | Başlangıç TR | 24s tepe | Hacim katı (5 dk mumlar, −25 dk … +30 dk; ateş mumu **kalın**) | Alıcı | Kapanış yeri | 24s tepeye | EMA50 | 7g | Sıçrama | 15 dk geri verme | Kalıcılık | Sonuç |", "|" + "---|" * 13]; OR = []
    for k in KN:
        G = T[T.coin == k]
        if not len(G): L.append(f"| {k} | ani çıkış yok |" + " |" * 11); continue
        for _, r in G.sort_values("tepe", ascending=False).head(2).iterrows(): OR.append(r); L.append(f"| {k} | {r.t+pd.Timedelta(minutes=5)+C.TR:%d.%m %H:%M} | %{r.tepe:+.0f} | " + " ".join(f"**{x:.0f}**" if j == 5 else f"{x:.0f}" for j, x in enumerate(r.vs)) + f" | %{100*r.al:.0f} | {r.kp:.2f} | {r.t24:+.1f} | {r.e50:+.1f} | {r.g7:+.0f} | {r['pat']:.0f} | %{100*r.geri15:.0f} | {r.kal15:.1f} | {({1: 'devam', -1: 'fitil', 0: 'yatay'})[r.y0]} |")
    P = lambda y: (np.array(y) - np.mean(y)) / (np.std(y) + 1e-12); M = lambda ys: (lambda K: K[np.triu_indices(len(K), 1)].mean())(np.corrcoef(np.array([P(y) for y in ys]))); en = {r.coin: r for r in OR[::-1] if r.tepe >= 10}; rng = np.random.default_rng(1); T = T[T.tam].reset_index(drop=True); dv, ft = T[T.y0 == 1], T[T.y0 == -1]; ty = lambda U: M([U.yol.iloc[i] for i in rng.choice(len(U), min(400, len(U)), False)])
    if len(en) > 2: L += ["", f"**Grafik benzerliği** (önceki 48 saatin şekli, 1 = aynı): örnekler {M([r.yol for r in en.values()]):+.2f} · devam edenler {ty(dv):+.2f} · fitiller {ty(ft):+.2f} · rastgele {M([RY[i] for i in rng.choice(len(RY), 400, False)]):+.2f}"]
    ks = T.t.max() - pd.Timedelta(days=20); a, b = (T.t < ks - pd.Timedelta(days=1)).values, (T.t >= ks).values; L += ["", f"## Bütün ani çıkışlar ({a.sum():,} seçim, {b.sum():,} sınav)", "", f"Devam %{100*(T.y0==1).mean():.0f} · fitil %{100*(T.y0==-1).mean():.0f} · yatay %{100*(T.y0==0).mean():.0f}", "", "| Hacim ivmesi | Çıkış | Devam (seçim / sınav) | İşlem A (seçim / sınav) |", "|---|---|---|---|"]; y = (T.y0 == 1).values
    for n_, m in (("üç mumda hep artan", T.art == 1), ("artan değil", T.art == 0), ("3. mum ≥3 kat", T.iv >= 3), ("3. mum ≥10 kat", T.iv >= 10)): m = m.values; L.append(f"| {n_} | {m.sum():,} | %{100*y[m&a].mean():.0f} / %{100*y[m&b].mean():.0f} | {f(T.A0[m&a].mean())} / {f(T.A0[m&b].mean())} |")
    for ad, ek, yk in (("Ateş anı", "", "0"), ("15 dk sonra", "15", "15"), ("30 dk sonra", "30", "30")):
        J = T if not ek else T[T[f"dip{ek}"] > 0]; a, b = (J.t < ks - pd.Timedelta(days=1)).values, (J.t >= ks).values; yy = (J[f"y{yk}"] == 1).values; FF = {**F0, **({k + ek: v for k, v in FS.items()} if ek else {})}; Q = []
        for k, v_ in FF.items(): x = J[k].values.astype(float); Q.append((k, v_, auc(x[a], yy[a]), auc(x[b], yy[b]), np.nanmedian(x[yy]), np.nanmedian(x[~yy])))
        Q.sort(key=lambda q: -abs(q[2] - .5)); L += ["", f"## {ad}: devamı ayıran izler ({len(J):,})", "", "| İz | Ayırma (seçim) | Ayırma (sınav) | Devam ortanca | Gerisi ortanca |", "|---|---|---|---|---|"] + [f"| {v_} | {p:.2f} | {q:.2f} | {m:.3g} | {z:.3g} |" for _, v_, p, q, m, z in Q[:10]]
        pu = np.zeros(len(J))
        for k, _, p, *_ in Q[:5]: x = J[k].values.astype(float); e = np.nanmedian(x[a & yy]); pu += (x >= e) if p > .5 else (x <= e)
        L += ["", "Kesişim (ilk 5 izden kaçı tutuyor):", "", "| Puan | n seçim / sınav | Devam seçim / sınav | A: stop %6 | B: stop başlangıç dibi | B, en iyi 3 coin hariç (sınav) |", "|---|---|---|---|---|---|"]
        for n_, m in (("hepsi", pu >= 0), ("0-1", pu <= 1), ("2-3", (pu == 2) | (pu == 3)), ("≥4", pu >= 4), ("5", pu == 5)):
            u, w = m & a, m & b; X = J[f"B{yk}"].values; z = pd.Series(X[w]).groupby(J.coin.values[w]).agg(["sum", "size"]).sort_values("sum").iloc[:-3]; L.append(f"| {n_} | {u.sum():,} / {w.sum():,} | %{100*yy[u].mean():.0f} / %{100*yy[w].mean():.0f} | {f(J[f'A{yk}'].values[u].mean())} / {f(J[f'A{yk}'].values[w].mean())} | {f(X[u].mean())} / {f(X[w].mean())} | {f(z['sum'].sum()/max(z['size'].sum(),1))} |")
    L += ["", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_ates_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
