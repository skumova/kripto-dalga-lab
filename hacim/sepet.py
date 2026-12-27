# SEPET-TREND-v1: python -m hacim.sepet   (KDL_SAHTE=1 → öz test)
import json, time, hashlib, numpy as np, pandas as pd
import anlik as A, hacim.test as HT
from elenen_kontrol import kontrol
HAM = open(f"{HT.KOK}/spec_sepet.json", "rb").read(); S = json.loads(HAM); H = hashlib.sha256(HAM).hexdigest()[:12]; M = 0.003
def olc(r):
    if len(r) < 20: return None
    k = (1 + r).cumprod(); return dict(top=k.iloc[-1] - 1, yil=k.iloc[-1] ** (365 / len(r)) - 1, sh=r.mean() / r.std() * 365 ** .5 if r.std() > 0 else 0, dd=(k / k.cummax().clip(lower=1) - 1).min())
def main():
    kontrol(H, S["surum"])
    if HT.SAHTE: P = HT.sahte()
    else:
        from gil.veri import panel
        P = panel(); P = {k: v for k, v in P.items() if not (k.endswith("B") and 4 <= len(k) <= 7 and k not in {"BNB", "ARB", "ORB", "COMB"} and v.c.iloc[-1] > 5)}
    C = pd.DataFrame({k: v.c[~v.index.duplicated()].astype(float).resample("1D").last() for k, v in P.items()}); Q = pd.DataFrame({k: v.qv[~v.index.duplicated()].astype(float).resample("1D").sum() for k, v in P.items()}).reindex(C.index)
    C = C.where(Q > 0); R = C.pct_change(fill_method=None); yas = C.notna().cumsum(); H30 = Q.where(C.notna()).rolling(30, min_periods=30).mean(); V = R.rolling(30, min_periods=25).std() * 365 ** .5
    ew = lambda n: C.ewm(span=n, adjust=False, ignore_na=True).mean(); E20, E50 = ew(20), ew(50); TR = (C > E50) & (E20 > E50) & (yas >= 60); B = TR["BTC"]; G30 = C.pct_change(30, fill_method=None)
    def kos(N, k, trend=True):
        w = pd.Series(0.0, index=C.columns); net = []; ort = []
        for i, d in enumerate(C.index):
            r = R.loc[d].fillna(0.0)                                             # dünkü ağırlıkla bugünün getirisi
            g = float((w * r).sum()); w = w * (1 + r) / (1 + g) if g > -1 else w * 0; ort.append(w.sum())
            y = w.copy(); olu = C.loc[d].isna(); 
            if trend: y[(~TR.loc[d]) | olu] = 0.0; y = y if B.loc[d] else y * 0
            else: y[olu] = 0.0
            if d.dayofweek == 0:
                h = H30.loc[d].where((yas.loc[d] >= 60) & C.loc[d].notna()).dropna().nlargest(N).index
                if trend:
                    a = [c for c in h if TR.loc[d, c]] if B.loc[d] else []
                    if k: a = list(G30.loc[d, a].dropna().nlargest(k).index)
                    y = pd.Series(0.0, index=C.columns)
                    if a:
                        iv = 1 / V.loc[d, a].clip(lower=.2); z = (iv / iv.sum()).clip(upper=.20); pr = R.loc[:d, a].tail(30).fillna(0) @ z; ov = pr.std() * 365 ** .5
                        y[a] = z * min(1.0, .30 / ov if ov > 0 else 1.0)
                else: y = pd.Series(0.0, index=C.columns); y[h] = 1 / max(len(h), 1)
            net.append(g - M * (y - w).abs().sum()); w = y                          # gün sonu işlem
        return pd.Series(net, index=C.index), pd.Series(ort, index=C.index)
    D = S["donem"]; L = ["# Geniş piyasa sepeti (günlük trend)", "", f"Spec `{H}` · {len(P)} coin · 4 deneme · masraf yön başı %0,30", "", "| Sepet | Dönem | Toplam | Yıllık | Sharpe | En kötü düşüş | Ort. yatırım |", "|---|---|---|---|---|---|---|"]; K = []
    J = [("T10", 10, 0, True), ("T30", 30, 0, True), ("M10", 30, 10, True), ("M5", 30, 5, True), ("Al-tut 10", 10, 0, False), ("Al-tut 30", 30, 0, False)]; seri = {"BTC al-tut": (R["BTC"].fillna(0), pd.Series(1.0, index=C.index))}
    for ad, N, k, t in J: seri[ad] = kos(N, k, t)
    for ad, (r, o) in seri.items():
        z = {}
        for dn, (a, b) in D.items():
            q = z[dn] = olc(r[a:b]); L.append(f"| {ad} | {dn} | %{100*q['top']:+.1f} | %{100*q['yil']:+.1f} | {q['sh']:.2f} | %{100*q['dd']:.1f} | %{100*o[a:b].mean():.0f} |")
        if ad in S["varyantlar"]:
            g, s = z["gelistirme"], z["sakli"]; o1 = g["yil"] >= .15 and g["sh"] >= .9 and g["dd"] >= -.25; o2 = s["top"] > 0 and s["dd"] >= -.20; K.append(f"- {ad}: geliştirme {'✅' if o1 else '❌'} · saklı {'✅' if o2 else '❌'} → {'GEÇTİ' if o1 and o2 else 'geçmedi'}")
    L += ["", "## Karar", ""] + K; print("\n".join(L))
    if not HT.SAHTE: open(f"{HT.OUT}/hacim_sepet_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
