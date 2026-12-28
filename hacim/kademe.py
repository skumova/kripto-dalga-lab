# KADEME-v1: python -m hacim.kademe
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K, hacim.iz_kirilim as IK
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_kademe.json", "rb").read()).hexdigest()[:12]; M = .004; HD = (.10, .15, .20); KL = {"K1": .10, "K2": .20, "K3": 9.}; PL = [(h, "hepsi", "-") for h in HD] + [(h, s, k) for h in HD for s in ("ana para", "yarısı") for k in KL]
def sim(o, h, l, c, hd, sat, kal):
    g = o[0]; n = 1440; a = np.flatnonzero(l[:n] <= .94 * g); b = np.flatnonzero(h[:n] >= (1 + hd) * g); a, b = a[0] if len(a) else 10 ** 7, b[0] if len(b) else 10 ** 7; net = lambda f: f * (1 - M) - (1 + M)      # satış geliri (1 birim ana para)
    if a <= b and a < 10 ** 7: return net(min(.94, o[a] / g))
    if b == 10 ** 7: return net(c[min(n, len(c)) - 1] / g)
    f = 1. if sat == "hepsi" else 1 / (1 + hd) if sat == "ana para" else .5
    if f == 1.: return net(1 + hd)
    O, H_, L, C = o[b + 1:], h[b + 1:], l[b + 1:], c[b + 1:]
    if not len(O): r = 1 + hd
    else:
        iz = KL[kal]; tp = np.maximum.accumulate(np.r_[max(h[b], (1 + hd) * g), H_[:-1]]); sv = np.maximum(g, (1 - iz) * tp); x = np.flatnonzero(L <= sv); r = min(sv[x[0]], O[x[0]]) / g if len(x) else C[-1] / g
    return net(f * (1 + hd) + (1 - f) * r)
def yol(a):
    coin, t = a
    try:
        ix = pd.date_range(t + pd.Timedelta(minutes=1), periods=4320, freq="min"); d = K.oku(coin + "USDT", sorted({x.strftime("%Y-%m-%d") for x in pd.date_range(ix[0].normalize(), ix[-1].normalize())}))
        if d is None: return None
        ix = ix[ix <= d.index.max()]; d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        d = d.dropna(subset=["o"])
        if len(d) < 300: return None
        o, h, l, c = (d[s].values for s in "ohlc"); return [sim(o, h, l, c, *p) for p in PL] + [h.max() / o[0] - 1]
    except Exception: return None
def main():
    kontrol(H, "KADEME-v1"); t0 = time.time(); T = IK.ilk(pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"])); T = T[(T.model == "eski") & (T.gr == "hareketli")]; an = list(dict.fromkeys(zip(T.coin, T.s)))
    with ProcessPoolExecutor(24) as ex: Y = dict(zip(an, ex.map(yol, an, chunksize=10)))
    T = T[[Y[x] is not None for x in zip(T.coin, T.s)]].reset_index(drop=True); N = np.array([Y[x] for x in zip(T.coin, T.s)], float); i, j = (T.d == "secim").values, (T.d == "sinav").values; wi, wj = T.w.values[i], T.w.values[j]; a, b = np.average(N[i][:, :-1], axis=0, weights=wi), np.average(N[j][:, :-1], axis=0, weights=wj); k = int(a.argmax()); L = ["# +%10'da ana parayı çek, kârı bırak: işe yarıyor mu?", "", f"Hareketli coinlerde {len(T):,} geçmiş ilk sinyal ({i.sum()} seçim, {j.sum()} sınav) · spec `{H}` · masraf dahil, ilk stop %6", "", "| Hedef | Satılan | Kalan parça | Önceki 5 ay | Son 45 gün | En kötü ay |", "|---|---|---|---|---|---|"]; ay = T.s.dt.strftime("%Y-%m"); KA = {"-": "—", "K1": "stop girişte, tepeden %10", "K2": "stop girişte, tepeden %20", "K3": "yalnız stop girişte"}
    for x, p in enumerate(PL): m = min(np.average(N[(ay == u).values, x], weights=T.w[ay == u]) for u in ay.unique() if (ay == u).sum() >= 30); L.append(f"| +%{100*p[0]:.0f} | {p[1]} | {KA[p[2]]} | %{100*a[x]:+.2f} | %{100*b[x]:+.2f} | %{100*m:+.2f} |")
    tp = N[:, -1]; g = lambda e, y: 100 * np.average(tp[y] >= e, weights=T.w.values[y]); v = tp >= .10; L += ["", f"3 gün içinde +%10 gören %{g(.10,i|j):.0f}; bunların içinde +%20'yi de gören %{100*np.average(tp[v]>=.2,weights=T.w.values[v]):.0f}, +%30 %{100*np.average(tp[v]>=.3,weights=T.w.values[v]):.0f}, +%50 %{100*np.average(tp[v]>=.5,weights=T.w.values[v]):.0f}", "", f"Seçilen: +%{100*PL[k][0]:.0f} · {PL[k][1]} · {KA[PL[k][2]]} → seçim %{100*a[k]:+.2f}, sınav %{100*b[k]:+.2f} (yürürlükteki %{100*a[0]:+.2f} / %{100*b[0]:+.2f})", "", f"## Karar: {'GEÇTİ' if a[k] >= a[0] + .0015 and b[k] >= b[0] + .0015 else 'geçmedi'}", "", f"{time.time()-t0:.0f} sn"]; print("\n".join(L)); open(f"{HT.OUT}/iz_kademe_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
