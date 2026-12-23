"""PUMP-ERKEN-v1: pump başladığı dakikada (yalnız herkese açık Binance 1m verisiyle) girmek kazandırıyor mu?
python -m olay.pump          # gerçek test (aylık, kaldığı yerden devam)
KDL_SAHTE=1 python -m olay.pump   # öz test (tetik + ölçüm + değerlendirme)"""
import os, sys, io, json, time, hashlib, zipfile
import numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK)
from olay.kripto import t_kume, rejim_btc, STABIL  # noqa: E402

SP_YOL = os.path.join(KOK, "spec_pump.json"); SP = json.load(open(SP_YOL, encoding="utf-8"))
SP_HASH = hashlib.sha256(open(SP_YOL, "rb").read()).hexdigest()[:12]
SONUC = os.environ.get("KDL_SONUC", os.path.join(KOK, "sonuc")); OUT = f"{SONUC}/pump"; os.makedirs(OUT, exist_ok=True)
TK = SP["tetik"]; GEC = [0, 1, 5]; TUT = SP["tutma_dk"]


def _ilerleme(metin):
    print(metin, flush=True)
    open(f"{SONUC}/pump_ilerleme.log", "a").write(f"{pd.Timestamp.now('UTC'):%H:%M:%S} {metin}\n")


def dakika_oku(icerik):
    with zipfile.ZipFile(io.BytesIO(icerik)) as z:
        d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 7, 10])
    if not str(d.iat[0, 0]).strip().isdigit(): d = d.iloc[1:]
    d = d.astype("float64"); d.columns = ["t", "o", "h", "l", "c", "qv", "aq"]
    t = d["t"].astype("int64").to_numpy(); t = np.where(t > 10 ** 14, t // 1000, t)
    d["t"] = pd.to_datetime(t, unit="ms")
    return d.reset_index(drop=True)


def tetikler(d):
    """Nedensel tetik: yalnız tetik mumu ve öncesi kullanılır."""
    taban = d.qv.shift(1).rolling(1440, min_periods=1000).mean()
    tepe = d.h.shift(1).rolling(60, min_periods=60).max()
    m = ((d.qv >= TK["hacim_kat_min"] * taban) & (taban > 0) & (d.c / d.o - 1 >= TK["dakika_getiri_min"])
         & (d.aq >= TK["alici_orani_min"] * d.qv) & (d.c > tepe) & (d.qv >= TK["hacim_usdt_min"]))
    m &= d.t <= d.t.iloc[-1] - pd.Timedelta(minutes=90)
    idx, son = [], None
    for i in np.flatnonzero(m.to_numpy()):
        if son is None or d.t.iat[i] - d.t.iat[son] >= pd.Timedelta(hours=24):
            idx.append(i); son = i
    return idx


def olc(d, idx, sym):
    o, c, t = d.o.to_numpy(), d.c.to_numpy(), d.t
    out = []
    for i in idx:
        sat = {"coin": sym, "t": t.iat[i], "hacim_kat": float(d.qv.iat[i] / max(d.qv.iloc[max(0, i - 1440):i].mean(), 1e-9)),
               "dakika_%": 100 * (c[i] / o[i] - 1)}
        for g in GEC:
            e = i + 1 + g
            if e >= len(d) or (t.iat[e] - t.iat[i]) > pd.Timedelta(minutes=g + 3): continue   # boşluk varsa ölçme
            for h in TUT:
                x = e + h - 1
                if x < len(d) and (t.iat[x] - t.iat[e]) <= pd.Timedelta(minutes=h + 5):
                    sat[f"r{h}_{g}"] = c[x] / o[e] - 1
        out.append(sat)
    return out


def buyuk_pump(d, idx):
    """+%20'lik 1 saatlik mumlar ve zirveden önce tetik olup olmadığı (bilgi)."""
    s = d.set_index("t"); H = s.resample("1h").agg({"o": "first", "h": "max"}).dropna()
    zirve = s.h.groupby(s.index.floor("1h")).idxmax()
    tt = set(d.t.iloc[idx]) if idx else set()
    tets = sorted(tt); out = []
    for saat, r in H[H.h / H.o - 1 >= 0.20].iterrows():
        z = zirve.get(saat)
        once = any(saat - pd.Timedelta(hours=1) <= x < z for x in tets) if z is not None else False
        out.append({"saat": saat, "yakalandi": once})
    return out


def isle(sym, ay):
    from lab.veri import al, ARSIV  # noqa: PLC0415
    r = al(f"{ARSIV}/data/spot/monthly/klines/{sym}/1m/{sym}-1m-{ay}.zip")
    if r is None: return [], []
    d = dakika_oku(r.content)
    if len(d) < 2000: return [], []
    idx = tetikler(d)
    return olc(d, idx, sym), buyuk_pump(d, idx)


def evren():
    from lab.veri import s3_liste, uygun  # noqa: PLC0415
    on, _ = s3_liste("data/spot/monthly/klines/")
    S = sorted(p.split("/")[-2] for p in on)
    return [s for s in S if s.endswith("USDT") and uygun(s) and s[:-4] not in STABIL]


def topla():
    from elenen_kontrol import kontrol  # noqa: PLC0415
    kontrol(SP_HASH, SP["surum"])
    S = evren(); aylar = [str(p) for p in pd.period_range(*SP["donem"], freq="M")]
    _ilerleme(f"evren: {len(S)} USDT paritesi · {len(aylar)} ay")
    bitis = time.time() + 60 * float(os.environ.get("KDL_SURE_DK", "290"))
    for ay in aylar:
        yol = f"{OUT}/olay_{ay}.csv"
        if os.path.exists(yol): continue
        if time.time() > bitis:
            kalan = sum(not os.path.exists(f"{OUT}/olay_{a}.csv") for a in aylar)
            _ilerleme(f"süre doldu — {kalan} ay kaldı; bir sonraki koşu kaldığı yerden devam eder")
            return False
        t0 = time.time(); E, P = [], []
        with ThreadPoolExecutor(16) as ex:
            for e, p in ex.map(lambda s: isle(s, ay), S):
                E += e; P += p
        pd.DataFrame(E).to_csv(yol, index=False)
        pd.DataFrame(P).to_csv(f"{OUT}/buyuk_{ay}.csv", index=False)
        _ilerleme(f"{ay}: {len(E)} tetik · {len(P)} büyük pump saati · {time.time() - t0:.0f} sn")
    return True


def degerlendir(X, dusus):
    K = SP["kapilar"]; out = []
    for g in GEC:
        for h in TUT:
            k = f"r{h}_{g}"
            if k not in X: continue
            x = X.dropna(subset=[k]).copy()
            if not len(x): continue
            for etiket, c in (("", SP["maliyet_taraf"]), ("_duy", SP["maliyet_taraf_duyarlilik"])):
                x["net" + etiket] = (1 + x[k]) * (1 - c) / (1 + c) - 1
            x["gun"] = pd.to_datetime(x.t).dt.floor("D"); x["dusus"] = x.gun.map(dusus).fillna(False).astype(bool)
            dd = x[x.dusus]; y1, y2 = x[x.gun < "2025-01-01"], x[x.gun >= "2025-01-01"]
            out.append({"gecikme_dk": g, "tutma_dk": h, "birincil": g == SP["birincil_gecikme_dk"] and h == SP["birincil_tutma_dk"],
                        "n": len(x), "ort_net_%": 100 * x.net.mean(), "medyan_%": 100 * x.net.median(), "kazanan_%": 100 * (x.net > 0).mean(),
                        "t": t_kume(x.net, x.gun), "duy_%": 100 * x.net_duy.mean(), "dusus_n": len(dd),
                        "dusus_ort_%": 100 * dd.net.mean() if len(dd) else np.nan,
                        "y1_%": 100 * y1.net.mean() if len(y1) else np.nan, "y2_%": 100 * y2.net.mean() if len(y2) else np.nan})
    T = pd.DataFrame(out)
    T["GECTI"] = (T.birincil & (T.n >= K["n_min"]) & (T["ort_net_%"] > 0) & (T.t >= K["t_min_gun_kumeli"]) & (T.dusus_n >= K["dusus_n_min"])
                  & (T["dusus_ort_%"] > 0) & (T["y1_%"] > 0) & (T["y2_%"] > 0) & (T["duy_%"] > 0))
    return T


def rapor(T, X, P):
    b = T[T.birincil].iloc[0] if T.birincil.any() else None
    gecti = bool(b is not None and b.GECTI)
    yak = 100 * P.yakalandi.mean() if len(P) else float("nan")
    L = [f"# 🚀 Pump erken yakalama testi ({SP['surum']})", "",
         f"Spec `{SP_HASH}` · {SP['donem'][0]} → {SP['donem'][1]} · yalnız herkese açık Binance dakikalık verisi · delist olan coinler dahil · maliyet her yön %0,25",
         "", f"**Sonuç: {'✅ GEÇTİ — canlı kağıt teste alınabilir' if gecti else '❌ GEÇMEDİ (ELENENLER)'}**", "",
         f"Tetik: dakikalık hacim son 24 saat ortalamasının ≥{TK['hacim_kat_min']} katı · dakikada ≥+%{100 * TK['dakika_getiri_min']:.0f} · alıcı oranı ≥%{100 * TK['alici_orani_min']:.0f} · 60 dk zirvesi kırılımı · ≥{TK['hacim_usdt_min']:,} USDT. "
         f"Toplam {len(X):,} tetik, {X.coin.nunique() if len(X) else 0} coin.", "",
         f"Kontrol: 1 saatte +%20 ve üstü çıkan {len(P):,} pump saatinin %{yak:.0f}'inde tetik zirveden önce oluştu.", "",
         "| Giriş (tetikten sonra) | Tutma | Tetik | Ort. net | Medyan | Kazanan | t | %0,5/yön maliyetle | BTC düşüşteyken (n) | 2023-24 | 2025-26 |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for _, r in T.iterrows():
        v = "**" if r.birincil else ""
        L.append(f"| {v}{r.gecikme_dk} dk{v} | {v}{r.tutma_dk} dk{v} | {r.n} | %{r['ort_net_%']:+.2f} | %{r['medyan_%']:+.2f} | %{r['kazanan_%']:.0f} | {r.t:+.2f} | %{r['duy_%']:+.2f} | %{r['dusus_ort_%']:+.2f} ({r.dusus_n}) | %{r['y1_%']:+.2f} | %{r['y2_%']:+.2f} |")
    L += ["", "_Geçme şartı (ön-kayıt, birincil: tetikten 1 dk sonra giriş, 15 dk tutma): ≥40 tetik · ort. net > 0 · gün-kümeli t ≥ 2 · BTC düşüşteyken de > 0 (≥10) · iki yarıda > 0 · %0,5/yön maliyetle de > 0._"]
    return "\n".join(L), gecti


def test():
    import glob  # noqa: PLC0415
    X = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(f"{OUT}/olay_*.csv")) if os.path.getsize(f) > 5], ignore_index=True)
    Pp = [pd.read_csv(f) for f in sorted(glob.glob(f"{OUT}/buyuk_*.csv")) if os.path.getsize(f) > 5]
    P = pd.concat(Pp, ignore_index=True) if Pp else pd.DataFrame(columns=["saat", "yakalandi"])
    X["t"] = pd.to_datetime(X.t)
    _ilerleme(f"değerlendirme: {len(X)} tetik")
    T = degerlendir(X, rejim_btc()); T.to_csv(f"{SONUC}/pump_sonuc.csv", index=False)
    md, gecti = rapor(T, X, P); open(f"{SONUC}/pump_rapor.md", "w", encoding="utf-8").write(md); print(md)
    open(os.path.join(KOK, "baslik.txt"), "w").write(f"🚀 Pump erken yakalama testi — {'✅ GEÇTİ' if gecti else '❌ geçmedi'}")


def oztest():
    rng = np.random.default_rng(0); n = 44640
    t = pd.date_range("2024-03-01", periods=n, freq="min")
    for etki, ad in ((0.0, "etkisiz"), (0.03, "gömülü +%3")):
        r = rng.normal(0, 0.0005, n)
        olay = 2000 + 1500 * np.arange(28) + rng.integers(0, 50, 28)      # 24 saatten seyrek → hepsi sayılmalı
        for i in olay:
            r[i] = 0.04; r[i + 1:i + 16] = etki / 15                       # tetik mumu +%4, sonra 15 dk boyunca etki
        c = np.cumprod(1 + r); o = np.r_[c[0], c[:-1]]; h = np.maximum(o, c) * 1.0002
        qv = rng.uniform(800, 1200, n); qv[olay] = 60000; aq = qv * 0.5; aq[olay] = 50000
        d = pd.DataFrame({"t": t, "o": o, "h": h, "l": np.minimum(o, c), "c": c, "qv": qv, "aq": aq})
        idx = tetikler(d); X = pd.DataFrame(olc(d, idx, "SAHTEUSDT"))
        T = degerlendir(X, pd.Series(dtype=bool)); b = T[(T.gecikme_dk == 1) & (T.tutma_dk == 15)].iloc[0]
        print(f"{ad}: {len(idx)} tetik (28 gömülü) · 1dk/15dk ort. net %{b['ort_net_%']:+.2f}")
        assert len(idx) == 28 and set(idx) == set(olay), "tetikler gömülü olaylarla eşleşmiyor"
        if etki == 0.0: assert b["ort_net_%"] < 0, "etkisiz durumda maliyet sonrası eksi olmalı"
        else: assert b["ort_net_%"] > 1.0, "gömülü etki ölçülemedi"
    # nedensellik: tetik sonrası veriyi değiştirmek tetiği değiştirmemeli
    d2 = d.copy(); i0 = idx[0]; d2.loc[i0 + 1:, ["o", "h", "l", "c"]] *= 0.5
    assert tetikler(d2)[0] == i0, "tetik gelecek veriye bakıyor"
    print("ÖZ TEST GEÇTİ ✓")


if __name__ == "__main__":
    if os.environ.get("KDL_SAHTE"): oztest()
    else:
        if topla(): test()
        else: open(os.path.join(KOK, "devam.txt"), "w").write("1")   # iş akışı kendini yeniden başlatır (e-posta yok)
