# IVME-CIKIS-v1: hacim sürdükçe çıkma. python -m hacim.ivme_cikis
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C, hacim.ivme as I
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_ivme_cikis.json", "rb").read()).hexdigest()[:12]; GR = [(e, s, g) for e in (.5, 1.) for s in (.03, .06) for g in (.03, .05, .10)]
def tut(o, l, h, c, v5, i, g0, s0, e, s, g, son):
    """i = giriş mumu. Karar önceki mumun hacmiyle verilir (geleceği görmez)."""
    tp = g0
    for j in range(i, son):
        sv = (1 - s) * g0
        if v5[j - 1] < e * s0 and tp >= 1.03 * g0: sv = max(sv, (1 - g) * tp)
        if l[j] <= sv: return min(sv, o[j])
        tp = max(tp, h[j])
    return c[son - 1]
def is_(a):
    k, g, _ = a; g = pd.Timestamp(g); ix = pd.date_range(g - pd.Timedelta(hours=24), g + pd.Timedelta(hours=48) - pd.Timedelta(minutes=1), freq="min")
    try:
        d = K.oku(k + "USDT", [(g + pd.Timedelta(days=j)).strftime("%Y-%m-%d") for j in (-1, 0, 1)])
        if d is None: return []
        d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        o, h, l, c, v = (d[s].fillna(0 if s == "qv" else np.nan).values.astype(float) for s in ("o", "h", "l", "c", "qv"))
        if np.isnan(c[720:]).any(): return []
        S = lambda x, w: pd.Series(x).rolling(w).sum().values; b = pd.Series(S(v, 720) / 720).shift(5).values; q24 = S(v, 1440); v5 = S(v, 5) / 5; m = np.zeros(len(c), bool); R = []; son = -999
        for w in (1, 2, 3): m |= (c / np.r_[[np.nan] * w, c[:-w]] - 1 >= .02) & (S(v, w) / w >= 10 * b)
        for i in np.flatnonzero(m[1440:2870]) + 1440:
            if i - son < 360 or q24[i] < 1e5: continue
            son = i; g0 = o[i + 1]; z = min(i + 1441, len(c)); s0 = v[i - 2:i + 1].mean(); n = lambda p: p / g0 * .996 - 1.004; x = dict(coin=k, t=ix[i], t24=h[i + 1:z].max() / g0 - 1, T3=n(I.cik(o, h, l, c, i + 1, g0, (.03, .03, .03), z)), A=n(I.cik(o, h, l, c, i + 1, g0, (.06, .10, 0), z)))
            for q in GR: x[str(q)] = n(tut(o, l, h, c, v5, i + 1, g0, s0, *q, z))
            R.append(x)
        return R
    except Exception as e: return [dict(hata=f"{type(e).__name__} {str(e)[:60]}")]
def main():
    kontrol(H, "IVME-CIKIS-v1"); t0 = time.time(); Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; son = C.simdi().normalize() - pd.Timedelta(days=3); G = []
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
    N = len(G); sec = [G[i] for i in np.random.default_rng(5).permutation(N)[6000:]]
    with ProcessPoolExecutor(24) as ex: R = [r for z in ex.map(is_, sec, chunksize=20) for r in z]
    print(sum("hata" in r for r in R), "hata", [r for r in R if "hata" in r][:2]); T = pd.DataFrame([r for r in R if "hata" not in r]); ks = son - pd.Timedelta(days=19); a, b = (T.t < ks).values, (T.t >= ks).values; f = lambda x: f"%{100*x:+.2f}"; Q = []
    for q in ["T3", "A"] + [str(q) for q in GR]:
        y = T[q]; en = y[b].groupby(T.coin[b]).sum().nlargest(3).index; Q.append((q, y[a].mean(), y[b].mean(), y[b & ~T.coin.isin(en).values].mean(), (y > 0).mean(), (y >= .2).mean(), y[T.t24 >= .3].mean()))
    W = Q[:2] + sorted(Q[2:], key=lambda x: -x[1]); ad = lambda q: {"T3": "**Canlı kuralımız** (%3 stop, tepeden %3)", "A": "**Stop %6, hedef %10**"}.get(q) or "hacim ≥{}× sürdükçe tut; stop %{:.0f}; sonra tepeden %{:.0f}".format(*[x * (1 if i == 0 else 100) for i, x in enumerate(eval(q))])
    L = ["# 🚀 Hacim sürdükçe çıkma", "", f"{len(sec):,} coin-gün · {len(T):,} ani çıkış ({a.sum()} seçim, {b.sum()} sınav) · spec `{H}`", "", "| Çıkış | Seçim | Sınav | Sınav, en iyi 3 coin hariç | Artıda | +%20 üstü biten | Çok yükselenlerde (24s tepe ≥ %30) ortalama |", "|" + "---|" * 7] + [f"| {ad(x[0])} | {f(x[1])} | {f(x[2])} | {f(x[3])} | %{100*x[4]:.0f} | %{100*x[5]:.1f} | {f(x[6])} |" for x in W]; x, t3, ax = W[2], Q[0], Q[1]; g = x[1] > max(0, t3[1], ax[1]) and x[2] > max(0, t3[2], ax[2]) and x[3] > 0; y = x[1] > t3[1] and x[2] > t3[2]
    L += ["", f"## Karar: {'GEÇTİ' if g else 'canlı çıkış kuralı adayı (bizimkinden iyi, ama tek başına kârlı değil)' if y else 'geçmedi'}", "", f"{(T.t24>=.3).sum()} çıkış 24 saatte +%30 gördü · {time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_ivme_cikis_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
