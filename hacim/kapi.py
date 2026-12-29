# Kesişim kapısı alarmı: direnç (SMA9/34 kesişim mumu tepesi) ile magicma (günlük SMA121/134) yakın, fiyat dibinde. python -m hacim.kapi
import json, os, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C, hacim.dbs_liste as DL
from hacim.dbs import ref
J = f"{HT.OUT}/kapi_durum.json"; ARA, YAK, HAC = .05, .03, 1.5
def bak(z):
    R = []; mu, ma = z["mu"], z["ma"]
    if mu != mu or z["q"] < 2e5: return R
    for tf, g in (("günlük", z["d"]), ("4 saatlik", z["f4"])):
        rh, rl, kk, _ = ref(g); h, l, c = rh.values, rl.values, g.c.values; j = np.flatnonzero(kk.values)
        if not len(j) or c[j[-1]] > h[-1]: continue                      # direnç fiyatın üstünde açılmış olmalı
        U = max(h[-1], mu); ara = min(abs(h[-1] / mu - 1), abs(h[-1] / ma - 1))
        if ara > ARA: continue
        hk = g.qv.values / g.qv.rolling(14).mean().shift(1).values; r = dict(k=z["k"], tf=tf, c=c[-1], rh=h[-1], rl=l[-1], ma=ma, mu=mu, U=U, ara=ara, uz=U / c[-1] - 1, h24=z["h24"], al=z["al"], q=z["q"], midas=z["k"] in HT.MIDAS)
        if c[-2] > U and (c[-7:-2] <= U).all() and c[-1] > .97 * U: R.append({**r, "as": "kırdı", "hk": hk[-2]})
        elif c[-1] > U and (c[-6:-1] <= U).all(): R.append({**r, "as": "kırıyor", "hk": max(hk[-1], z["h24"] if tf == "günlük" else 0)})
        elif 0 <= r["uz"] <= YAK: R.append({**r, "as": "kapıda", "hk": hk[-1]})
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
    L = ["# 🚨 Kesişim kapısı", "", f"{now:%d.%m.%Y %H:%M} (TR) · {len(S)} coin · izleme alarmıdır, alım önerisi değildir", "", f"Şart: günlük ya da 4 saatlik direnç magicma'ya en çok %{100*ARA:.0f} uzakta, fiyat ikisinin en çok %{100*YAK:.0f} altında. Kırılış hacmi en az {HAC} kat olmalı.", "", "| | Coin | Midas | Zaman | Fiyat | Geçmesi gereken | Kalan | Direnç / magicma | Dip | Mum hacmi | Alıcı 6s | Günlük hacim |", "|" + "---|" * 12]
    for r in sorted(R, key=lambda r: ({"kırdı": 0, "kırıyor": 1, "kapıda": 2}[r["as"]], r["uz"])): L.append(f"| {ik[r['as']]} {r['as']} | **{r['k']}** | {'✅' if r['midas'] else '—'} | {r['tf']} | {T(r)} | {r['U']:.5g}{(' (≈%.4g TL)' % (r['U']*tl)) if r['midas'] else ''} | {'geçti' if r['uz'] < 0 else '%%%.1f' % (100*r['uz'])} | {r['rh']:.5g} / {r['ma']:.5g}–{r['mu']:.5g} | {r['rl']:.5g} | {r['hk']:.1f} kat | %{100*r['al']:.0f} | {r['q']/1e6:.1f} mn $ |")
    if not R: L.append("| — | şu an yok |" + " |" * 10)
    print("\n".join(L)); open(f"{HT.OUT}/kapi.md", "w").write("\n".join(L)); m = [f"{ik[r['as']]} **{r['k']}** {'✅ Midas' if r['midas'] else '(Midas\'ta yok)'} · {r['tf']} · {r['as']}: {T(r)} · geçmesi gereken {r['U']:.5g} · hacim {r['hk']:.1f} kat" for s, r in sorted(yeni, key=lambda x: -x[0]) if s >= 2 or r["q"] >= 3e5]
    if m and os.environ.get("KAPI_BILDIR", "1") == "1": C.bildir("🚨 Kesişim kapısı\n\n" + "\n\n".join(m[:12]), pd.Timestamp.now("UTC").tz_localize(None).normalize() + pd.Timedelta(hours=20, minutes=59))
if __name__ == "__main__": main()
