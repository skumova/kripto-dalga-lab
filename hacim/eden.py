# EDEN-IZI-v1: python -m hacim.eden
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.iz_kirilim as IK
from hacim.oncesi import yol
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_eden.json", "rb").read()).hexdigest()[:12]
def main():
    kontrol(H, "EDEN-IZI-v1"); t0 = time.time(); T = IK.ilk(pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"])); T = T[T.model == "eski"].reset_index(drop=True); an = list(dict.fromkeys(zip(T.coin, T.s)))
    with ProcessPoolExecutor(24) as ex: Y = dict(zip(an, ex.map(yol, an, chunksize=10)))
    R = pd.DataFrame([dict(coin=r.coin, s=r.s, d=r.d, w=r.w, gr=r.gr, **Y[(r.coin, r.s)]) for r in T.itertuples() if Y[(r.coin, r.s)]]); K = {"1 24 saatin tepesinde": R.tep24 >= -.005, "2 alıcı ≥%70": R.al15 >= .70, "3 en az 5/8 saat yükselen": R.bas >= 5, "4 öncesi sakin": (R.haz3.abs() <= .03) & (R.hz3 <= 1.5)}; R["tam"] = np.logical_and.reduce(list(K.values())); R["yari"] = K["1 24 saatin tepesinde"] & K["2 alıcı ≥%70"]
    f = lambda x: f"{len(x)} | %{100*np.average(x.net, weights=x.w):+.2f} | %{100*np.average(x.tepe >= .10, weights=x.w):.0f}" if len(x) >= 10 else f"{len(x)} | — | —"; L = ["# EDEN'in parmak izi başka coinlerde de çalışıyor mu?", "", f"spec `{H}` · çıkış +%10 / stop %6 · masraf dahil", "", "| Grup | Dönem | Koşul | Sinyal | Net/işlem | +%10 gören |", "|---|---|---|---|---|---|"]; g = {}
    for gr in ("hareketli", "sessiz"):
        for d, da in (("secim", "önceki 5 ay"), ("sinav", "son 45 gün")):
            z = R[(R.gr == gr) & (R.d == d)]
            for ad, m in [("EDEN kalıbı (4 şart)", z.tam), ("kalıp yok", ~z.tam), ("yalnız tepe + alıcı", z.yari)] + [(k, v[z.index]) for k, v in K.items()]: L.append(f"| {gr} | {da} | {ad} | {f(z[m])} |")
            if gr == "hareketli": a, b = z[z.tam], z[~z.tam]; g[d] = (np.average(a.net, weights=a.w) if len(a) else np.nan, np.average(b.net, weights=b.w), len(a))
    ok = all(a > 0 and a - b >= .005 and n >= 30 for a, b, n in g.values()); L += ["", f"## Karar: {'GEÇTİ' if ok else 'geçmedi'}", "", f"<sub>{time.time()-t0:.0f} sn</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/iz_eden_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
