# TURNUVA-v2: tek ön-kayıtlı hipotez (TREND_DIP) — gerçek işlem simülasyonu (stop / hedef / süre / maliyet) + portföy simülasyonu
import os, sys, json, time, hashlib, numpy as np, pandas as pd
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK)
from turnuva.gosterge import sinyaller, ema, atr, rsi
from turnuva.kos import bar
SY = os.path.join(KOK, "spec_turnuva_v2.json"); SPEC = json.load(open(SY)); HASH = hashlib.sha256(open(SY, "rb").read()).hexdigest()[:12]
OUT = os.path.join(KOK, "sonuc"); I = SPEC["islem"]; HR, SURE, MAL = I["hedef_R"], I["sure_saat"], I["maliyet"]; GK = SPEC["gecme_kriteri"]

def hazirla(P):
    t0 = time.time()
    pan = lambda k: pd.DataFrame({c: d[k] for c, d in P.items()})
    C = pan("c"); C.index = C.index + pd.Timedelta("1h"); C = C.sort_index().asfreq("1h"); idx = C.index
    H, L, QV = (pan(k).set_axis(pan(k).index + pd.Timedelta("1h")).reindex(idx) for k in ("h", "l", "qv"))
    LIK = (QV.rolling(24, min_periods=20).sum() >= SPEC["evren"]["min_qv24"]) & (C.notna().cumsum() >= SPEC["evren"]["min_yas_saat"])
    coins = list(C.columns); ti = pd.Series(np.arange(len(idx)), index=idx)
    A4 = pd.DataFrame(index=idx, columns=coins, dtype="float32"); R1 = pd.DataFrame(index=idx, columns=coins, dtype="float32")
    SIG = {k: [] for k in ["rsi2_connors·4H", "zskor_dip_trendde·1H", "bb_alt_trendde·1H", "taker_alim_baskisi·1H", "ref_plan·4H"]}
    for j, (k, d) in enumerate(P.items()):
        if len(d) < 24 * 40: continue
        x1 = d.copy(); x1.index = x1.index + pd.Timedelta("1h"); x4 = bar(d, "4h")
        if len(x4) < 220: continue
        a = (atr(x4.h, x4.l, x4.c, 14) / x4.c).reindex(idx, method="ffill"); A4[k] = a.values; R1[k] = rsi(x1.c, 14).reindex(idx).values
        S1, S4 = sinyaller(x1.astype("float64")), sinyaller(x4.astype("float64"))
        for ad, S, col in [("rsi2_connors·4H", S4, "rsi2_connors"), ("zskor_dip_trendde·1H", S1, "zskor_dip_trendde"), ("bb_alt_trendde·1H", S1, "bb_alt_trendde"),
                           ("taker_alim_baskisi·1H", S1, "taker_alim_baskisi"), ("ref_plan·4H", S4, "ref_plan")]:
            t = S.index[S[col].values]; t = t[t.isin(idx)]; SIG[ad].append(np.c_[ti[t].values, np.full(len(t), j)])
    SIG = {k: np.concatenate(v) if v else np.zeros((0, 2), int) for k, v in SIG.items()}
    b4 = bar(P["BTC"], "4h"); rej = (ema(b4.c, 20) > ema(b4.c, 50)).reindex(idx, method="ffill").fillna(False).values
    print(f"[hazır] {C.shape} · sinyal {', '.join(f'{k}={len(v)}' for k, v in SIG.items())} · {time.time()-t0:.0f} sn", flush=True)
    return dict(idx=idx, coins=coins, C=C.values.astype("float32"), H=H.values.astype("float32"), L=L.values.astype("float32"), LIK=LIK.values, A4=A4.values.astype("float32"), R1=R1.values.astype("float32"), rej=rej, SIG=SIG)

def simule(Z, tc, ortusme_yok=True):
    C, H, L, A4, LIK = Z["C"], Z["H"], Z["L"], Z["A4"], Z["LIK"]; n = len(Z["idx"])
    tc = np.unique(tc, axis=0); t, c = tc[:, 0], tc[:, 1]
    ok = (t + SURE < n) & LIK[t, c] & ~np.isnan(C[t, c]) & ~np.isnan(A4[t, c]); t, c = t[ok], c[ok]
    e = C[t, c]; r = np.maximum(0.02, 1.5 * A4[t, c]); st, hd = e * (1 - r), e * (1 + HR * r)
    w = t[:, None] + np.arange(1, SURE + 1)[None, :]; Lw, Hw = L[w, c[:, None]], H[w, c[:, None]]
    sv, hv = np.nan_to_num(Lw, nan=np.inf) <= st[:, None], np.nan_to_num(Hw, nan=-np.inf) >= hd[:, None]
    si = np.where(sv.any(1), sv.argmax(1), SURE + 9); hi = np.where(hv.any(1), hv.argmax(1), SURE + 9)
    son = C[t + SURE, c]; son = np.where(np.isnan(son), e, son)
    R = np.where(si <= hi, np.where(si < SURE + 9, -1.0, (son / e - 1) / r), HR)          # aynı mumda ikisi de: stop
    R = np.where((si > SURE) & (hi > SURE), (son / e - 1) / r, R)
    cik = t + np.minimum(np.minimum(si, hi) + 1, SURE)
    D = pd.DataFrame(dict(t=t, c=c, R=R - MAL / r, risk=r, ret=R * r - MAL, cik=cik)).sort_values(["c", "t"])
    if ortusme_yok:
        keep = np.zeros(len(D), bool); cc, tt, kk = D.c.values, D.t.values, D.cik.values; son_c, mesgul = -1, -1
        for i in range(len(D)):
            if cc[i] != son_c: son_c, mesgul = cc[i], -1
            if tt[i] >= mesgul: keep[i] = True; mesgul = kk[i]
        D = D[keep]
    D["ay"] = Z["idx"][D.t].strftime("%Y-%m"); D["gun"] = Z["idx"][D.t].floor("D"); D["rej"] = Z["rej"][D.t]; D["r1"] = Z["R1"][D.t, D.c]
    return D.sort_values("t").reset_index(drop=True)

def ozet(D):
    if len(D) < 10: return None
    b = D.groupby(D.gun.dt.floor("2D")).R.mean(); m = D.groupby("ay").R.mean(); pos, neg = D.R[D.R > 0].sum(), -D.R[D.R < 0].sum()
    return dict(n=len(D), R=D.R.mean(), t=b.mean() / b.std() * np.sqrt(len(b)) if len(b) > 5 and b.std() > 0 else np.nan, kaz=(D.R > 0).mean(), pf=pos / neg if neg > 0 else np.nan,
                ret=D.ret.mean(), kazort=D.ret[D.R > 0].mean(), kayort=D.ret[D.R <= 0].mean(), poz_ay=(m > 0).mean(), poz_ay_n=int((m > 0).sum()), ay_n=len(m), gunluk=len(D) / max(D.gun.nunique(), 1), aylar=m)

def portfoy(D, Z, a, b):
    X = D[(D.ay >= a) & (D.ay <= b)].sort_values(["t", "r1"]); risk, mx = SPEC["portfoy"]["risk_islem"], SPEC["portfoy"]["max_eszamanli"]
    eq, acik, egri, alinan = 1.0, [], [], 0
    for t, g in X.groupby("t"):
        kapan = [x for x in acik if x[0] <= t]; acik = [x for x in acik if x[0] > t]
        for x in kapan: eq += x[1] * x[2]
        for _, r in g.iterrows():
            if len(acik) >= mx: break
            acik.append((r.cik, eq * risk, r.R)); alinan += 1
        egri.append((t, eq))
    for x in acik: eq += x[1] * x[2]
    E = pd.Series([v for _, v in egri] + [eq]); yil = max((Z["idx"][X.t.max()] - Z["idx"][X.t.min()]).days / 365.25, 1e-9) if len(X) else 1
    return dict(son=eq, yillik=eq ** (1 / yil) - 1, maxdd=(E / E.cummax() - 1).min(), islem=alinan, ayda=alinan / (yil * 12))

def rapor(Z, S):
    Dg, Ds = SPEC["donemler"]["gelistirme"], SPEC["donemler"]["sakli_sinav"]
    fz = lambda D, p: D[(D.ay >= p[0]) & (D.ay <= p[1])]
    TD = S["TREND_DIP"]; g, s = ozet(fz(TD, Dg)), ozet(fz(TD, Ds)); rg, rs = ozet(fz(S["rastgele"], Dg)), ozet(fz(S["rastgele"], Ds))
    gec_g = g and g["R"] >= GK["min_R"] and g["t"] >= GK["min_t"] and g["poz_ay"] >= GK["min_poz_ay"] and g["pf"] >= GK["min_pf"] and g["R"] > rg["R"]
    gec_s = s and s["R"] > 0 and s["poz_ay_n"] >= GK["sak_min_poz_ay_n"]
    pg, ps = portfoy(TD, Z, *Dg), portfoy(TD, Z, *Ds)
    p = lambda v, d=1: "—" if v is None or pd.isna(v) else f"%{100*v:+.{d}f}"; r_ = lambda v: "—" if v is None or pd.isna(v) else f"{v:+.3f}R"
    karar = "✅ GEÇTİ — canlı sisteme alınabilir" if gec_g and gec_s else ("⚠️ Geliştirmeyi geçti, saklı sınavı geçemedi — canlıya alınmaz" if gec_g else "❌ GEÇMEDİ — canlıya alınmaz")
    L = [f"# Strateji turnuvası v2 — TREND_DIP", "", f"## Sonuç: {karar}", "",
         "**Ne test edildi:** Yükseliş trendindeki bir coin kısa vadede aşırı satıma düştüğünde (4H RSI-2 < 10, 1H z-skor < −2 ya da 1H alt Bollinger altı) almak.",
         f"**İşlem kuralı:** sinyal mumunun kapanışında al · stop %2 ya da 1,5×ATR(4H) (hangisi genişse) · hedef {str(HR).replace('.', ',')}R · {SURE} saatte sonuç yoksa çık · komisyon+kayma %{100*MAL:.1f} düşüldü.",
         f"**Veri:** Binance spot, delist olanlar dahil, günlük hacmi ≥ 2M$ coinler · geliştirme {Dg[0]}–{Dg[1]} · saklı sınav {Ds[0]}–{Ds[1]} (kural önceden yazıldı, spec `{HASH}`).", "",
         "## İşlem sonuçları", "", "| | Geliştirme (30 ay) | Saklı sınav (4 ay) |", "|---|---|---|"]
    rows = [("İşlem sayısı", lambda x: f"{x['n']:,} (günde ~{x['gunluk']:.0f})"), ("Kazanan işlem oranı", lambda x: f"%{100*x['kaz']:.0f}"),
            ("Kazananların ortalaması", lambda x: p(x["kazort"])), ("Kaybedenlerin ortalaması", lambda x: p(x["kayort"])),
            ("İşlem başı ortalama (net)", lambda x: f"**{p(x['ret'],2)}** ({r_(x['R'])})"), ("Kâr faktörü (kazanç ÷ kayıp)", lambda x: f"{x['pf']:.2f}"),
            ("Kârlı ay", lambda x: f"{x['poz_ay_n']}/{x['ay_n']}"), ("İstatistiksel güç (t)", lambda x: f"{x['t']:.1f}")]
    L += [f"| {a} | {f(g) if g else '—'} | {f(s) if s else '—'} |" for a, f in rows]
    L += ["", "## Kıyas — aynı işlem kurallarıyla (işlem başı net R)", "", "| Strateji | Geliştirme | Saklı sınav |", "|---|---|---|",
          f"| **TREND_DIP** | **{r_(g['R'] if g else None)}** | **{r_(s['R'] if s else None)}** |",
          f"| Rastgele coin al (aynı saatler) | {r_(rg['R'] if rg else None)} | {r_(rs['R'] if rs else None)} |"]
    for k, ad in [("ref_plan·4H", "Mevcut ana liste (4H plan)")]:
        a, b = ozet(fz(S[k], Dg)), ozet(fz(S[k], Ds)); L.append(f"| {ad} | {r_(a['R'] if a else None)} | {r_(b['R'] if b else None)} |")
    L += ["", "## Kasa simülasyonu", "", f"İşlem başına kasanın %{100*SPEC['portfoy']['risk_islem']:.1f}'i risk · aynı anda en fazla {SPEC['portfoy']['max_eszamanli']} işlem · aynı saatte birden çok sinyal varsa en derin aşırı satım önce.", "",
          "| | Geliştirme | Saklı sınav |", "|---|---|---|",
          f"| 10.000 $ → | {10000*pg['son']:,.0f} $ | {10000*ps['son']:,.0f} $ |", f"| Yıllık getiri | {p(pg['yillik'],0)} | {p(ps['yillik'],0)} (yıllığa çevrilmiş) |",
          f"| En büyük düşüş | {p(pg['maxdd'],1)} | {p(ps['maxdd'],1)} |", f"| Ayda işlem | ~{pg['ayda']:.0f} | ~{ps['ayda']:.0f} |"]
    if s:
        L += ["", "## Saklı sınav ayları (işlem başı net R)", "", "| " + " | ".join(s["aylar"].index) + " |", "|" + "---|" * len(s["aylar"]), "| " + " | ".join(f"{v:+.3f}" for v in s["aylar"].values) + " |"]
    # ikincil (karar dışı) — yalnız iki dönemde de pozitif olanlar gösterilir
    ik = []
    for k, ad in [("TREND_DIP·BTC_yukari", "Yalnız BTC 4H yükselişteyken"), ("TREND_DIP·taker", "+ 1H alıcı baskısı teyidi"), ("rsi2_connors·4H", "Sadece 4H RSI-2"),
                  ("zskor_dip_trendde·1H", "Sadece 1H z-skor"), ("bb_alt_trendde·1H", "Sadece 1H alt Bollinger")]:
        a, b = ozet(fz(S[k], Dg)), ozet(fz(S[k], Ds))
        if a and b and a["R"] > 0 and b["R"] > 0: ik.append(f"| {ad} | {a['n']:,} | {r_(a['R'])} | {a['poz_ay_n']}/{a['ay_n']} | {r_(b['R'])} | {b['poz_ay_n']}/{b['ay_n']} |")
    if ik:
        L += ["", "## İki dönemde de kârlı kalan varyantlar (bilgi amaçlı — karar kriteri değil)", "", "| Varyant | İşlem (gel.) | Gel. R | Gel. kârlı ay | Saklı R | Saklı kârlı ay |", "|---|---|---|---|---|---|"] + ik
    L += ["", f"<sub>Geçme kriteri (önceden yazıldı): geliştirmede {SPEC['gecme_kriteri']['gelistirme']}; saklı sınavda {SPEC['gecme_kriteri']['sakli_sinav']}. Geliştirme: {'✅' if gec_g else '❌'} · saklı sınav: {'✅' if gec_s else '❌'}. Yatırım tavsiyesi değildir.</sub>"]
    return "\n".join(L), gec_g, gec_s

if __name__ == "__main__":
    if os.environ.get("TURNUVA_SENTETIK"):
        rng = np.random.default_rng(1); t = pd.date_range("2024-01-01", "2026-11-30 23:00", freq="1h"); P = {}
        for k in ["BTC"] + [f"C{i}" for i in range(int(os.environ["TURNUVA_SENTETIK"]))]:
            c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(t)))); P[k] = pd.DataFrame(dict(o=c, h=c * 1.006, l=c * 0.994, c=c, qv=rng.lognormal(14.6, 0.4, len(t)), n=500.0, tbq=0.0), index=t).astype("float64"); P[k]["tbq"] = P[k].qv * rng.uniform(0.4, 0.62, len(t))
    else:
        from gil.veri import panel; P = panel()
        P = {k: d for k, d in P.items() if not (pd.Series([k]).str.fullmatch(r"[A-Z]{3,6}B").iat[0] and k not in ("BNB", "ARB", "ORB", "COMB", "SUB", "CRB") and float(d.c.iloc[-1]) > 5)}
    Z = hazirla(P); del P; G = Z["SIG"]
    td = np.concatenate([G["rsi2_connors·4H"], G["zskor_dip_trendde·1H"], G["bb_alt_trendde·1H"]])
    S = {"TREND_DIP": simule(Z, td)}
    S["TREND_DIP·BTC_yukari"] = S["TREND_DIP"][S["TREND_DIP"].rej == True]
    tk = set(map(tuple, G["taker_alim_baskisi·1H"])); tk |= {(a + 1, b) for a, b in tk} | {(a - 1, b) for a, b in tk}
    S["TREND_DIP·taker"] = simule(Z, np.array([x for x in map(tuple, td) if x in tk] or np.zeros((0, 2), int)).reshape(-1, 2))
    for k in ["rsi2_connors·4H", "zskor_dip_trendde·1H", "bb_alt_trendde·1H", "ref_plan·4H"]: S[k] = simule(Z, G[k])
    rng = np.random.default_rng(7); lt, lc = np.nonzero(Z["LIK"]); sec = rng.choice(len(lt), min(len(lt), 4 * len(td)), replace=False)
    S["rastgele"] = simule(Z, np.c_[lt[sec], lc[sec]])
    md, gg, gs = rapor(Z, S); open(f"{OUT}/turnuva_v2_rapor.md", "w").write(md); print(md)
    S["TREND_DIP"].assign(coin=lambda d: np.array(Z["coins"])[d.c]).drop(columns=["c"]).to_csv(f"{OUT}/turnuva_v2_islemler.csv.gz", index=False)
