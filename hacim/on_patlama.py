# ON-PATLAMA-v1: ilk patlama → sessizlik → ikinci patlama (AMP deseni). python -m hacim.on_patlama
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C
from hacim.hedef_uzat import ilkler
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_on_patlama.json", "rb").read()).hexdigest()[:12]; DK = pd.Timedelta(minutes=1); N0 = 3000
def is_(a):
    coin, t, tur = a; t = pd.Timestamp(t); ix = pd.date_range(t - N0 * DK, t + 1440 * DK, freq="min")
    try:
        if tur == "canli": d = [x for j in range(5) if (x := C.kl(coin + "USDT", "1m", 1000, startTime=int((ix[0] + j * 1000 * DK).timestamp() * 1000))) is not None and len(x)]; d = pd.concat(d) if d else None
        else: d = K.oku(coin + "USDT", [x.strftime("%Y-%m-%d") for x in pd.date_range(ix[0].normalize(), ix[-1].normalize())])
        if d is None: return None
        d = d[~d.index.duplicated()]; d = d.reindex(ix[ix <= d.index[-1]]); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        o, h, l, c = (d[s].values.astype(float) for s in "ohlc"); v = d.qv.fillna(0).values.astype(float); i = N0 + 1
        if len(d) < N0 + 1300 or np.isnan(c[:60]).all(): return None
        tb = v[:N0 - 1560].mean()
        if not tb > 0: return None
        w = v[N0 - 1560:N0 - 180].reshape(-1, 15).mean(1) / tb; p = np.flatnonzero(w >= 10); on = len(p) > 0; se = v[N0 - 210:N0 - 30].mean() <= tb; ge = False
        if on: q = c[N0 - 1560 + 15 * p[0] - 1]; ge = abs(c[N0 - 30] / q - 1) <= .03
        g = o[i]; H_, L_ = h[i:], l[i:]; x = np.flatnonzero(L_ <= .94 * g); y = np.flatnonzero(H_ >= 1.1 * g); x, y = x[0] if len(x) else 10**6, y[0] if len(y) else 10**6
        return dict(on=on, se=bool(se), gd=bool(ge), mfe=H_.max() / g - 1, mae=L_.min() / g - 1, net=(min(.94, o[i + x] / g) if x <= y and x < 10**6 else 1.1 if y < 10**6 else c[-1] / g) - 1.004)
    except Exception as e: return dict(hata=f"{type(e).__name__} {str(e)[:80]}")
def main():
    kontrol(H, "ON-PATLAMA-v1"); t0 = time.time(); T = pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"]); T = T[T.model == "eski"]; assert HT.SAHTE or T.coin.nunique() > 100; T["s"] = T.t + pd.to_timedelta(T.m - 720, unit="min"); E = pd.read_csv(C.CSV, parse_dates=["t"]); E = E[(E.guc >= 1) & (E.t < C.simdi() - pd.Timedelta(hours=24, minutes=5)) & ~E.coin.str.contains("·α")]; T = ilkler(pd.concat([T[["coin", "s", "w", "d"]], pd.DataFrame(dict(coin=E.coin, s=E.t, w=1., d="canli"))], ignore_index=True))
    with ProcessPoolExecutor(20) as ex: Z = list(ex.map(is_, [(r.coin, str(r.s), "canli" if r.d == "canli" else "ars") for r in T.itertuples()], chunksize=10))
    print("hata", [z for z in Z if z and "hata" in z][:3], sum(z is None for z in Z), flush=True); ok = [bool(z) and "hata" not in z for z in Z]; T = pd.concat([T.drop(columns="Index", errors="ignore")[ok].reset_index(drop=True), pd.DataFrame([z for z, k in zip(Z, ok) if k])], axis=1); GR = (("Öncesinde patlama yok", ~T.on), ("Öncesinde patlama var", T.on), ("Patlama + sonra sessizlik", T.on & T.se), ("**AMP deseni:** patlama + sessizlik + fiyat başa döndü", T.on & T.se & T.gd)); f = lambda x: f"%{100*x:+.2f}" if x == x else "—"; o_ = lambda x, y: np.average(y, weights=x.w) if len(x) else np.nan
    L = ["# 🔁 İlk patlama, sessizlik, ikinci patlama", "", f"{len(T)} sinyal · spec `{H}` · yön başı %0,20 masraf · hepsi (seçim / sınav / canlı)", "", "| Sinyalden önceki 26 saat | Adet | 24 saatte +%10 | +%30 | −%5 gördü | Net (stop %6, hedef %10) |", "|---|---|---|---|---|---|"]; R = {}
    for n, k in GR:
        X = [T[k & (T.d == d)] for d in ("secim", "sinav", "canli")]; R[n] = [(len(x), o_(x, x.net)) for x in X]; j = lambda y: " / ".join(f"%{100*o_(x, y(x)):.0f}" if len(x) else "—" for x in X); L.append(f"| {n} | {' / '.join(str(len(x)) for x in X)} | {j(lambda x: x.mfe >= .1)} | {j(lambda x: x.mfe >= .3)} | {j(lambda x: x.mae <= -.05)} | {' / '.join(f(z[1]) for z in R[n])} |")
    a, y = R[GR[3][0]], R[GR[0][0]]; g = all(p[1] > 0 and p[1] > q[1] for p, q in zip(a, y)) and a[1][0] >= 30; L += ["", f"## Karar: {'GEÇTİ' if g else 'geçmedi'}", "", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_on_patlama_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
