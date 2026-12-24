"""Raporlarda YAYINLANAN 4 saatlik alım listesinin karnesi (alım bölgesine gelen emirler; açıklar son fiyattan; aynı coinde önceki işlem kapanmadan yenisi sayılmaz).
Kullanım: python3 analiz/yayin_karnesi.py [başlangıç UTC, ör. 2026-12-25]"""
import subprocess, re, sys, pandas as pd, numpy as np
MAL = 0.002  # gidiş-dönüş
bas = pd.Timestamp(sys.argv[1]) if len(sys.argv) > 1 else pd.Timestamp("2000")
k = pd.read_csv("sonuc/plan_karnesi.csv"); k["z"] = pd.to_datetime(k.zaman_utc); k["cz"] = pd.to_datetime(k.cikis_utc, errors="coerce")
k = k[k.kural.str.startswith("4H")].sort_values("z")
O = []
for x in subprocess.run(["git", "log", "--format=%h %cI", "--", "sonuc/anlik_rapor.md"], capture_output=True, text=True).stdout.split("\n"):
    if not x: continue
    h, t = x.split()
    for l in subprocess.run(["git", "show", f"{h}:sonuc/anlik_rapor.md"], capture_output=True, text=True).stdout.split("\n"):
        c = [y.strip() for y in l.strip().strip("|").split("|")]
        if len(c) >= 5 and "4 saatlik" in l and re.match(r"\*\*.+\*\*", c[0]): O.append((pd.Timestamp(t).tz_convert("UTC").tz_localize(None), c[0].strip("*"), "⭐" in l))
P = pd.DataFrame(O, columns=["zc", "coin", "yildiz"]).sort_values("zc")
M = pd.merge_asof(P, k, left_on="zc", right_on="z", by="coin", direction="backward", tolerance=pd.Timedelta("15min"))
L = pd.read_csv("sonuc/liste_log.csv", parse_dates=["zaman_utc"]); E = L[L.liste == "evren"].pivot_table(index="zaman_utc", columns="coin", values="fiyat").sort_index(); son = E.ffill().iloc[-1]
def olc(D, ad):
    D = D[(D.z >= bas) & D.durum.isin(["TP1", "STOP", "TP1+TP2", "AÇIK"]) & D.giris.notna()].sort_values("z"); al, bit = [], {}
    for i, x in D.iterrows():
        if x.z < bit.get(x.coin, pd.Timestamp("2000")): continue
        al.append(i); bit[x.coin] = x.cz if pd.notna(x.cz) else pd.Timestamp("2100")
    d = D.loc[al].copy()
    if not len(d): print(ad, "işlem yok"); return
    ac = d.R.isna(); r0 = (d.giris - d.stop) / d.giris
    d.loc[ac, "R"] = (d.coin.map(son) / d.giris - 1)[ac] / r0[ac]; d = d[d.R.notna()]; r0 = r0[d.index]
    d["net"] = d.R * r0 - MAL; d["Rn"] = d.net / r0
    def ev(x):
        w = E[(E.index >= x.z - pd.Timedelta("5min")) & (E.index <= (x.cz if pd.notna(x.cz) else E.index[-1]))]
        return (w.iloc[-1] / w.iloc[0] - 1).median() if len(w) > 1 else 0.0
    d["ev"] = [ev(x) for x in d.itertuples()]
    print(f"{ad}: işlem {len(d)} ({int(ac[d.index].sum())} açık) · coin {d.coin.nunique()} · kazanan %{(d.net>0).mean()*100:.0f} · işlem başı net %{d.net.mean()*100:+.2f} = {d.Rn.mean():+.2f}R · aynı sürede ortanca coin %{d.ev.mean()*100:+.2f} · FARK %{(d.net-d.ev).mean()*100:+.2f}")
    print("   gün:", " · ".join(f"{g:%d.%m} n={len(x)} {x.Rn.mean():+.2f}R" for g, x in d.groupby(d.z.dt.floor("D")))); return d
olc(M, "YAYINLANAN LİSTE"); olc(M[M.yildiz], "  ⭐ olanlar"); olc(M[~M.yildiz], "  ⭐ olmayanlar"); T = olc(k, "TÜM 4S PLANLAR")
