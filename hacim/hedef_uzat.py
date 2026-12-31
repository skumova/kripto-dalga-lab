# HEDEF-UZAT-v1: +%10'da hacim güçlüyse satma, stopu kâra çek. python -m hacim.hedef_uzat
import hashlib, time, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
import hacim.test as HT, hacim.dakika as K, hacim.canli_iz as C, hacim.giris_ogren as GO
from elenen_kontrol import kontrol
H = hashlib.sha256(open(f"{HT.KOK}/spec_hedef_uzat.json", "rb").read()).hexdigest()[:12]; DK = pd.Timedelta(minutes=1); M2 = .004
GR = [(k, q, z) for k in ("hep", "v1", "v3", "alici") for q in (.05, .08) for z in (.05, .08, .10, "son")]
def uzat(o, h, l, c, v5, j, g, q, z):
    """j = hedefin görüldüğü dakika"""
    tp = max(h[j], 1.1 * g)
    for i in range(j + 1, len(o)):
        if z == "son" and v5[i - 1] < .5 * v5[j]: return o[i] / g - 1
        sv = max((1 + q) * g, tp * (1 - z) if z != "son" else 0)
        if l[i] <= sv: return min(sv, o[i]) / g - 1
        tp = max(tp, h[i])
    return c[-1] / g - 1
def is_(a):
    coin, t, tur, enaz = a; t = pd.Timestamp(t); ix = pd.date_range(t - 90 * DK, t + 1440 * DK, freq="min")
    try:
        if tur == "canli": d = [x for j in range(2) if (x := C.kl(coin + "USDT", "1m", 1000, startTime=int((ix[0] + j * 1000 * DK).timestamp() * 1000))) is not None]; d = pd.concat(d) if d else None
        else: d = K.oku(coin + "USDT", sorted({x.strftime("%Y-%m-%d") for x in (ix[0], t, ix[-1])}))
        if d is None: return None
        d = d[~d.index.duplicated()]; ix = ix[ix <= d.index[-1]]; d = d.reindex(ix); d["c"] = d.c.ffill()
        for s in "ohl": d[s] = d[s].fillna(d.c)
        o, h, l, c = (d[s].values.astype(float) for s in "ohlc"); v, tb = d.qv.fillna(0).astype(float), d.tbq.fillna(0).astype(float); i = 91
        if len(d) < i + enaz or np.isnan(o[60:]).any(): return None
        g = o[i]; a_, b_ = np.flatnonzero(l[i:] <= .94 * g), np.flatnonzero(h[i:] >= 1.1 * g); a_, b_ = a_[0] if len(a_) else 10**6, b_[0] if len(b_) else 10**6; R = dict(ul=bool(b_ < a_), mfe=h[i:].max() / g - 1)
        if not R["ul"]:
            t0 = (min(.94 * g, o[i + a_]) if a_ < 10**6 else c[-1]) / g - 1 - M2; return dict(R, taban=t0, **{str(q): t0 for q in GR})
        j = i + b_; v5 = v.rolling(5, min_periods=1).mean().values; v60 = v.rolling(60, min_periods=30).mean().shift(5).values; b5 = tb.rolling(5, min_periods=1).sum().values / np.maximum(v.rolling(5, min_periods=1).sum().values, 1e-9); s0 = v.values[i - 3:i].mean(); p = max(j - 1, i - 1); k = dict(hep=True, v1=v5[p] >= s0, v3=v5[p] >= 3 * v60[p], alici=v5[p] >= s0 and b5[p] >= .55); R.update(taban=.10 - M2, dk=int(b_), **{"k_" + x: bool(y) for x, y in k.items()})
        for q in GR: R[str(q)] = uzat(o, h, l, c, v5, j, g, q[1], q[2]) - M2 if k[q[0]] else R["taban"]
        return R
    except Exception as x: return dict(hata=f"{type(x).__name__} {str(x)[:80]}")
def ilkler(T):
    R = []
    for _, g in T.sort_values("s").groupby([T.d == "canli", "coin"]):
        son = None
        for r in g.itertuples():
            if son is None or r.s >= son + pd.Timedelta(hours=12): son = r.s; R.append(r)
    return pd.DataFrame(R).reset_index(drop=True)
def main():
    kontrol(H, "HEDEF-UZAT-v1"); t0 = time.time(); T = pd.read_csv(f"{HT.KOK}/veri/gil/iz_alarm.csv", parse_dates=["t"]); T = T[T.model == "eski"]; assert HT.SAHTE or T.coin.nunique() > 100; T["s"] = T.t + pd.to_timedelta(T.m - 720, unit="min"); E = pd.read_csv(C.CSV, parse_dates=["t"]); E = E[(E.guc >= 1) & (E.t < C.simdi() - pd.Timedelta(minutes=10)) & ~E.coin.str.contains("·α")]; T = ilkler(pd.concat([T[["coin", "s", "w", "d"]], pd.DataFrame(dict(coin=E.coin, s=E.t, w=1., d="canli"))], ignore_index=True)); T.loc[(T.d == "canli") & (T.s > C.simdi() - pd.Timedelta(hours=24, minutes=5)), "d"] = "taze"
    with ProcessPoolExecutor(20) as ex: Z = list(ex.map(is_, [(r.coin, str(r.s), "canli" if r.d in ("canli", "taze") else "ars", 5 if r.d == "taze" else 1300) for r in T.itertuples()], chunksize=10))
    print("hata", [z for z in Z if z and "hata" in z][:3], sum(z is None for z in Z), flush=True); ok = [bool(z) and "hata" not in z for z in Z]; T = pd.concat([T.drop(columns="Index", errors="ignore")[ok].reset_index(drop=True), pd.DataFrame([z for z, k in zip(Z, ok) if k])], axis=1); f = lambda x: f"%{100*x:+.2f}" if x == x else "—"; o_ = lambda x, k: np.average(x[k], weights=x.w) if len(x) else np.nan; dl = [T[T.d == d] for d in ("secim", "sinav", "canli")]; KA = dict(hep="her zaman", v1="hacim sinyal anındaki kadar güçlüyse", v3="hacim önceki saatin ≥3 katıysa", alici="hacim güçlü ve alıcı ≥%55 ise"); ad = lambda q: "**+%10'da sat (bugünkü)**" if q == "taban" else f"{KA[q[0]]} tut; stop +%{100*q[1]:.0f}'e; " + ("hacim yarıya inince sat" if q[2] == "son" else f"tepeden %{100*q[2]:.0f} geri gelince sat")
    W = sorted(["taban"] + GR, key=lambda q: -o_(dl[0], str(q))); L = ["# 🎯 +%10'da satmalı mı, stopu yükseltip beklemeli mi?", "", f"Seçim {len(dl[0])} · sınav {len(dl[1])} · canlı {len(dl[2])} sinyal; +%10'a ulaşan {' / '.join(str(int(x.ul.sum())) for x in dl)} · spec `{H}` · yön başı %0,20 masraf", "", "Sayılar yalnız **+%10'a ulaşan** sinyallerin ortalama neti (seçim / sınav / canlı). Ulaşmayanlarda sonuç zaten aynı.", "", "| Kural | Seçim | Sınav | Canlı | +%20 üstü biten | +%10'dan az biten |", "|---|---|---|---|---|---|"]
    U = [x[x.ul] for x in dl]; Y = pd.concat(U)
    for q in W: L.append(f"| {ad(q)} | " + " | ".join(f(o_(x, str(q))) for x in U) + f" | %{100*(Y[str(q)] >= .196).mean():.0f} | %{100*(Y[str(q)] < .0959).mean():.0f} |")
    b = next(q for q in W if q != "taban"); s = dl[1]; dd = (s[str(b)] - s.taban) * s.w; p = GO.pay((s[str(b)] - s.taban).values, s.w.values, s.s.dt.date.values); en = dd.groupby(s.coin).sum().nlargest(3).index; x3 = dd[~s.coin.isin(en)].sum(); g = o_(dl[0], str(b)) > o_(dl[0], "taban") and p >= .9 and x3 > 0 and o_(dl[2], str(b)) > o_(dl[2], "taban")
    L += ["", f"## Karar: {'GEÇTİ' if g else 'geçmedi'} — {ad(b)}", "", f"Sınavda üstün olma güveni %{100*p:.0f} (gereken %90) · en iyi 3 coin ({', '.join(en)}) hariç fark {'artı' if x3 > 0 else 'eksi'}", "", "## +%10'a ulaşınca hacim durumu ne söylüyor?", "", "| Ulaşma anında | Adet | 24 saatte +%20 gören | +%30 gören |", "|---|---|---|---|"]
    for k, n in (("k_v1", "hacim sinyal anındaki kadar güçlü"), ("k_v3", "hacim önceki saatin ≥3 katı"), ("k_alici", "hacim güçlü ve alıcı ≥%55")):
        for z, e in ((True, ""), (False, " değil")): y = Y[Y[k] == z]; L.append(f"| {n}{e} | {len(y)} | %{100*(y.mfe >= .2).mean():.0f} | %{100*(y.mfe >= .3).mean():.0f} |")
    Q = pd.concat([U[2], T[(T.d == "taze") & T.ul]]).sort_values("s", ascending=False); L += ["", f"## Canlıda +%10'a ulaşanlar: satsak +%9,6; '{ad(b)}' olsaydı", "", "| Coin | Sinyal (TR) | En yüksek | Bu kuralla | |", "|---|---|---|---|---|"] + [f"| {r.coin} | {r.s+C.TR:%d.%m %H:%M} | {f(r.mfe)} | {f(getattr(r, 'x'))} | {'sürüyor' if r.d == 'taze' else ''} |" for r in Q.assign(x=Q[str(b)]).itertuples()] + ["", f"<sub>{time.time()-t0:.0f} sn · alım önerisi değildir</sub>"]; print("\n".join(L)); open(f"{HT.OUT}/hacim_hedef_uzat_rapor.md", "w").write("\n".join(L))
if __name__ == "__main__": main()
