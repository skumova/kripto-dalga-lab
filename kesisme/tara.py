"""KESİŞME taraması (spec_kesisme_v4.json): ana liste 12 saatlik + düşük hacim; diğer dilimler bilgi. Çıktı: sonuc/kesisme/tara.md, tara.csv, defter_12s.csv"""
import os, sys, json, time
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [KOK, os.path.join(KOK, "kesisme")]
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, ogren as K, harita as M
CIK = K.CIK; SPEC = json.load(open(os.path.join(KOK, "kesisme", "spec_kesisme_v4.json"), encoding="utf-8")); KILIT = SPEC["kilit_ms"]
DIL = {"1h": 24, "2h": 12, "4h": 12, "6h": 12, "12h": 10, "1d": 10}          # kaç mum geriye kadar listelenir
AD = {"1h": "1 saat", "2h": "2 saat", "4h": "4 saat", "6h": "6 saat", "12h": "12 saat", "1d": "Günlük"}
KARNE = {"1h": "zayıf (−%0,3)", "2h": "zayıf (−%0,9)", "4h": "zayıf (−%0,4)", "6h": "farksız (+%1,6; benzer coin +%1,3)", "12h": "en iyi dilim (+%1,6; benzer coin −%0,2)", "1d": "farksız (+%0,3; benzer coin +%0,2)"}
tr = lambda ms: pd.Timestamp(int(ms), unit="ms") + pd.Timedelta(hours=3)
sy = lambda v, b=2: f"{v:.{b}f}".replace(".", ",")
def fy(v): return f"{v:.4g}".replace(".", ",") if v >= 1e-3 else np.format_float_positional(v, precision=4, fractional=False, trim="-").replace(".", ",")
def cek(c, tf):
    k = K.al("klines", dict(symbol=c + "USDT", interval=tf, limit=1000))
    if not k: return None
    a = np.array([(x[0], x[1], x[2], x[3], x[4], x[7]) for x in k], float); a = a[:-1] if a[-1, 0] + M.SN[tf] * 1000 > time.time() * 1000 else a
    return K.hazirla(a) if len(a) >= 60 else None
def yeni_mum(d, i): r = d["h"] - d["l"]; return K.W[-1] * (r[i] - r[max(0, i-20):i].mean()) >= -K.W[0] * (r[i-K.N] - r[i-K.N+1:i].mean())
def main():
    S = K.al("exchangeInfo", {})["symbols"]; canli = {s["baseAsset"] for s in S if s["quoteAsset"] == "USDT" and s["status"] == "TRADING"}; C = K.coinler(); L = []; ana = []; bek = []; V12 = {}; simdi = time.time() * 1000
    for tf in DIL:
        sn = M.SN[tf] * 1000; ev = C if tf == "12h" else [c for c in C if c in canli]
        with ThreadPoolExecutor(12) as ex: V = {c: d for c, d in zip(ev, ex.map(lambda c: cek(c, tf), ev)) if d}
        if tf == "12h": V12 = V
        for c, d in V.items():
            n = len(d["c"])
            if c not in canli or simdi - d["t"][-1] > 3 * sn: continue
            O = [x for x in M.olaylar(d) if x[2] in ("T0", "Y0")]
            if not O: continue
            i, y, e, _ = O[-1]; yas = n - 1 - i; g = d["q20"][-1] * K.GUN / sn; r = dict(dilim=tf, coin=c, etiket="turuncu" if e == "T0" else "yeşil", saat=tr(d["t"][i]).strftime("%d.%m %H:%M"), mum=yas, etiket_fiyat=d["c"][i], fiyat=d["c"][-1], hacim=g, evre=y)
            if yas <= DIL[tf]: L.append(r)
            if tf == "12h" and e == "T0" and g < 2e6 and not yeni_mum(d, i):
                ust = [k for k in range(i, min(i + 30, n - 1) + 1) if d["c"][k] > d["s20"][k]]; m = min(max(3 * d["atr"][-1] / d["c"][-1], .05), .25); r.update(stop=d["c"][-1] * (1 - m), hedef=d["c"][-1] * (1 + m), s20=d["s20"][-1])
                if ust and n - 1 - ust[0] <= 2: ana.append(r)
                elif not ust and yas < 30: bek.append(r)
    # canlı defter: kilitten sonraki 12 saatlik sinyaller (koşu atlansa da mumlardan tamamlanır)
    p = os.path.join(CIK, "defter_12s.csv"); DF = pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns="coin turuncu karar fiyat net kon risk tepe".split()); yeni = []; sn = M.SN["12h"] * 1000; son = max(d["t"][-1] for d in V12.values())
    for d in V12.values(): d["bitti"] = d["t"][-1] < son - 3 * K.GUN
    for c, d in V12.items():
        for i, y, e, k in M.olaylar(d):
            if e != "T1" or d["t"][k] + sn <= KILIT or d["q20"][k] * 2 >= 2e6 or yeni_mum(d, i): continue
            q = DF.index[(DF.coin == c) & (DF.karar == d["t"][k] + sn)]
            if len(q) == 0: DF.loc[len(DF)] = [c, d["t"][i], d["t"][k] + sn, d["c"][k], np.nan, np.nan, np.nan, np.nan]; q = [len(DF) - 1]; yeni.append(c)
            r = K.islem(d, k)
            if r and not np.isfinite(DF.loc[q[0], "net"]):
                kon = []; h0 = np.log(d["q20"][k] + 1); ad = []
                for c2, e2 in V12.items():
                    z = int(np.searchsorted(e2["t"], d["t"][k]))
                    if c2 != c and 60 <= z < len(e2["t"]) and e2["t"][z] == d["t"][k]: ad.append((abs(np.log(e2["q20"][z] + 1) - h0), c2, z))
                for _, c2, z in sorted(ad)[:15]:
                    x = K.islem(V12[c2], z)
                    if x and len(kon) < 5: kon.append(x[0])
                if len(kon) >= 3: DF.loc[q[0], ["net", "kon", "risk", "tepe"]] = [r[0], np.mean(kon), min(max(3 * d["atr"][k] / d["o"][k+1], .05), .25), r[1]]
    DF.to_csv(p, index=False); B = DF[DF.net.notna()].astype({z: float for z in ("net", "kon", "risk", "tepe")}); ok = False; ds = f"{len(DF)} sinyal, {len(B)} sonuçlandı (karar için 30 gerekir)"
    if len(B):
        _, ha = np.unique(B.karar.astype("int64").values // (7 * K.GUN), return_inverse=True); t = K.kt(((B.net - B.kon) / B.risk).values, ha); ok = bool(len(B) >= 30 and B.net.mean() > 0 and B.net.mean() > B.kon.mean() and t >= 2); ds += f"; işlem başı %{sy(B.net.mean()*100)}, benzer coin %{sy(B.kon.mean()*100)}, güven {sy(t, 1)}"
    T = pd.DataFrame(L).sort_values(["dilim", "etiket", "mum"]) if L else pd.DataFrame(); T.to_csv(os.path.join(CIK, "tara.csv"), index=False)
    Y = [f"# KESİŞME taraması — {tr(simdi):%d.%m.%Y %H:%M}", "", f"Binance spot, {len(canli & set(C))} coin, kapanmış mumlar.", "", "**" + ("12 saatlik kural canlı sınavı geçti." if ok else "Canlı sınav sürüyor: aşağıdakiler izleme listesidir, alım önerisi değildir.") + f"** Defter: {ds}.", "", "## ⭐ Ana liste: 12 saatlik, düşük hacim, giriş şartı yeni oluştu", ""]
    Y += (["| Coin | Turuncu | Fiyat | Stop | İlk hedef | Günlük hacim |", "|---|---|---|---|---|---|"] + [f"| **{r['coin']}** | {r['saat']} | {fy(r['fiyat'])} | {fy(r['stop'])} | {fy(r['hedef'])} | {sy(r['hacim']/1e6)}M $ |" for r in ana]) if ana else ["Şu an yok."]
    Y += ["", "## ⏳ Bekleyen: 12 saatlik turuncu geldi, fiyatın 20'lik ortalamanın üstünde kapanması bekleniyor", ""] + ((["| Coin | Turuncu | Fiyat | Beklenen seviye | Günlük hacim |", "|---|---|---|---|---|"] + [f"| **{r['coin']}** | {r['saat']} | {fy(r['fiyat'])} | {fy(r['s20'])} üstü | {sy(r['hacim']/1e6)}M $ |" for r in bek]) if bek else ["Şu an yok."])
    Y += ["", "## Diğer yeni etiketler (bilgi)", ""]
    for tf in ("12h", "1d", "6h", "4h", "2h", "1h"):
        x = [r for r in sorted(L, key=lambda r: r["mum"]) if r["dilim"] == tf]; b = lambda e: ", ".join(f"{r['coin']} ({r['saat']})" for r in x if r["etiket"] == e) or "yok"; Y += [f"- **{AD[tf]}** — geçmişi {KARNE[tf]}  ", f"  🟠 {b('turuncu')}  ", f"  🟢 {b('yeşil')}"]
    Y += ["", "_Yatırım tavsiyesi değildir. Otomatik işlem yapılmaz._"]; open(os.path.join(CIK, "tara.md"), "w", encoding="utf-8").write("\n".join(Y)); print("\n".join(Y))
    pazar = pd.Timestamp(simdi, unit="ms", tz="Europe/Istanbul").weekday() == 6 and pd.Timestamp(simdi, unit="ms", tz="Europe/Istanbul").hour >= 12
    if yeni or pazar: open(os.path.join(KOK, "baslik.txt"), "w", encoding="utf-8").write("KESİŞME 12 saat — " + ("yeni sinyal: " + ", ".join(yeni) + " (izle)" if yeni and not ok else "yeni sinyal: " + ", ".join(yeni) if yeni else "haftalık durum"))
if __name__ == "__main__": main()
