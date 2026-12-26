"""İstek üzerine tek dilimde KESİŞME etiketi taraması (spot + Alpha). tetik/kesisme_dilim.txt: "1h <zaman>" · Çıktı: sonuc/kesisme/dilim.csv"""
import os, sys, time
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [KOK, os.path.join(KOK, "kesisme")]
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, anlik as A, ogren as K, harita as M, tara as Z
def main():
    tf = open(os.path.join(KOK, "tetik", "kesisme_dilim.txt")).read().split()[0]; assert tf in ("1h", "2h", "4h", "6h", "12h", "1d"); sn = M.SN[tf] * 1000; simdi = time.time() * 1000
    S = K.al("exchangeInfo", {})["symbols"]; canli = {s["baseAsset"] for s in S if s["quoteAsset"] == "USDT" and s["status"] == "TRADING"}; L = [(c, c + "USDT", 0) for c in K.coinler() if c in canli]
    try: L += [(A.ALPHA_AD[s], s, 1) for s in A.alpha_liste()]
    except Exception as e: print("Alpha okunamadı:", e)
    def bak(x):
        ad, s, alfa = x
        try:
            if alfa: k = A.kl(s, tf, 1000); d = K.hazirla(k[["t", "o", "h", "l", "c", "qv"]].values) if k is not None and len(k) >= 60 else None
            else: d = Z.cek(ad, tf)
        except Exception: d = None
        if d is None: return "yok"
        n = len(d["c"]); O = [z for z in M.olaylar(d) if z[2] in ("T0", "Y0")]
        if simdi - d["t"][-1] > 3 * sn or not O: return None
        i, y, e, _ = O[-1]; c, h, l = d["c"], d["h"], d["l"]; hi, lo = h[i-49:i+1].max(), l[i-49:i+1].min(); m = min(max(3 * d["atr"][-1] / c[-1], .05), .25)
        return dict(coin=ad, alfa=alfa, etiket="turuncu" if e == "T0" else "yeşil", saat=Z.tr(d["t"][i]).strftime("%d.%m %H:%M"), mum=n-1-i, evre=y, etiket_fiyat=c[i], fiyat=c[-1], degisim=(c[-1]/c[i]-1)*100, hacim=d["q"][-86400000//sn:].sum() if tf != "1d" else d["q"][-1], ust20=c[-1] > d["s20"][-1], s20=d["s20"][-1],
                    yeni_mum=bool(e == "T0" and Z.yeni_mum(d, i)), uc_yesil=bool(c[i] > c[i-1] > c[i-2] > c[i-3]), tepede=bool((c[i]-lo) / (hi-lo) > 2/3) if hi > lo else False, stop=c[-1]*(1-m), hedef=c[-1]*(1+m), kalan=(Z.tahmin(d) or 99) if d["f"][-1] <= 0 else 0)
    with ThreadPoolExecutor(10) as ex: R = list(ex.map(bak, L))
    print(tf, "taranan", len(L), "alpha", sum(x[2] for x in L), "okunamayan/kısa", R.count("yok"), time.strftime("%F %T UTC", time.gmtime()))
    T = pd.DataFrame([r for r in R if isinstance(r, dict)]); T = T[(T.etiket == "yeşil") | (T.mum <= 72)].sort_values(["etiket", "mum"]); T.to_csv(os.path.join(K.CIK, "dilim.csv"), index=False); print(T.to_string(index=False))
if __name__ == "__main__": main()
