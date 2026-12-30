# Kesişim kapısı alarmı: direnç (SMA9/34 kesişim mumu tepesi) ile magicma (günlük SMA121/134) yakın, fiyat dibinde. python -m hacim.kapi
import json, os, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C, hacim.dbs_liste as DL, hacim.etiket as ET
from hacim.dbs import ref
J = f"{HT.OUT}/kapi_durum.json"; ARA, YAK, HAC = .10, .03, 1.5
def bak(z):
    R = []; mu, ma = z["mu"], z["ma"]
    if z["q"] < 2e5: return R
    for tf, g in (("günlük", z["d"]), ("4 saatlik", z["f4"])):
        rh, rl, kk, _ = ref(g); c = g.c.values; kk = kk.copy(); kk.iloc[-1] = False      # kapanmamış mumdaki kesişim sayılmaz
        h, l = g.h.where(kk).ffill().values, g.l.where(kk).ffill().values; j = np.flatnonzero(kk.values)
        if not len(j): continue
        U = h[-1]; j = j[-1]; ust = np.flatnonzero(c[j:] > U) + j; hk = (g.qv / g.qv.rolling(14).mean().shift(1)).values; n = len(c) - 1; ok = mu == mu
        ara = min(abs(U / mu - 1), abs(U / ma - 1), 0 if ok and ma <= U <= mu else 9) if ok else 9; r = dict(k=z["k"], tf=tf, c=c[-1], rh=U, rl=l[-1], ma=ma, mu=mu, U=U, ara=ara, yildiz=ara <= ARA, uz=U / c[-1] - 1, h24=z["h24"], al=z["al"], q=z["q"], midas=z["k"] in HT.MIDAS)
        if len(ust) and ust[0] == n - 1 and c[-1] > .97 * U: R.append({**r, "as": "kırdı", "hk": hk[-2]})
        elif len(ust) and ust[0] == n: R.append({**r, "as": "kırıyor", "hk": hk[-1]})
        elif not len(ust) and 0 <= r["uz"] <= YAK: R.append({**r, "as": "kapıda", "hk": hk[-1]})
    return R
def main():
    Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii() and x["baseAsset"] != "KGST"]; tl = float(A.get("ticker/price", {"symbol": "USDTTRY"})["price"])
    def f(k):
        z = DL.coin(k)
        if z: z["f4"] = C.kl(k + "USDT", "4h", 400)
        return z
    with ThreadPoolExecutor(12) as ex: S = [z for z in ex.map(f, ac) if z and z["f4"] is not None and not (z["k"].endswith("B") and 4 <= len(z["k"]) <= 7 and z["c"] > 5 and z["k"] not in {"ARB", "ORB", "COMB"})]
    R = [r for z in S for r in bak(z)]; now = pd.Timestamp.now("UTC").tz_localize(None) + C.TR; E = json.load(open(J)) if os.path.exists(J) else {}; yeni = []
    for r in R:
        guc = r["as"] != "kapıda" and r["hk"] >= HAC; sev = 3 if r["as"] == "kırdı" and guc else 2 if guc else 1; key = f"{r['k']}|{r['tf']}|{r['rh']:.6g}"; e = E.get(key)
        if e is None or sev > e["sev"]: yeni.append((sev, r)); E[key] = dict(sev=sev, t=f"{now:%Y-%m-%d %H:%M}", c=r["c"])
    E = {k: v for k, v in E.items() if pd.Timestamp(v["t"]) > now - pd.Timedelta(days=30)}; json.dump(E, open(J, "w"), indent=0, ensure_ascii=False); T = lambda r: f"{r['c']:.5g} $" + (f" (≈{r['c']*tl:.4g} TL)" if r["midas"] else ""); ik = {"kapıda": "🟡", "kırıyor": "🟠", "kırdı": "🔴"}
    L = ["# 🚨 Kesişim kapısı", "", f"{now:%d.%m.%Y %H:%M} (TR) · {len(S)} coin · izleme alarmıdır, alım önerisi değildir", "", f"Fiyat günlük ya da 4 saatlik direncin en çok %{100*YAK:.0f} altında ya da onu yeni kırıyor. ⭐ = direnç ile magicma arası en çok %{100*ARA:.0f}. Kırılış hacmi en az {HAC} kat olmalı.", "", "| | Coin | Midas | Zaman | Fiyat | Direnç | Kalan | Magicma | Dip | Mum hacmi | Alıcı 6s | Günlük hacim |", "|" + "---|" * 12]
    for r in sorted(R, key=lambda r: (not r["yildiz"], r["tf"] != "günlük", {"kırdı": 0, "kırıyor": 1, "kapıda": 2}[r["as"]], r["uz"])): L.append(f"| {ik[r['as']]} {r['as']} | **{r['k']}** | {'✅' if r['midas'] else '—'} | {r['tf']} | {T(r)} | {r['U']:.5g}{(' (≈%.4g TL)' % (r['U']*tl)) if r['midas'] else ''} | {'geçti' if r['uz'] < 0 else '%%%.1f' % (100*r['uz'])} | {('⭐ ' if r['yildiz'] else '') + (f"{r['ma']:.5g}–{r['mu']:.5g} ({100*(r['ma']/r['c']-1):+.0f}%)" if r['mu'] == r['mu'] else 'veri kısa')} | {r['rl']:.5g} | {r['hk']:.1f} kat | %{100*r['al']:.0f} | {r['q']/1e6:.1f} mn $ |")
    if not R: L.append("| — | şu an yok |" + " |" * 10)
    print("\n".join(L)); open(f"{HT.OUT}/kapi.md", "w").write("\n".join(L)); m = [ET.tablo(f"{ik[r['as']]} **{r['k']}** — {r['tf']} direnç: {r['as']}", [("Midas", ET.mid(r["midas"])), ("Fiyat", T(r)), ("Direnç", f"{r['U']:.5g} $ ({r['tf']})"), ("Dirence uzaklık", "geçti" if r["uz"] < 0 else f"%{100*r['uz']:.1f}"), ("Magicma", ("⭐ dirence yakın · " if r["yildiz"] else "") + ET.mghucre(dict(mg=[r["ma"], r["mu"]] if r["mu"] == r["mu"] else None), r["c"])), ("Mum hacmi", f"normalin {r['hk']:.1f} katı"), ("Alıcı payı, 6 saat", f"%{100*r['al']:.0f}"), ("Dip", f"{r['rl']:.5g} $")]) for s, r in sorted(yeni, key=lambda x: -x[0]) if r["yildiz"] or (r["tf"] == "günlük" and (s >= 2 or r["midas"]))]
    if m and os.environ.get("KAPI_BILDIR", "1") == "1": C.bildir("🚨 Kesişim kapısı\n\n" + "\n\n".join(m[:12]), pd.Timestamp.now("UTC").tz_localize(None).normalize() + pd.Timedelta(hours=20, minutes=59))
if __name__ == "__main__": main()
