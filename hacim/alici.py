# ALICI-v1: hacim ivmesinde alıcı mı satıcı mı baskın, fark ediyor mu? python -m hacim.alici
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C, hacim.ivme as I
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_alici.json", "rb").read()).hexdigest()[:12]
def is_(a):
    k, g, _ = a; g = pd.Timestamp(g); ix = pd.date_range(g - pd.Timedelta(hours=24), g + pd.Timedelta(hours=48) - pd.Timedelta(minutes=1), freq="min")
    try:
        d = K.oku(k + "USDT", [(g + pd.Timedelta(days=j)).strftime("%Y-%m-%d") for j in (-1, 0, 1)])
        if d is None: return []
        d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        o, h, l, c, v, tb = (d[s].fillna(0 if s in ("qv", "tbq") else np.nan).values.astype(float) for s in ("o", "h", "l", "c", "qv", "tbq"))
        if np.isnan(c[720:]).any(): return []
        S = lambda x, w: pd.Series(x).rolling(w).sum().values; b = pd.Series(S(v, 720) / 720).shift(5).values; q24 = S(v, 1440); m = np.zeros(len(c), bool); R = []; son = -999
        for w in (1, 2, 3): m |= (c / np.r_[[np.nan] * w, c[:-w]] - 1 >= .02) & (S(v, w) / w >= 10 * b)
        for i in np.flatnonzero(m[1440:2870]) + 1440:
            if i - son < 360 or q24[i] < 1e5: continue
            son = i; e = i + 6; z = min(i + 1441, len(c)); g1 = o[e]; r, kat, _x = I.olc(v, i, 5, b[i]); vs, ts = v[i + 1:e].sum(), tb[i + 1:e].sum(); v0, t0 = v[i - 2:i + 1].sum(), tb[i - 2:i + 1].sum(); a, y = np.flatnonzero(l[e:z] <= .94 * g1), np.flatnonzero(h[e:z] >= 1.10 * g1); a, y = a[0] if len(a) else 9999, y[0] if len(y) else 9999
            R.append(dict(coin=k, t=ix[i], r=r, kat=kat, up=c[e - 1] > c[i], al=ts / vs if vs > 0 else np.nan, al0=t0 / v0 if v0 > 0 else np.nan, ral=(ts / 5) / max(t0 / 3, 1e-9), s=h[e:z].max() / g1 - 1, once=int(y < a), net=I.cik(o, h, l, c, e, g1, (.06, .10, 0), z) / g1 * .996 - 1.004))
        return R
    except Exception as e: return [dict(hata=f"{type(e).__name__} {str(e)[:60]}")]
def main():
    kontrol(H, "ALICI-v1"); t0 = time.time(); Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; son = C.simdi().normalize() - pd.Timedelta(days=3); G = []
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
    print(sum("hata" in r for r in R), "hata", [r for r in R if "hata" in r][:2]); T = pd.DataFrame([r for r in R if "hata" not in r]); ks = son - pd.Timedelta(days=19); a, b = (T.t < ks).values, (T.t >= ks).values; f = lambda x: f"%{100*x:+.2f}"; pc = lambda x: f"%{100*np.mean(x):.0f}" if len(x) else "—"
    T["al"] = T.al.fillna(.5); iv = (((T.r >= 2) | ((T.r >= 1) & (T.kat >= 100))) & T.up).values; L = ["# 🟢 Hacmi alıcı mı getiriyor, satıcı mı?", "", f"{len(sec):,} coin-gün · {len(T):,} ani çıkış, {iv.sum()} tanesinde hacim ivmelendi · spec `{H}`", ""]
    def tab(ad, w, G):
        L.extend([f"## {ad}", "", "| Grup | Adet (seçim / sınav) | Sonra +%10 (seçim / sınav) | Sonra +%20 (toplam) | Önce +%10, sonra −%6 (toplam) | İşlem neti (seçim / sınav) |", "|" + "---|" * 6]); [L.append(f"| {n} | {(w&m&a).sum()} / {(w&m&b).sum()} | {pc(T.s[w&m&a]>=.1)} / {pc(T.s[w&m&b]>=.1)} | {pc(T.s[w&m]>=.2)} | {pc(T.once[w&m])} | {f(T.net[w&m&a].mean())} / {f(T.net[w&m&b].mean())} |") for n, m in G]; L.append("")
    al = T["al"].values; ral = T.ral.values; dg = (T["al"] - T.al0).values; PG = [("alıcı < %40", al < .4), ("%40-45", (al >= .4) & (al < .45)), ("%45-50", (al >= .45) & (al < .5)), ("%50-55", (al >= .5) & (al < .55)), ("%55-60", (al >= .55) & (al < .6)), ("≥ %60", al >= .6)]
    tab("Hacmi ivmelenenler: sinyalden sonraki 5 dakikada alıcı payı", iv, PG); tab("Hacmi ivmelenenler: ALIŞ hacmi kaç katına çıktı", iv, [("< 1", ral < 1), ("1-2", (ral >= 1) & (ral < 2)), ("2-4", (ral >= 2) & (ral < 4)), ("≥ 4", ral >= 4)]); tab("Hacmi ivmelenenler: alıcı payı sinyal anına göre", iv, [("düştü (5 puandan çok)", dg < -.05), ("aynı", abs(dg) <= .05), ("arttı (5 puandan çok)", dg > .05)]); tab("Hacmi ivmelenMEYENLER: alıcı payı", ~iv, PG); tab("Hacim ivmesi ≥1 ve ALIŞ hacmi ≥2 kat (yeni tanım) ile eski tanım", np.ones(len(T), bool), [("eski: hacim ivmesi", iv), ("yeni: ALIŞ hacmi ≥2 kat + fiyat üstte", (ral >= 2) & T.up.values), ("yeni + alıcı ≥ %50", (ral >= 2) & T.up.values & (al >= .5))])
    G2 = []
    for th in (.4, .45, .5):
        d = [np.mean(T.s[iv & (al >= th) & q] >= .1) - np.mean(T.s[iv & (al < th) & q] >= .1) for q in (a, b)]; G2.append((th, *d)); L.append(f"- Alıcı ≥ %{100*th:.0f} şartı: +%10 görme farkı seçimde {100*d[0]:+.0f} puan, sınavda {100*d[1]:+.0f} puan")
    g = [x for x in G2 if min(x[1:]) >= .05]; L += ["", f"## Karar: {'uyarı şartı alıcı ≥ %' + format(100*max(g, key=lambda x: x[2])[0], '.0f') if g else 'eşik konmaz, alıcı payı uyarıda bilgi olarak yazılır'}", "", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_alici_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
