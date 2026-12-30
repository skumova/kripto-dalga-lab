# Sınırdakiler + ileri test defteri (DBS-ILERI-v1). python -m hacim.dbs_liste
import os, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
import anlik as A, hacim.test as HT, hacim.canli_iz as C
from hacim.dbs import ref
CSV = f"{HT.OUT}/dbs_ileri.csv"; BAS = pd.Timestamp("2026-12-30")
def durum(g, MU=None, MA=None):
    rh, rl, kk, _ = ref(g); c = g.c.values; bek = False; kir = None
    for i in range(34, len(g)):
        if kk.values[i]: bek = c[i] <= rh.values[i]; kir = None
        elif bek and c[i] > rh.values[i]: bek = False; kir = i
    hk = (g.qv / g.qv.rolling(14).mean().shift(1)).values; return dict(rh=rh.values[-1], rl=rl.values[-1], bek=bek, kir=None if kir is None else len(g) - 1 - kir, khk=None if kir is None else hk[kir], hk=hk[-1])
def coin(k):
    d, f = C.kl(k + "USDT", "1d", 400), C.kl(k + "USDT", "4h", 400)
    if d is None or f is None or len(d) < 45 or len(f) < 45: return None
    m = pd.concat([d.c.rolling(121).mean(), d.c.rolling(134).mean()], axis=1); mu, ma = m.max(axis=1, skipna=False), m.min(axis=1, skipna=False); sn = (pd.Timestamp.now("UTC").tz_localize(None) - d.index[-1]).total_seconds() / 86400; p = d.iloc[:-1]; tb = d.tbq.iloc[-1] / max(d.qv.iloc[-1], 1); w = f.qv.iloc[-7:-1].sum(); s24 = C.kl(k + "USDT", "1h", 25)
    h24 = s24.qv.iloc[-24:].sum() / max(d.qv.iloc[-15:-1].mean(), 1); al = s24.tbq.iloc[-6:].sum() / max(s24.qv.iloc[-6:].sum(), 1); a, b = durum(d), durum(f); a.update(k=k, c=d.c.iloc[-1], mu=mu.iloc[-1], ma=ma.iloc[-1], h24=h24, al=al, q=s24.qv.iloc[-24:].sum(), g7=d.c.iloc[-1] / d.c.iloc[-8] - 1, f=b, d=d, mm=mu); return a
def v3(d, L, st, hd):
    """L = limit; ilk 3 günde değerse dolar. Dolduğu gün hedef sayılmaz (sıra bilinmez), stop sayılır. Dolumdan sonra en çok 7 gün."""
    j = None
    for n, q in enumerate(d.itertuples()):
        son = n == len(d) - 1
        if j is None:
            if n >= 3: return ["dolmadı", np.nan, str(q.Index.date())]
            if q.l > L: continue
            j = n
            if q.l <= st: return ["kapandı", st / L * .996 - 1.004, str(q.Index.date())]
            continue
        y = min(st, q.o) if q.l <= st else max(hd, q.o) if q.h >= hd else q.c if n - j == 6 and not son else None
        if y: return ["kapandı", y / L * .996 - 1.004, str(q.Index.date())]
    return ["bekliyor" if j is None else "açık", np.nan, ""]
def ileri(S):
    E = pd.read_csv(CSV) if os.path.exists(CSV) else pd.DataFrame(columns=["coin", "gun", "giris", "stop", "hedef", "hk", "durum", "net", "bitis"]); E = E.astype({"net": float, "durum": object, "bitis": object})
    for z in S:
        d = z["d"].iloc[:-1]; x = durum(d); i = len(d) - 1
        if x["kir"] == 0 and x["khk"] >= 3 and d.index[-1] >= BAS - pd.Timedelta(days=1) and d.qv.iloc[-1] >= 2e5 and d.c.iloc[-1] > z["mm"].iloc[i] and d.c.iloc[-2] > z["mm"].iloc[i - 1] and not ((E.coin == z["k"]) & (E.gun == str(d.index[-1].date()))).any():
            e = z["d"].o.iloc[-1]; st = min(max(x["rl"], .85 * e), .985 * e); E.loc[len(E)] = [z["k"], str(d.index[-1].date()), e, st, e + 3 * (e - st), x["khk"], "açık", np.nan, ""]
        rh = x["rh"]; U = z["mm"].iloc[max(i - 5, 0):i + 1].values; cc = d.c.values[-6:]
        if len(cc) == 6 and np.isfinite(U).all() and abs(rh / U[-1] - 1) <= .05 and cc[-1] > max(rh, U[-1]) and (cc[:5] <= np.maximum(rh, U[:5])).all() and x["hk"] >= 1.5 and d.index[-1] >= BAS - pd.Timedelta(days=1) and d.qv.iloc[-1] >= 2e5 and not ((E.coin == z["k"] + "*") & (E.gun == str(d.index[-1].date()))).any():
            e = z["d"].o.iloc[-1]; st = min(max(x["rl"], .85 * e), .985 * e); E.loc[len(E)] = [z["k"] + "*", str(d.index[-1].date()), e, st, e + 3 * (e - st), x["hk"], "açık", np.nan, ""]
        if x["kir"] == 0 and np.isfinite(z["mm"].iloc[i]) and rh > z["mm"].iloc[i] and d.index[-1] >= BAS - pd.Timedelta(days=1) and d.qv.iloc[-1] >= 2e5 and not ((E.coin == z["k"] + "+") & (E.gun == str(d.index[-1].date()))).any():      # v3: %5 aşağıya limit, 3 gün
            e = .95 * d.c.iloc[-1]; E.loc[len(E)] = [z["k"] + "+", str(d.index[-1].date()), e, .92 * e, 1.25 * e, x["khk"], "bekliyor", np.nan, ""]
    D = {z["k"]: z["d"] for z in S}
    for i, r in E[E.coin.astype(str).str.endswith("+") & E.durum.isin(["bekliyor", "açık"])].iterrows():
        if r.coin[:-1] not in D: continue
        d = D[r.coin[:-1]]; d = d[d.index > pd.Timestamp(r.gun)]; E.loc[i, ["durum", "net", "bitis"]] = v3(d, r.giris, r.stop, r.hedef)
    for i, r in E[(E.durum == "açık") & ~E.coin.astype(str).str.endswith("+")].iterrows():
        if r.coin.rstrip("*") not in D: continue
        d = D[r.coin.rstrip("*")]; d = d[d.index > pd.Timestamp(r.gun)]
        for n, q in enumerate(d.itertuples()):
            y = min(r.stop, q.o) if q.l <= r.stop else r.hedef if q.h >= r.hedef else q.c if n == 29 and n < len(d) - 1 else None
            if y: E.loc[i, ["durum", "net", "bitis"]] = ["kapandı", y / r.giris * .996 - 1.004, str(q.Index.date())]; break
    E.to_csv(CSV, index=False); return E
def main():
    Y = A.get("exchangeInfo", {"permissions": "SPOT"})["symbols"]; ac = [x["baseAsset"] for x in Y if x["status"] == "TRADING" and x["quoteAsset"] == "USDT" and x["baseAsset"] not in A.HARIC and x["baseAsset"].isascii()]
    with ThreadPoolExecutor(12) as ex: S = [z for z in ex.map(coin, ac) if z and not (z["k"].endswith("B") and 4 <= len(z["k"]) <= 7 and z["c"] > 5 and z["k"] not in {"ARB", "ORB", "COMB"})]
    E = ileri(S); me = lambda z: "✅" if z["k"] in HT.MIDAS else "—"; mg = lambda z: "veri kısa" if z["mu"] != z["mu"] else f"üstünde (%{100*(z['c']/z['mu']-1):.0f})" if z["c"] > z["mu"] else "içinde" if z["c"] > z["ma"] else f"altında (%{100*(z['ma']/z['c']-1):.0f})"
    L = ["# 🚪 Sınırda bekleyenler", "", f"{pd.Timestamp.now('UTC').tz_localize(None)+C.TR:%d.%m.%Y %H:%M} (TR) · {len(S)} coin · izleme listesidir, alım önerisi değildir", ""]; bas = ["| Coin | Midas | Fiyat | Direnç | Uzaklık | Dip | Magicma | 24s hacim kat | Alıcı 6s | 7g | Hacim $ | 4H |", "|" + "---|" * 12]
    def sat(z, x): return f"| {z['k']} | {me(z)} | {z['c']:.5g} | {x['rh']:.5g} | %{100*(x['rh']/z['c']-1):.1f} | {x['rl']:.5g} (−%{100*(1-x['rl']/z['c']):.0f}) | {mg(z)} | {z['h24']:.1f} | %{100*z['al']:.0f} | {100*z['g7']:+.0f}% | {z['q']/1e6:.1f} mn | {'kırdı' if z['f']['kir'] is not None else 'kapıda' if z['f']['bek'] else 'üstünde' if z['c'] > z['f']['rh'] else 'altında'} |"
    G = [z for z in S if z["bek"] and z["q"] >= 2e5 and z["c"] <= z["rh"]]; ok = lambda z: z["mu"] == z["mu"]
    for ad, X in (("Günlük: magicma ÜSTÜNDE, direnç önünde (≤%12)", [z for z in G if ok(z) and z["c"] > z["ma"] and z["rh"] / z["c"] <= 1.12]), ("Günlük: magicma'ya %15'ten yakın, dirence ≤%6", [z for z in G if ok(z) and z["c"] <= z["ma"] <= 1.15 * z["c"] and z["rh"] / z["c"] <= 1.06]), ("Günlük: dirence ≤%3, magicma uzak", [z for z in G if ok(z) and z["ma"] > 1.15 * z["c"] and z["rh"] / z["c"] <= 1.03])): L += [f"## {ad}: {len(X)}", "", *bas, *[sat(z, z) for z in sorted(X, key=lambda z: z["rh"] / z["c"])], ""]
    X = [z for z in S if ok(z) and z["c"] > z["ma"] and z["f"]["bek"] and z["c"] <= z["f"]["rh"] <= 1.04 * z["c"] and z["q"] >= 2e5]; L += [f"## 4 saatlik: magicma ÜSTÜNDE, direnç ≤%4: {len(X)}", "", *bas, *[sat(z, z["f"]) for z in sorted(X, key=lambda z: z["f"]["rh"] / z["c"])], ""]
    X = [z for z in S if ok(z) and z["kir"] is not None and z["kir"] <= 1 and z["q"] >= 2e5 and z["c"] > z["rh"]]; L += [f"## Günlük: dün/bugün ilk kez kıran: {len(X)}", "", "| Coin | Midas | Fiyat | Direnç | Kırılış hacmi | Magicma | Bugün mü |", "|---|---|---|---|---|---|---|"] + [f"| {z['k']} | {me(z)} | {z['c']:.5g} | {z['rh']:.5g} | {z['khk']:.1f} | {mg(z)} | {'bugün' if z['kir'] == 0 else 'dün'} |" for z in sorted(X, key=lambda z: -z["khk"])]
    K_ = E[E.durum == "kapandı"]; L += ["", "## İleri test defteri", "", f"{len(E)} işlem · {len(K_)} kapandı" + (f" · ortalama %{100*K_.net.mean():+.2f}" if len(K_) else "") + " · * = direnç + magicma üst üste (v2) · + = kırılıştan %5 aşağıya limit (v3) · her kural için karar 40 kapanışta", ""] + [f"- {r.coin} {r.gun}: giriş {r.giris:.5g}, stop {r.stop:.5g}, hedef {r.hedef:.5g}, {r.durum}" for r in E.itertuples()]; print("\n".join(L)); open(f"{HT.OUT}/hacim_dbs_liste.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
