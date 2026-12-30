# IVME-v1: sinyalden sonraki dakikalarda hacim ivmelenirse ne oluyor? python -m hacim.ivme
import hashlib, json, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_ivme.json", "rb").read()).hexdigest()[:12]; DD = (3, 5, 10); KS = ("surer", "ivme", "guclu", "devasa"); CK = dict(A=(.06, .10, 0), K=(.06, .10, .10), R=(.08, .15, .20)); M1, M2 = .996, 1.004
def cik(o, h, l, c, i, g, q, son, tp=None):
    """i'den itibaren çıkış fiyatı (g = maliyet). Aynı mumda önce stop sayılır."""
    st, he, tr = q; tp = tp or g
    for j in range(i, son):
        sv = max((1 - st) * g, (1 - tr) * tp if tr and tp >= (1 + he) * g else 0)
        if l[j] <= sv: return min(sv, o[j])
        if not tr and h[j] >= (1 + he) * g: return max((1 + he) * g, o[j]) if j > i else (1 + he) * g
        tp = max(tp, h[j])
    return c[son - 1]
def olc(v, i, D, b):
    a = v[i + 1:i + 1 + D]; r = a.mean() / max(v[i - 2:i + 1].mean(), 1e-9); y = D // 2; return r, a.mean() / max(b, 1e-9), a[-y:].mean() >= a[:y].mean()
def kos(r, kat, ar, up): return dict(surer=up and r >= 1, ivme=up and r >= 1 and ar, guclu=up and r >= 2, devasa=up and r >= 1 and kat >= 100)
def is_(a):
    k, g, _ = a; g = pd.Timestamp(g); ix = pd.date_range(g - pd.Timedelta(hours=24), g + pd.Timedelta(hours=48) - pd.Timedelta(minutes=1), freq="min")
    try:
        d = K.oku(k + "USDT", [(g + pd.Timedelta(days=j)).strftime("%Y-%m-%d") for j in (-1, 0, 1)])
        if d is None: return []
        d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        o, h, l, c, v = (d[s].fillna(0 if s == "qv" else np.nan).values.astype(float) for s in ("o", "h", "l", "c", "qv"))
        if np.isnan(c[720:]).any(): return []
        S = lambda x, w: pd.Series(x).rolling(w).sum().values; b = pd.Series(S(v, 720) / 720).shift(5).values; q24 = S(v, 1440); m = np.zeros(len(c), bool); R = []; son = -999
        for w in (1, 2, 3): m |= (c / np.r_[[np.nan] * w, c[:-w]] - 1 >= .02) & (S(v, w) / w >= 10 * b)
        for i in np.flatnonzero(m[1440:2870]) + 1440:
            if i - son < 360 or q24[i] < 1e5: continue
            son = i; g0 = o[i + 1]; z = min(i + 1441, len(c)); x = dict(coin=k, t=ix[i], t24=h[i + 1:z].max() / g0 - 1)
            for q in CK: x["taban" + q] = cik(o, h, l, c, i + 1, g0, CK[q], z) / g0 * M1 - M2
            for D in DD:
                r, kat, ar = olc(v, i, D, b[i]); e = i + 1 + D; g1 = o[e]; ks = kos(r, kat, ar, c[e - 1] > c[i]); x.update({f"r{D}": r, f"kat{D}": kat, f"up{D}": c[e - 1] > c[i], f"s{D}": h[e:z].max() / g1 - 1, f"g{D}": g1 / g0 - 1}, **{f"{n}{D}": bool(w) for n, w in ks.items()}); dus = np.flatnonzero(l[i + 1:e] <= .94 * g0)
                for q in CK:
                    x[f"gir{D}{q}"] = cik(o, h, l, c, e, g1, CK[q], z) / g1 * M1 - M2
                    if len(dus): u = w = min(.94 * g0, o[i + 1 + dus[0]])
                    else: u, w = g1, cik(o, h, l, c, e, g0, CK[q], z, max(g0, h[i + 1:e].max()))
                    hd = np.flatnonzero(h[i + 1:e] >= 1.10 * g0)
                    if q == "A" and len(hd) and (not len(dus) or hd[0] < dus[0]): u = w = 1.10 * g0
                    x[f"cik{D}{q}"], x[f"tas{D}{q}"] = u / g0 * M1 - M2, w / g0 * M1 - M2
            R.append(x)
        return R
    except Exception as e: return [dict(hata=f"{type(e).__name__} {str(e)[:60]}")]
def canli():
    KL = json.load(open(C.KART))
    for s in (A.alpha_liste(0, 0) or []): C.AMAP.setdefault(A.ALPHA_AD.get(s, s) + "USDT", s)
    def f(k):
        t = pd.Timestamp(k["t"]); d = C.kl(k["coin"] + "USDT", "1m", 1000, startTime=int((t - pd.Timedelta(minutes=720)).timestamp() * 1000))
        if d is None: return None
        d = C.temiz(d, pd.date_range(t - pd.Timedelta(minutes=720), min(d.index[-1], t + pd.Timedelta(minutes=30)), freq="min")); i = 720
        if len(d) < 732: return None
        v, c = d.qv.values, d.c.values; b = v[:715].mean(); x = dict(coin=k["coin"], t=t, grup=k["grup"], midas=k["midas"], tepe=k["tepe"], sonuc=k["sonuc"], simdi=k["simdi"])
        for D in DD: r, kat, ar = olc(v, i, D, b); x.update({f"r{D}": r, f"kat{D}": kat, f"up{D}": c[i + D] > c[i], **{f"{n}{D}": bool(w) for n, w in kos(r, kat, ar, c[i + D] > c[i]).items()}, f"g{D}": c[i + D] / d.o.iloc[i + 1] - 1})
        return x
    with ThreadPoolExecutor(8) as ex: return pd.DataFrame([x for x in ex.map(f, KL) if x])
def main():
    kontrol(H, "IVME-v1"); t0 = time.time(); Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; son = C.simdi().normalize() - pd.Timedelta(days=3); G = []
    def hr(k):
        a = C.kl(k + "USDT", "1h", 1000)
        if a is None or len(a) < 1000: return k, a
        b = C.kl(k + "USDT", "1h", 1000, endTime=int(a.index[0].timestamp() * 1000) - 1); return k, pd.concat([b, a]) if b is not None else a
    with ThreadPoolExecutor(12) as ex:
        for k, d in ex.map(hr, ac):
            if d is None: continue
            x = (d.h / d.l >= 1.02).groupby(d.index.floor("D")).any()
            for g in x.index[x]:
                if son - pd.Timedelta(days=57) <= g <= son and d.index[0] < g - pd.Timedelta(days=2): G.append((k, str(g), 0.))
    N = len(G); sec = [G[i] for i in np.random.default_rng(5).permutation(N)[6000:16000]]; print(N, len(sec), flush=True)
    with ProcessPoolExecutor(24) as ex: R = [r for z in ex.map(is_, sec, chunksize=20) for r in z]
    ht = [r for r in R if "hata" in r]; T = pd.DataFrame([r for r in R if "hata" not in r]); T.to_pickle("/tmp/ivme.pkl"); print(len(T), "tetik", len(ht), "hata", ht[:2], flush=True); ks = son - pd.Timedelta(days=19); a, b = (T.t < ks).values, (T.t >= ks).values; f = lambda x: f"%{100*x:+.2f}"; pc = lambda x: f"%{100*np.mean(x):.0f}" if len(x) else "—"
    L = ["# 🚀 Sinyalden sonra hacim ivmesi", "", f"{len(sec):,} yeni coin-gün, son 60 gün · {len(T):,} ani çıkış · spec `{H}`", "", "## Hacim artmaya devam ederse ne oluyor?", "", "| Sinyalden sonra | Hacim (sinyal anına göre) | Adet | O ana kadar yükseliş (ortanca) | SONRA 24s içinde +%10 | +%20 | +%50 |", "|" + "---|" * 7]
    for D in DD:
        for ad, m in (("sönüyor (<0,3)", T[f"r{D}"] < .3), ("azalıyor (0,3-1)", (T[f"r{D}"] >= .3) & (T[f"r{D}"] < 1)), ("sürüyor (1-2)", (T[f"r{D}"] >= 1) & (T[f"r{D}"] < 2)), ("ivmeleniyor (≥2)", T[f"r{D}"] >= 2), ("ivmeleniyor + fiyat üstte", T[f"guclu{D}"]), ("devasa: ≥100 kat + fiyat üstte", T[f"devasa{D}"])): X = T[m]; L.append(f"| {D} dk | {ad} | {len(X):,} | {f(X[f'g{D}'].median()) if len(X) else '—'} | {pc(X[f's{D}'] >= .1)} | {pc(X[f's{D}'] >= .2)} | {pc(X[f's{D}'] >= .5)} |")
    L += ["", "## İşlem yapılsa (masraf dahil)", "", "Koşulsuz, her sinyale girilse (seçim / sınav): " + " · ".join(f"{q}: {f(T['taban'+q][a].mean())} / {f(T['taban'+q][b].mean())}" for q in CK), ""]; Q = []
    for D in DD:
        for s in KS:
            m = T[f"{s}{D}"].values
            for q in CK:
                for ku in ("gir", "tut"):
                    y = T[f"gir{D}{q}"].where(m) if ku == "gir" else T[f"tas{D}{q}"].where(m, T[f"cik{D}{q}"]); w = m if ku == "gir" else np.ones(len(T), bool); u, z = y[a & w], y[b & w]; en = y[b & w].groupby(T.coin[b & w]).sum().nlargest(3).index
                    Q.append((D, s, q, ku, (a & m).sum(), (b & m).sum(), u.mean(), z.mean(), y[b & w & ~T.coin.isin(en).values].mean(), (z > 0).mean()))
    for ku, ad in (("gir", "Hacim ivmelenince GİR"), ("tut", "Sinyalde gir; hacim gelmezse ÇIK, gelirse TAŞI")):
        W = sorted([x for x in Q if x[3] == ku and x[4] >= 80], key=lambda x: -x[6]); L += [f"### {ad}: seçimde en iyi 10", "", "| Süre | Koşul | Çıkış | Koşulu tutan n (seçim / sınav) | Seçim | Sınav | Sınav, en iyi 3 coin hariç | Artıda |", "|" + "---|" * 8] + [f"| {x[0]} dk | {x[1]} | {x[2]} | {x[4]} / {x[5]} | {f(x[6])} | {f(x[7])} | {f(x[8])} | %{100*x[9]:.0f} |" for x in W[:10]] + [""]
    W = sorted([x for x in Q if x[4] >= 80], key=lambda x: -x[6]); x = W[0]; L += [f"## Karar: {'GEÇTİ' if x[6] > 0 and x[7] > 0 and x[8] > 0 and x[5] >= 40 else 'geçmedi'} ({x[0]} dk, {x[1]}, {x[2]}, {x[3]}; {len(Q)} birleşim)", "", "## Canlı sinyallerimiz (28.12'den beri)", ""]
    try:
        V = canli(); L += [f"{len(V)} sinyal", "", "| Sinyalden sonra | Hacim | Adet | +%10 gören | +%20 gören | +%50 gören | En iyiler |", "|" + "---|" * 7]
        for D in DD:
            for ad, m in (("<1", V[f"r{D}"] < 1), ("1-2", (V[f"r{D}"] >= 1) & (V[f"r{D}"] < 2)), ("≥2", V[f"r{D}"] >= 2), ("≥1 + fiyat üstte", V[f"surer{D}"]), ("devasa", V[f"devasa{D}"])): X = V[m]; L.append(f"| {D} dk | {ad} | {len(X)} | {pc(X.tepe >= .1)} | {pc(X.tepe >= .2)} | {pc(X.tepe >= .5)} | " + ", ".join(f"{r.coin} +%{100*r.tepe:.0f}" for r in X.nlargest(4, "tepe").itertuples()) + " |")
        L += ["", "En çok yükselen 12 sinyalde hacim ivmesi (3 / 5 / 10 dk): " + " · ".join(f"{r.coin} +%{100*r.tepe:.0f}: ×{r.r3:.1f} / ×{r.r5:.1f} / ×{r.r10:.1f}" for r in V.nlargest(12, "tepe").itertuples())]
    except Exception as e: L.append(f"canlı kısım hata: {type(e).__name__} {e}")
    L += ["", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_ivme_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
