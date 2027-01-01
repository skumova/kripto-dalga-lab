# ERKEN-IZ ek bakış (betimsel; sınav dönemi daha önce görüldü, kural çıkarılmaz): sessiz alım → 3-60 dk içinde patlama. python -m hacim.erken_iz2
import numpy as np, pandas as pd, hacim.test as HT
from hacim.erken_iz import GR
def main():
    T = pd.read_csv(f"{HT.KOK}/veri/gil/erken_iz.csv", parse_dates=["t"]); A = T[T.q.isin([i for i, g in enumerate(GR) if g[0] == "A" and g[1] == 5 and g[2] == .55])]; qb = [i for i, g in enumerate(GR) if g == ("B", 50, .55, 0)][0]; B = T[T.q == qb].copy(); S = {c: np.sort(g.t.values) for c, g in A.groupby("coin")}
    def var(c, t): s = S.get(c, np.array([], "datetime64[ns]")); d = (np.datetime64(t) - s) / np.timedelta64(1, "m"); return bool(((d >= 3) & (d <= 60)).any())
    B["iki"] = [var(c, t) for c, t in zip(B.coin, B.t)]; f = lambda x: f"%{100*x:+.2f}" if x == x else "—"; L = ["# 🌱→💥 Önce sessiz alım, sonra patlama (TLM sırası)", "", "Betimseldir; kural değildir.", "", "| Patlama (≥50 kat) | Dönem | Adet | +%10 | +%20 | −%5 | Net |", "|---|---|---|---|---|---|---|"]
    for n, k in (("öncesinde sessiz alım VAR", B.iki), ("öncesinde sessiz alım yok", ~B.iki)):
        for d in ("secim", "sinav"): x = B[k & (B.d == d)]; L.append(f"| {n} | {d} | {len(x)} | %{100*(x.mfe>=.1).mean():.0f} | %{100*(x.mfe>=.2).mean():.0f} | %{100*(x.mae<=-.05).mean():.0f} | {f(x.net.mean())} |")
    A5 = A[A.q == A.q.min()]; L += ["", f"Günde ortalama sessiz alım izi: {len(A5[A5.d=='sinav'])/60:.0f}"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_erken_iz2_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
