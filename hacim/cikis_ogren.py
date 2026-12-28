# CIKIS-OGREN-v1: ilk sinyalden sonra en iyi çıkış. python -m hacim.cikis_ogren (iz_ogren'in alarmlarını kullanır)
import os, json, time, hashlib, itertools, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K
SP = open(f"{HT.KOK}/spec_cikis.json", "rb").read(); H = hashlib.sha256(SP).hexdigest()[:12]; Z = json.loads(SP)["izgara"]; G = [(st, a, i, sr, h) for st in Z["stop"] for a, i in Z["iz"] for sr in Z["sure_dk"] for h in Z["hedef"]]; MEV = (.03, .03, .03, 1440); M = .004
def cikis(o, h, l, c, q):
    st, ak, iz, sr = q[:4]; tg = q[4] if len(q) > 4 else None; n = min(sr, len(o)); g = o[0]; tp = np.maximum.accumulate(np.r_[g, h[:n - 1]]); sv = np.where(tp >= (1 + ak) * g, np.maximum((1 - st) * g, (1 - iz) * tp), (1 - st) * g); a = np.flatnonzero(l[:n] <= sv); b = np.flatnonzero(h[:n] >= (1 + tg) * g) if tg else []; a, b = a[0] if len(a) else 10 ** 6, b[0] if len(b) else 10 ** 6
    return (min(sv[a], o[a]) / g if a <= b and a < 10 ** 6 else 1 + tg if b < 10 ** 6 else c[n - 1] / g) - 1 - 2 * M
def yol(a):
    coin, t = a
    try:
        ix = pd.date_range(t + pd.Timedelta(minutes=1), periods=1440, freq="min"); d = K.oku(coin + "USDT", sorted({x.strftime("%Y-%m-%d") for x in (ix[0], ix[-1])}))
        if d is None: return None
        d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        d = d.dropna(subset=["o"])
        if len(d) < 300: return None
        o, h, l, c = (d[s].values for s in "ohlc"); return [cikis(o, h, l, c, q) for q in [MEV] + G] + [h.max() / o[0] - 1, int(h.argmax()), l[:h.argmax() + 1].min() / o[0] - 1]
    except Exception: return None
def main():
    t0 = time.time(); T = pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"]); T["s"] = T.t + pd.to_timedelta(T.m - 720, unit="min"); R = []
    for _, g in T.sort_values("s").groupby(["model", "gr", "coin"]):
        son = None
        for r in g.itertuples():
            if son is None or r.s >= son + pd.Timedelta(hours=12): son = r.s; R.append(r)
    T = pd.DataFrame(R); an = list(dict.fromkeys(zip(T.coin, T.s)))
    with ProcessPoolExecutor(24) as ex: Y = dict(zip(an, ex.map(yol, an, chunksize=10)))
    T = T[[Y[(a, b)] is not None for a, b in zip(T.coin, T.s)]].reset_index(drop=True); N = np.array([Y[(a, b)] for a, b in zip(T.coin, T.s)], float); L = ["# 🚪 Çıkış öğrenme: ilk sinyalden sonra ne zaman satmalı?", "", f"{len(T):,} geçmiş sinyal, sonraki 24 saat dakika dakika · spec `{H}` · masraf dahil", ""]; KUR = {}; SJ = f"{HT.OUT}/iz_sampiyon.json"; SM = json.load(open(SJ)) if os.path.exists(SJ) else {}; TF = json.load(open(f"{HT.OUT}/iz_ogren_terfi.json")) if os.path.exists(f"{HT.OUT}/iz_ogren_terfi.json") else {}
    ad = lambda q: f"stop %{100*q[0]:.0f}" + (f", +%{100*q[1]:.0f} sonrası tepeden %{100*q[2]:.0f} geri çekilince" if q[1] < 1 else "") + (f", hedef +%{100*q[4]:.0f}" if q[4] else "") + f", en çok {q[3]//60} saat"
    for mo in ("yeni", "eski"):
        for gr in ("sessiz", "hareketli"):
            i, j = (((T.model == mo) & (T.gr == gr) & (T.d == d)).values for d in ("secim", "sinav"))
            if i.sum() < 50 or j.sum() < 20: continue
            wi, wj = T.w.values[i], T.w.values[j]; ort = np.average(N[i][:, 1:len(G) + 1], axis=0, weights=wi); b = int(ort.argmax()); q = G[b]; km = tuple((SM.get(gr) or {}).get("kural") or MEV); km = km if len(km) > 4 else (*km, None); mi = G.index(km) + 1 if km in G else 0; s_m, s_y = np.average(N[j][:, mi], weights=wj), np.average(N[j][:, b + 1], weights=wj); tp, dk = N[j][:, -3], N[j][:, -2]; ter = s_y >= s_m + .0015 and j.sum() >= 50; o_ = np.argsort(tp); med = lambda x: x[np.argsort(x)][np.searchsorted(np.cumsum(wj[np.argsort(x)]), wj.sum() / 2)]
            if mo == "yeni" and ter: KUR[gr] = list(q)
            if ter and gr in SM and mo == ("yeni" if TF.get(gr, {}).get("terfi") else "eski"): SM[gr]["kural"] = list(q)
            L += [f"## {gr.capitalize()} coinler — {'yeni' if mo == 'yeni' else 'bugünkü'} model", "", f"- Öğrenilen kural: **{ad(q)}**", f"- Sınav ({int(j.sum())} sinyal, son 45 gün): öğrenilen %{100*s_y:+.2f} · şu anki kural %{100*s_m:+.2f} → {'✅ öğrenilen kurala geçilir' if ter else 'şu anki kural kalır'}", f"- Seçim ({int(i.sum())} sinyal): öğrenilen %{100*ort[b]:+.2f} · şu anki %{100*np.average(N[i][:, mi], weights=wi):+.2f}", f"- Tepe: sinyallerin yarısı ilk fiyatın en çok %{100*med(tp):+.1f} üstünü görüyor; tepe ortanca {med(dk)/60:.1f} saat sonra. +%5 gören %{100*np.average(tp >= .05, weights=wj):.0f}, +%10 gören %{100*np.average(tp >= .10, weights=wj):.0f}", "- Seçimde en iyi 3: " + " · ".join(f"{ad(G[k])} (%{100*ort[k]:+.2f})" for k in np.argsort(-ort)[:3]), ""]
    L += [f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/iz_cikis_rapor.md", "w").write("\n".join(L)); json.dump(KUR, open(f"{HT.OUT}/iz_cikis_kural_aday.json", "w"))
    if SM: json.dump(SM, open(SJ, "w"), indent=1)
if __name__ == "__main__": main()
