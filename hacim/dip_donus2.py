# DIP-DONUS ek bakış (betimsel): düşmüş coinde rastgele anların kazancı birkaç güne mi yığılmış? python -m hacim.dip_donus2
import numpy as np, pandas as pd, hacim.test as HT
def main():
    T = pd.read_csv(f"{HT.KOK}/veri/gil/dip_donus.csv", parse_dates=["t"]); R = T[T.q == -1].copy(); R["gun"] = R.t.dt.date; R["ay"] = R.t.dt.strftime("%Y-%m"); hs = R.coin.str.endswith("B") & R.coin.str.len().between(4, 7); f = lambda x: f"%{100*x:+.2f}"
    L = ["# Düşmüş coinde rastgele an: kazanç nereden geliyor?", "", "Betimseldir; kural değildir.", "", "| Ay | An | Gün | Ortalama | Gün ortalamalarının ortalaması | Artıda biten gün | En iyi 5 gün hariç |", "|---|---|---|---|---|---|---|"]
    for a, x in R[~hs].groupby("ay"): g = x.groupby("gun").M2.agg(["mean", "size"]); k = (g["mean"] * g["size"]).nlargest(5).index; L.append(f"| {a} | {len(x)} | {len(g)} | {f(x.M2.mean())} | {f(g['mean'].mean())} | %{100*(g['mean']>0).mean():.0f} | {f(x[~x.gun.isin(k)].M2.mean())} |")
    g = R[~hs].groupby("gun").M2.agg(["mean", "size"]); g["top"] = g["mean"] * g["size"]; L += ["", "En çok katkı veren günler: " + ", ".join(f"{i} ({f(r['mean'])}, {int(r['size'])} an)" for i, r in g.nlargest(8, "top").iterrows()), "", f"Hisse türü coinler: {int(hs.sum())} an, ortalama {f(R[hs].M2.mean())}", f"\nBüyük yükselişler: düşmüş coinlerde rastgele anların %{100*(R[~hs].mfe>=.2).mean():.0f}'i 24 saatte +%20 gördü"]
    print("\n".join(L)); open(f"{HT.OUT}/hacim_dip_donus2_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
