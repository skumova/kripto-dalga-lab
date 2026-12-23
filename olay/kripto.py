"""OLAY-KRİPTO-v1: Binance spot listeleme ve vadeli açılış olaylarının piyasa yönünden bağımsız getirisi.
python -m olay.kripto           (gerçek arşiv; GitHub Actions)
KDL_SAHTE=1 python -m olay.kripto   (sentetik öz test)"""
import os, sys, io, json, math, hashlib, zipfile
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK)
SP_YOL = os.path.join(KOK, "spec_olay.json"); SP = json.load(open(SP_YOL, encoding="utf-8"))
SP_HASH = hashlib.sha256(open(SP_YOL, "rb").read()).hexdigest()[:12]
SONUC = os.environ.get("KDL_SONUC", os.path.join(KOK, "sonuc")); os.makedirs(SONUC, exist_ok=True)
SAHTE = bool(os.environ.get("KDL_SAHTE"))
BAS, BIT = (pd.Timestamp(x) for x in SP["donem"])
STABIL = {"USDC", "BUSD", "TUSD", "USDP", "FDUSD", "DAI", "PAX", "USDS", "EUR", "GBP", "AUD", "TRY", "BRL", "AEUR", "EURI", "USD1", "XUSD", "PYUSD", "USDE", "RLUSD"}


def saat_oku(icerik):
    with zipfile.ZipFile(io.BytesIO(icerik)) as z:
        d = pd.read_csv(z.open(z.namelist()[0]), header=None)
    if not str(d.iat[0, 0]).strip().isdigit(): d = d.iloc[1:]
    d = d.iloc[:, [0, 1, 4]].astype("float64"); d.columns = ["t", "o", "c"]
    t = d["t"].astype("int64"); t = np.where(t > 10 ** 14, t // 1000, t)
    d["t"] = pd.to_datetime(t, unit="ms")
    return d.set_index("t")


def aylik_1h(piyasa, sym, aylar):
    from lab.veri import al, ARSIV
    kok = "data/spot/monthly/klines" if piyasa == "spot" else "data/futures/um/monthly/klines"
    parca = []
    for ay in aylar:
        r = al(f"{ARSIV}/{kok}/{sym}/1h/{sym}-1h-{ay}.zip")
        if r is not None: parca.append(saat_oku(r.content))
    return pd.concat(parca).sort_index() if parca else None


def ilk_ay(piyasa, sym):
    from lab.veri import s3_liste
    kok = "data/spot/monthly/klines" if piyasa == "spot" else "data/futures/um/monthly/klines"
    _, dos = s3_liste(f"{kok}/{sym}/1h/")
    aylar = sorted(k[-11:-4] for k in dos if k.endswith(".zip"))
    return aylar[0] if aylar else None


def sonraki_aylar(ay, n=2):
    p = pd.Period(ay, "M"); return [str(p + i) for i in range(n)]


def olcum(seri, t_olay, btc):
    """seri: 1h o/c (spot). Giriş = olaydan 1s sonra açılan mum. Ufuklar: kapanış."""
    giris_t = t_olay.floor("h") + pd.Timedelta(hours=1)
    if giris_t not in seri.index: return None
    pin = seri.at[giris_t, "o"]; out = {"t": t_olay, "giris_t": giris_t}
    for h in SP["ufuklar_saat"]:
        ct = giris_t + pd.Timedelta(hours=h - 1)
        s2 = seri.loc[giris_t:ct]
        if len(s2) < h * 0.8 or s2.index[-1] < ct - pd.Timedelta(hours=2): out[f"r{h}"] = np.nan; continue
        out[f"r{h}"] = s2["c"].iloc[-1] / pin - 1
        b = btc.loc[giris_t:ct]
        out[f"b{h}"] = b["c"].iloc[-1] / b["o"].iloc[0] - 1 if len(b) else np.nan
    return out


def rejim_btc():
    from lab.veri import sembol_indir
    d = sembol_indir("BTCUSDT").set_index("t")["c"]
    return (d < d.rolling(50).mean()).rename("dusus")


def olaylar_gercek():
    from lab.veri import s3_liste, uygun
    on, _ = s3_liste("data/spot/monthly/klines/")
    spot = sorted(p.split("/")[-2] for p in on)
    spot = [s for s in spot if s.endswith("USDT") and uygun(s) and s[:-4] not in STABIL]
    onf, _ = s3_liste("data/futures/um/monthly/klines/")
    vadeli = {p.split("/")[-2] for p in onf}
    print(f"spot USDT: {len(spot)} · vadeli: {len(vadeli)}", flush=True)
    btc = aylik_1h("spot", "BTCUSDT", [str(p) for p in pd.period_range(BAS - pd.Timedelta(days=40), BIT + pd.Timedelta(days=40), freq="M")])
    def bir(s):
        sat = []
        try:
            a = ilk_ay("spot", s)
            if a is None: return sat
            S = aylik_1h("spot", s, sonraki_aylar(a, 2))
            if S is None or not len(S): return sat
            t0 = S.index[0]
            if BAS <= t0 <= BIT:
                m = olcum(S, t0, btc)
                if m: sat.append({"tur": "SPOT_LISTELEME", "coin": s, **m})
            if s in vadeli:
                fa = ilk_ay("vadeli", s)
                if fa:
                    F = aylik_1h("vadeli", s, [fa])
                    if F is not None and len(F):
                        tf = F.index[0]
                        if BAS <= tf <= BIT and tf - t0 >= pd.Timedelta(days=30):
                            S2 = aylik_1h("spot", s, sonraki_aylar(str(pd.Period(tf, "M")), 2))
                            m = olcum(S2, tf, btc) if S2 is not None else None
                            if m: sat.append({"tur": "VADELI_ACILIS", "coin": s, **m})
        except Exception as e:
            print("hata", s, e, flush=True)
        return sat
    R, log = [], f"{SONUC}/olay_kripto_ilerleme.log"
    with ThreadPoolExecutor(24) as ex:
        for i, r in enumerate(ex.map(bir, spot), 1):
            R += r
            if i % 50 == 0 or i == len(spot):
                open(log, "a").write(f"{pd.Timestamp.now('UTC'):%H:%M:%S} {i}/{len(spot)} sembol · {len(R)} olay\n")
    return pd.DataFrame(R)


def olaylar_sahte(etki=0.0, n=400, seed=1):
    rng = np.random.default_rng(seed); R = []
    gun = pd.date_range(BAS, BIT, freq="D")
    for i in range(n):
        t = gun[rng.integers(len(gun))] + pd.Timedelta(hours=int(rng.integers(24)))
        row = {"tur": "SPOT_LISTELEME" if i % 2 else "VADELI_ACILIS", "coin": f"C{i}USDT", "t": t, "giris_t": t + pd.Timedelta(hours=1)}
        for h in SP["ufuklar_saat"]:
            row[f"r{h}"] = rng.normal(etki * h / 72, 0.03 * math.sqrt(h / 24)); row[f"b{h}"] = rng.normal(0, 0.02 * math.sqrt(h / 24))
        R.append(row)
    return pd.DataFrame(R)


def t_kume(x, gun):
    x = pd.Series(np.asarray(x, float)); mu = x.mean()
    s = (x - mu).groupby(np.asarray(gun)).sum(); G = len(s)
    se = math.sqrt((s ** 2).sum() * G / max(G - 1, 1)) / len(x) if G > 2 else np.nan
    return mu / se if se and se > 0 else np.nan


def degerlendir(R, dusus):
    out = []
    for tur, g in R.groupby("tur"):
        c = SP["maliyet_taraf"][tur]
        for h in SP["ufuklar_saat"]:
            x = g.dropna(subset=[f"r{h}"]).copy()
            if not len(x): continue
            x["net"] = (1 + x[f"r{h}"]) * (1 - c) / (1 + c) - 1
            x["fazla"] = x["net"] - x[f"b{h}"].fillna(0)
            x["gun"] = pd.to_datetime(x["t"]).dt.floor("D")
            x["dusus"] = x["gun"].map(dusus).fillna(False).astype(bool) if dusus is not None else False
            d = x[x.dusus]; y1 = x[pd.to_datetime(x.t) < "2024-01-01"]; y2 = x[pd.to_datetime(x.t) >= "2024-01-01"]
            t = t_kume(x["net"], x["gun"])
            out.append({"tur": tur, "ufuk_s": h, "birincil": h == SP["birincil_ufuk_saat"], "n": len(x),
                        "ort_net_%": 100 * x.net.mean(), "medyan_%": 100 * x.net.median(), "kazanan_%": 100 * (x.net > 0).mean(),
                        "t": t, "fazla_btc_%": 100 * x.fazla.mean(), "dusus_n": len(d), "dusus_ort_%": 100 * d.net.mean() if len(d) else np.nan,
                        "2021-23_%": 100 * y1.net.mean() if len(y1) else np.nan, "2024-26_%": 100 * y2.net.mean() if len(y2) else np.nan,
                        "p": 0.5 * math.erfc(t / math.sqrt(2)) if np.isfinite(t) else 1.0})
    T = pd.DataFrame(out)
    p = T["p"].to_numpy(); o = np.argsort(p); q = np.minimum.accumulate((p[o] * len(p) / (np.arange(len(p)) + 1))[::-1])[::-1]
    T.loc[T.index[o], "q"] = np.minimum(q, 1)
    K = SP["kapilar"]
    T["GECTI"] = (T.birincil & (T.n >= K["n_min"]) & (T["ort_net_%"] > 0) & (T.t >= K["t_min_gun_kumeli"]) & (T.q <= K["bh_q"])
                  & (T.dusus_n >= K["dusus_n_min"]) & (T["dusus_ort_%"] > 0) & (T["2021-23_%"] > 0) & (T["2024-26_%"] > 0))
    return T


def rapor(T):
    L = [f"# 🔎 Olay testi — Binance listeleme ve vadeli açılış ({SP['surum']})", "",
         f"Spec `{SP_HASH}` · dönem {SP['donem'][0]} → {SP['donem'][1]} · giriş: olaydan 1 saat sonra · maliyet dahil", ""]
    for tur in ["SPOT_LISTELEME", "VADELI_ACILIS"]:
        g = T[T.tur == tur]
        if not len(g): continue
        b = g[g.birincil].iloc[0]
        L += [f"## {tur.replace('_', ' ').title()} — {'✅ GEÇTİ (canlı ileri teste)' if b.GECTI else '❌ GEÇMEDİ (ELENENLER)'}", "",
              f"_{SP['olaylar'][tur]}_", "",
              "| Tutma | Olay | Ort. net | Medyan | Kazanan | t | BTC'ye göre | BTC düşüşteyken (n) | 2021-23 | 2024-26 |", "|---|---|---|---|---|---|---|---|---|---|"]
        for _, r in g.iterrows():
            L.append(f"| {'**' if r.birincil else ''}{r.ufuk_s} saat{'**' if r.birincil else ''} | {r.n} | %{r['ort_net_%']:+.2f} | %{r['medyan_%']:+.2f} | %{r['kazanan_%']:.0f} | {r.t:+.2f} | %{r['fazla_btc_%']:+.2f} | %{r['dusus_ort_%']:+.2f} ({r.dusus_n}) | %{r['2021-23_%']:+.2f} | %{r['2024-26_%']:+.2f} |")
        L.append("")
    L += ["_Geçme şartı (ön-kayıt, 72 saat): ≥40 olay · ort. net > 0 · gün-kümeli t ≥ 2 · BH q ≤ 0,05 · BTC düşüşteyken de ort. net > 0 (≥10 olay) · iki yarıda da > 0._"]
    return "\n".join(L)


def main():
    from elenen_kontrol import kontrol; kontrol(SP_HASH, SP["surum"])
    if SAHTE:
        for etki, ad in ((0.0, "etkisiz"), (0.03, "gömülü etki %3")):
            gun = pd.date_range(BAS, BIT, freq="D"); dus = pd.Series(np.random.default_rng(5).random(len(gun)) < 0.4, index=gun)
            T = degerlendir(olaylar_sahte(etki), dus)
            print(ad, "→ birincil geçen:", T[T.birincil & T.GECTI].tur.tolist(), "t:", T[T.birincil].t.round(2).tolist())
        return
    R = olaylar_gercek(); R.to_csv(f"{SONUC}/olay_kripto_olaylar.csv", index=False)
    dusus = rejim_btc()
    T = degerlendir(R, dusus); T.to_csv(f"{SONUC}/olay_kripto_sonuc.csv", index=False)
    md = rapor(T); open(f"{SONUC}/olay_kripto_rapor.md", "w").write(md); print(md)
    open("baslik.txt", "w").write("🔎 Olay testi (kripto): " + ", ".join(f"{t} {'✅' if g else '❌'}" for t, g in T[T.birincil][["tur", "GECTI"]].values))


if __name__ == "__main__":
    main()
