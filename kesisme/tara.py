"""KESİŞME anlık etiket taraması (1S + 4S, spot + Alpha). İsteğe bağlı: tetik/kesisme_tara.txt · Çıktı: sonuc/kesisme/tara.csv"""
import os, sys, time
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [KOK, os.path.join(KOK, "kesisme")]
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, anlik as A, ogren as K
PENCERE = {"1h": 24, "4h": 12}                                             # son 24 saat / son 2 gün
def main():
    S = K.al("exchangeInfo", {})["symbols"]; canli = {s["baseAsset"] for s in S if s["quoteAsset"] == "USDT" and s["status"] == "TRADING"}
    L = [(c, c + "USDT") for c in K.coinler() if c in canli]; al = A.alpha_liste(); L += [(A.ALPHA_AD[s], s) for s in al]; R = []; say = {}
    def bak(x):
        ad, s, tf = *x, None
        out = []
        for tf in PENCERE:
            k = A.kl(s, tf, 700)
            if k is None or len(k) < K.N + 2: out.append((tf, None)); continue
            d = K.hazirla(k[["t", "o", "h", "l", "c", "qv"]].values); f = d["f"]; n = len(f); sn = K.DILIM[tf][1]; g = f > 0; son = None
            for i in range(n - 1, K.N - 1, -1):
                if g[i] != g[i-1]: son = i; break
            r = dict(coin=ad, dilim=tf, evre="turuncu" if g[-1] else "yeşil", fiyat=d["c"][-1], hacim24=d["q"][-86400//sn:].sum() / 1e6, fark_yuzde=f[-1] / d["c"][-1] * 100, mum_sayisi=n)
            if son is not None:
                y = 0
                if g[son]:
                    while son - 1 - y >= K.N - 1 and not g[son-1-y]: y += 1
                hi, lo = d["h"][-50:].max(), d["l"][-50:].min()
                r.update(etiket_mum=n - 1 - son, etiket_saat=str(pd.Timestamp(int(d["t"][son]), unit="ms") + pd.Timedelta(hours=3))[:16], etiket_fiyat=d["c"][son], degisim=(d["c"][-1] / d["c"][son] - 1) * 100, yesil_mum=y, ust20=bool(d["c"][-1] > d["s20"][-1]), trend=bool(d["s20"][-1] > d["s50"][-1]), yer=(d["c"][-1] - lo) / (hi - lo) * 100 if hi > lo else 50, uc_yesil=bool(d["c"][-1] > d["c"][-2] > d["c"][-3] > d["c"][-4]), oturmamis=son < K.N - 1 + K.ISIN and n < 690)
            out.append((tf, r))
        return out
    with ThreadPoolExecutor(8) as ex:
        for o in ex.map(bak, L):
            for tf, r in o:
                say.setdefault(tf, [0, 0]); say[tf][0 if r else 1] += 1
                if r: R.append(r)
    T = pd.DataFrame(R); T["yeni"] = [bool(m <= PENCERE[t]) for m, t in zip(T.etiket_mum.fillna(9e9), T.dilim)]
    T.sort_values(["dilim", "evre", "etiket_mum"]).to_csv(os.path.join(KOK, "sonuc", "kesisme", "tara.csv"), index=False)
    print("tarama", time.strftime("%F %T UTC", time.gmtime()), "| spot", len(L) - len(al), "| alpha", len(al), "| dilim: (okunan, 300 mumu olmayan/okunamayan)", say, "|", A.ALPHA_NOT)
    print(T.groupby(["dilim", "evre"]).size().to_dict())
if __name__ == "__main__": main()
