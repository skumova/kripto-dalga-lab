# ONCESI-v1: python -m hacim.oncesi
import hashlib, json, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K, hacim.iz_kirilim as IK, hacim.hedef as HD
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_oncesi.json", "rb").read()).hexdigest()[:12]; KI = 1 + HD.GR.index(("T4", .10))
AD = {"son15": "son 15 dakikadaki yükseliş", "haz3": "ondan önceki 3 saatte fiyat", "haz24": "ondan önceki 24 saatte fiyat", "dar3": "önceki 3 saatin dalga genişliği", "sik": "sıkışma (3 saat / 24 saat dalga)", "hz3": "önceki 3 saatte hacim artışı", "h15": "son 15 dk hacim patlaması", "al3": "önceki 3 saatte alıcı payı", "al15": "son 15 dk alıcı payı", "buy": "ortalama işlem büyüklüğü artışı (3 saat)", "tep24": "24 saatlik tepeye uzaklık", "dip24": "24 saatlik dipten yükseklik", "stp": "24 saatlik tepeden beri geçen süre (saat)", "ons": "önceki 24 saatin en sert 1 saatlik çıkışı", "bas": "yükselen saat sayısı (son 8)", "kir": "önceki 3 saatin tepesini aşma"}; F = list(AD)
def ozet(d):
    """d: 1 dakikalık o,h,l,c,qv,n,tbq; son satır = sinyal dakikası (kapanmış); 1440 dakika"""
    if len(d) < 1200: return None
    c, h, l, q, n, b = (d[k].values.astype(float) for k in ("c", "h", "l", "qv", "n", "tbq")); g = c[-1]; a, z = slice(-195, -15), slice(0, -195); s = slice(-15, None); m = lambda x, y: x / y if y > 0 else np.nan; gen = lambda k: h[k].max() / l[k].min() - 1; sa = c[-1::-60][:9][::-1]; r60 = c[60:-15] / c[:-75] - 1
    return dict(son15=g / c[-16] - 1, haz3=c[-16] / c[-196] - 1, haz24=c[-16] / c[0] - 1, dar3=gen(a), sik=m(gen(a), gen(slice(0, -15))), hz3=m(q[a].mean(), q[z].mean()), h15=m(q[s].mean(), q[:-15].mean()), al3=m(b[a].sum(), q[a].sum()), al15=m(b[s].sum(), q[s].sum()), buy=m(m(q[a].sum(), n[a].sum()), m(q[z].sum(), n[z].sum())), tep24=g / h.max() - 1, dip24=g / l.min() - 1, stp=(len(h) - 1 - h[:-15].argmax()) / 60, ons=r60.max(), bas=float((np.diff(sa) > 0).sum()), kir=g / h[a].max() - 1)
def tam(d, ix):
    d = d.reindex(ix); d["c"] = d.c.ffill()
    for s in "hl": d[s] = d[s].fillna(d.c)
    for s in ("qv", "n", "tbq"): d[s] = d[s].fillna(0)
    return d.dropna(subset=["c"])
def yol(a):
    coin, t = a
    try:
        y = HD.yol(a)
        if y is None: return None
        ix = pd.date_range(t - pd.Timedelta(minutes=1439), t, freq="min"); d = K.oku(coin + "USDT", sorted({x.strftime("%Y-%m-%d") for x in (ix[0], ix[-1])}))
        if d is None: return None
        z = ozet(tam(d, ix)); return None if z is None else dict(net=y[KI], tepe=y[-1], **z)
    except Exception: return None
def auc(y, p, w=None): r = pd.Series(p).rank().values; n1 = y.sum(); n0 = len(y) - n1; return (r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0) if n1 and n0 else np.nan
class Lojistik:
    """L2 lojistik (C ile, sabit terim cezasız), Newton"""
    def __init__(s, C): s.C = C
    def fit(s, X, y, sample_weight):
        Z = np.column_stack([np.ones(len(X)), X]); b = np.zeros(Z.shape[1]); D = np.eye(len(b)); D[0, 0] = 0; w = sample_weight * s.C
        for _ in range(100):
            q = 1 / (1 + np.exp(-Z @ b)); g = Z.T @ (w * (q - y)) + D @ b; dl = np.linalg.solve((Z * (w * q * (1 - q))[:, None]).T @ Z + D, g); b -= dl
            if abs(dl).max() < 1e-9: break
        s.b = b; return s
    def predict_proba(s, X): q = 1 / (1 + np.exp(-(s.b[0] + X @ s.b[1:]))); return np.column_stack([1 - q, q])
def main():
    kontrol(H, "ONCESI-v1")
    t0 = time.time(); T = IK.ilk(pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"])); T = T[(T.model == "eski") & (T.gr == "hareketli")].reset_index(drop=True); an = list(dict.fromkeys(zip(T.coin, T.s)))
    with ProcessPoolExecutor(24) as ex: Y = dict(zip(an, ex.map(yol, an, chunksize=10)))
    R = pd.DataFrame([dict(coin=r.coin, s=r.s, d=r.d, w=r.w, **Y[(r.coin, r.s)]) for r in T.itertuples() if Y[(r.coin, r.s)]]).sort_values("s").reset_index(drop=True); R["ok"] = R.net >= .10 - 2 * HD.M - 1e-9; i, j = (R.d == "secim").values, (R.d == "sinav").values
    ref = R.loc[i, F]; don = lambda X: np.column_stack([np.nan_to_num(np.where(X[f].notna(), np.searchsorted(np.sort(ref[f].dropna().values), X[f].values) / ref[f].notna().sum(), .5), nan=.5) - .5 for f in F]); X = don(R); y = R.ok.values; w = R.w.values
    ogr = lambda m: Lojistik(.05).fit(X[m], y[m], sample_weight=w[m] / w[m].mean()); p = np.full(len(R), np.nan); ii = np.flatnonzero(i)
    for k in np.array_split(ii, 5): m = np.zeros(len(R), bool); m[np.setdiff1d(ii, k)] = True; p[k] = ogr(m).predict_proba(X[k])[:, 1]
    M = ogr(i); p[j] = M.predict_proba(X[j])[:, 1]; es = np.median(p[i]); o = lambda m: f"{m.sum()} | %{100*np.average(R.net[m], weights=w[m]):+.2f} | %{100*np.average(y[m], weights=w[m]):.0f}" if m.sum() else "0 | — | —"
    L = ["# Tutan ve tutmayan sinyaller, sinyalden önce farklı mıydı?", "", f"{len(R)} geçmiş ilk sinyal (hareketli) · {y.sum()} tanesi +%10'a ulaştı · spec `{H}` · masraf dahil", "", "## Tek tek farklar", "", "| Sinyalden önce | Tutan (ortanca) | Tutmayan (ortanca) | Ayırma 5 ay | Ayırma 45 gün | |", "|---|---|---|---|---|---|"]
    A = {f: [auc(y[m & R[f].notna().values], R[f].values[m & R[f].notna().values]) for m in (i, j)] for f in F}; tut = lambda a: (a[0] - .5) * (a[1] - .5) > 0 and min(abs(a[0] - .5), abs(a[1] - .5)) >= .04
    for f in sorted(F, key=lambda f: -min(abs(A[f][0] - .5), abs(A[f][1] - .5)) * (1 if (A[f][0] - .5) * (A[f][1] - .5) > 0 else -1)): L.append(f"| {AD[f]} | {R[f][y].median():.3g} | {R[f][~y].median():.3g} | {A[f][0]:.2f} | {A[f][1]:.2f} | {'✅' if tut(A[f]) else ''} |")
    rg = np.random.default_rng(7); RK = {f: R[f].fillna(R[f].median()).values for f in F}; s_ = []
    for _ in range(500): yy = y.copy(); yy[i] = rg.permutation(y[i]); yy[j] = rg.permutation(y[j]); s_.append(sum(tut([auc(yy[m], RK[f][m]) for m in (i, j)]) for f in F))
    kac = sum(tut(A[f]) for f in F); L += ["", f"İki dönemde de aynı yönde ayıran: **{kac}** · rastgele olsaydı ortalama {np.mean(s_):.1f} beklenirdi (şansla {kac}+ olma ihtimali %{100*np.mean(np.array(s_) >= kac):.0f})", "", "<sub>Ayırma: 0,50 = hiç fark yok, 1,00 = kusursuz</sub>", "", "## Hepsi birlikte", "", "| Dönem | Puan | Sinyal | Net/işlem | +%10'a ulaşan |", "|---|---|---|---|---|"]; g = {}
    for d, m in (("önceki 5 ay", i), ("son 45 gün", j)):
        for ad, u in (("üst yarı", p >= es), ("alt yarı", p < es)): L.append(f"| {d} | {ad} | {o(m & u)} |"); g[d, ad] = np.average(R.net[m & u], weights=w[m & u]) if (m & u).sum() else np.nan
        L.append(f"| {d} | en iyi %20 | {o(m & (p >= np.quantile(p[i], .8)))} |")
    gec = all(g[d, "üst yarı"] > 0 and g[d, "üst yarı"] - g[d, "alt yarı"] >= .005 for d in ("önceki 5 ay", "son 45 gün")) and (j & (p >= es)).sum() >= 30; L += ["", f"Birlikte ayırma: 5 ay {auc(y[i], p[i]):.2f}, 45 gün {auc(y[j], p[j]):.2f}", "", f"## Karar: {'GEÇTİ' if gec else 'geçmedi'}", "", "## Bugünkü sinyaller (sinyal anındaki hal)", ""]
    import hacim.canli_iz as C
    B = []
    for k in json.load(open(f"{HT.OUT}/canli_iz_kart.json")):
        if k["grup"] != "hareketli": continue
        t = pd.Timestamp(k["t"]); ms = int(t.timestamp() * 1000); a = C.kl(k["coin"] + "USDT", "1m", 720, endTime=ms); b = C.kl(k["coin"] + "USDT", "1m", 720, endTime=ms - 720 * 60000) if a is not None else None
        z = ozet(tam(pd.concat([b, a]), pd.date_range(t - pd.Timedelta(minutes=1439), t, freq="min"))) if b is not None else None
        if z: B.append(dict(coin=k["coin"], tp=k["tepe"], dp=k["dip"], t=t, **z))
    if B:
        B = pd.DataFrame(B); B["p"] = M.predict_proba(don(B))[:, 1]; B["yz"] = [(p[i] < x).mean() for x in B.p]; L += ["| Coin | Saat | Gördüğü tepe | Puan sırası | 3s önce | 24s önce | 3s hacim | 24s dipten | En sert 1s çıkış |", "|---|---|---|---|---|---|---|---|---|"] + [f"| {r.coin} | {r.t+pd.Timedelta(hours=3):%H:%M} | %{100*r.tp:+.0f} | %{100*r.yz:.0f} | %{100*r.haz3:+.1f} | %{100*r.haz24:+.1f} | ×{r.hz3:.1f} | %{100*r.dip24:+.0f} | %{100*r.ons:+.0f} |" for r in B.sort_values("tp", ascending=False).itertuples()]
    L += ["", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/iz_oncesi_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
