# ATES-1DK-v1: 1-2-3-5 dakikalık başlangıç tetikleri. python -m hacim.ates1
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_ates1.json", "rb").read()).hexdigest()[:12]; TT = ["1dk", "2dk", "3dk", "5dk", "sessiz3"]
ORN = [("BANANA", "2026-12-28 18:55"), ("CETUS", "2026-12-29 15:55"), ("HOME", "2026-12-21 09:50"), ("PARTI", "2026-10-29 16:35"), ("STRK", "2026-12-03 07:40"), ("ALGO", "2026-12-04 23:30"), ("CKB", "2026-12-04 20:50")]
def ck(o, h, l, c, i, st, he):
    g = o[i]; x, y = np.flatnonzero(l[i:i + 1440] <= (1 - st) * g), np.flatnonzero(h[i:i + 1440] >= (1 + he) * g); x, y = x[0] if len(x) else 9999, y[0] if len(y) else 9999
    return (min((1 - st) * g, o[i + x]) / g if x <= y and x < 9999 else 1 + he if y < 9999 else c[min(i + 1439, len(c) - 1)] / g) * .996 - 1.004
def is_(a):
    k, g, pat = a; g = pd.Timestamp(g); ix = pd.date_range(g - pd.Timedelta(hours=24), g + pd.Timedelta(hours=48) - pd.Timedelta(minutes=1), freq="min")
    try:
        d = K.oku(k + "USDT", [(g + pd.Timedelta(days=j)).strftime("%Y-%m-%d") for j in (-1, 0, 1)])
        if d is None: return []
        d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        o, h, l, c, v, tb, n = (d[s].fillna(0 if s in ("qv", "tbq", "n") else np.nan).values.astype(float) for s in ("o", "h", "l", "c", "qv", "tbq", "n"))
        if np.isnan(c[720:]).any(): return []
        S = lambda x, w: pd.Series(x).rolling(w).sum().values; b = pd.Series(S(v, 720) / 720).shift(5).values; q24 = S(v, 1440); R = []
        for t in TT:
            w = 3 if t == "sessiz3" else int(t[0]); r = c / np.r_[[np.nan] * w, c[:-w]] - 1; vw = S(v, w) / w; m = (vw >= 20 * b) & (r < .007) & (r >= 0) if t == "sessiz3" else (r >= .02) & (vw >= 10 * b); son = -999
            for i in np.flatnonzero(m[1440:2880]) + 1440:
                if i - son < 360 or q24[i] < 1e5: continue
                son = i; e = o[i + 1]; s = l[i - 10:i + 1].min(); a, z = np.flatnonzero(l[i + 1:i + 241] <= s), np.flatnonzero(h[i + 1:i + 241] >= 1.08 * e); a, z = a[0] if len(a) else 999, z[0] if len(z) else 999; al = tb[i - 2:i + 1].sum() / max(v[i - 2:i + 1].sum(), 1)
                R.append((k, ix[i], t, bool(v[i] > v[i - 1] > v[i - 2]), al, pat, 100 * (e / s - 1), int(z < a), int(a < z), *[ck(o, h, l, c, i + 1, *q) for q in ((.06, .10), (.03, .10), (.03, .05))]))
        return R
    except Exception: return []
def main():
    kontrol(H, "ATES-1DK-v1"); t0 = time.time(); Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] not in ("BTC", "ETH", "BNB")]; son = C.simdi().normalize() - pd.Timedelta(days=3); G = []
    def hr(k):
        a = C.kl(k + "USDT", "1h", 1000)
        if a is None or len(a) < 1000: return k, a
        b = C.kl(k + "USDT", "1h", 1000, endTime=int(a.index[0].timestamp() * 1000) - 1); return k, pd.concat([b, a]) if b is not None else a
    with ThreadPoolExecutor(12) as ex:
        for k, d in ex.map(hr, ac):
            if d is None: continue
            p = (d.h / d.o >= 1.08).astype(int).rolling(720, min_periods=1).sum().shift(1); x = (d.h / d.l >= 1.02).groupby(d.index.floor("D")).any()
            for g in x.index[x]:
                if son - pd.Timedelta(days=57) <= g <= son and d.index[0] < g - pd.Timedelta(days=2): G.append((k, str(g), float(p.asof(g))))
    N = len(G); sec = [G[i] for i in np.random.default_rng(5).permutation(N)[:6000]]; print(N, "coin-gün", f"{time.time()-t0:.0f} sn", flush=True)
    with ProcessPoolExecutor(24) as ex: R = [r for z in ex.map(is_, sec, chunksize=20) for r in z]
    T = pd.DataFrame(R, columns=["coin", "t", "tet", "art", "al", "pat", "imp", "dev", "fit", "A", "C", "D"]); ks = son - pd.Timedelta(days=19); a, b = (T.t < ks).values, (T.t >= ks).values; f = lambda x: f"%{100*x:+.2f}"
    L = ["# ⏱️ 1-2-3 dakikalık mumlarda başlangıç", "", f"{len(sec):,} coin-gün ({N:,} içinden rastgele), son 60 gün · {len(T):,} tetik · spec `{H}`", "", "## Örnek coinler, dakika dakika hacim katı", "", "| Coin | Hacmin patladığı dakika (TR) | −5 … +8 dk hacim katı (patlama **kalın**) | O dakika fiyat | 3 dk sonra | 5 dk sonra | 15 dk sonra | 4 saatte tepe |", "|" + "---|" * 8]
    for k, t in ORN:
        t = pd.Timestamp(t); d = C.kl(k + "USDT", "1m", 1000, startTime=int((t - pd.Timedelta(hours=12)).timestamp() * 1000))
        if d is None: continue
        v = d.qv; b_ = v.rolling(660, min_periods=300).mean().shift(5); e = d[(d.index >= t - pd.Timedelta(minutes=20)) & (d.index <= t + pd.Timedelta(minutes=5))].index; z = [x for x in e if v[x] >= 10 * b_[x]]
        if not z: L.append(f"| {k} | bulunamadı |" + " |" * 6); continue
        i = d.index.get_loc(z[0]); g = d.o.iloc[i]; y = lambda j: f"{100*(d.c.iloc[i+j]/g-1):+.1f}%"; L.append(f"| {k} | {z[0]+C.TR:%d.%m %H:%M} | " + " ".join(f"**{v.iloc[j]/b_.iloc[i]:.0f}**" if j == i else f"{v.iloc[j]/b_.iloc[i]:.0f}" for j in range(i - 5, i + 9)) + f" | {y(0)} | {y(3)} | {y(5)} | {y(15)} | +%{100*(d.h.iloc[i:i+240].max()/g-1):.0f} |")
    L += ["", "## Hangi süre daha iyi?", "", "| Tetik | Adet seçim / sınav | Girişte fiyat ne kadar yükselmiş (ortanca) | Devam (4s +%8) | Fitil | A stop 6 hedef 10 | C stop 3 hedef 10 | D stop 3 hedef 5 |", "|" + "---|" * 8]
    for t in TT: m = (T.tet == t).values; L.append(f"| {t} | {(m&a).sum():,} / {(m&b).sum():,} | %{T.imp[m].median():.1f} | %{100*T.dev[m&a].mean():.0f} / %{100*T.dev[m&b].mean():.0f} | %{100*T.fit[m].mean():.0f} | " + " | ".join(f"{f(T[q][m&a].mean())} / {f(T[q][m&b].mean())}" for q in "ACD") + " |")
    ar, al, pt = T.art.values, (T.al >= .6).values, (T["pat"] >= 3).values; SZ = {"yok": ar | ~ar, "hacim artıyor": ar, "alıcı ≥%60": al, "ayda ≥3 sıçrama": pt, "artıyor + alıcı": ar & al, "artıyor + sıçrama": ar & pt, "hepsi": ar & al & pt}; Q = []
    for t in TT:
        for s, m in SZ.items():
            m = m & (T.tet == t).values; u, w = m & a, m & b
            for q in "ACD":
                z = T[w].groupby("coin")[q].agg(["sum", "size"]).sort_values("sum").iloc[:-3]; Q.append((t, s, q, u.sum(), w.sum(), T[q][u].mean(), T[q][w].mean(), z["sum"].sum() / max(z["size"].sum(), 1), T.dev[m].mean()))
    Q = sorted([x for x in Q if x[3] >= 100], key=lambda x: -x[5]); L += ["", "## Kesişim: seçimde en iyi 12", "", "| Tetik | Süzgeç | Çıkış | n | Devam | Seçim | Sınav | Sınav, en iyi 3 coin hariç |", "|" + "---|" * 8] + [f"| {t} | {s} | {q} | {n1} / {n2} | %{100*dv:.0f} | {f(x)} | {f(y)} | {f(z)} |" for t, s, q, n1, n2, x, y, z, dv in Q[:12]]; x = Q[0]; L += ["", f"## Karar: {'GEÇTİ' if x[5] > 0 and x[6] > 0 and x[7] > 0 and x[4] >= 50 else 'geçmedi'} ({len(Q)} birleşim denendi)", "", f"{time.time()-t0:.0f} sn · alım önerisi değildir"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_ates1_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
