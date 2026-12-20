# GİL özellikleri + olay bazlı etiket. Karar: saatlik mum (açılış t) kapanışında, t.hour ∈ {3,7,11,15,19,23} UTC; giriş açılış(t+1).
import re, numpy as np, pandas as pd
KARAR_SAAT = {3, 7, 11, 15, 19, 23}
BEYAZ_B = {"BNB", "ARB", "ORB", "COMB", "SUB", "CRB", "WLFIB"}
ETIKET = dict(maliyet=0.003, stop_atr=1.5, hedef_r=2.0, sure=12, atr_tabani="1h", karar_saat=[3, 7, 11, 15, 19, 23])   # v1 varsayılanı; v2 spec ile değiştirilir

def wilder(x, n): return x.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
def ema(x, n): return x.ewm(span=n, adjust=False, min_periods=n).mean()
def rsi(c, n=14):
    d = c.diff(); u = wilder(d.clip(lower=0), n); v = wilder((-d).clip(lower=0), n)
    return 100 - 100 / (1 + u / v.replace(0, np.nan))
def atr(h, l, c, n=14):
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1); return wilder(tr, n)
def adx(h, l, c, n=14):
    up = h.diff(); dn = -l.diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=h.index); mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=h.index)
    a = atr(h, l, c, n); pdi = 100 * wilder(pdm, n) / a; mdi = 100 * wilder(mdm, n) / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan); return wilder(dx, n), pdi - mdi

def tek(d):
    """Bir coinin saatlik verisinden (tam saat ızgarası) tüm zaman-serisi özellikleri."""
    c, h, l, o, qv, n, tb = [d[k].astype("float64") for k in ["c", "h", "l", "o", "qv", "n", "tbq"]]
    F = pd.DataFrame(index=d.index)
    a = atr(h, l, c); F["atrp"] = a / c
    e20, e50, e200 = ema(c, 20), ema(c, 50), ema(c, 200)
    F["d_e20"] = (c - e20) / a; F["d_e50"] = (c - e50) / a; F["d_e200"] = (c - e200) / a
    F["e20_e50"] = (e20 - e50) / a; F["e20_egim"] = (e20 - e20.shift(4)) / a
    F["rsi1"] = rsi(c); F["adx1"], F["di1"] = adx(h, l, c)
    for k in [1, 4, 24, 72, 168]: F[f"r{k}"] = np.log(c / c.shift(k))
    F["r720"] = np.log(c / c.shift(720))
    m168 = qv.rolling(168, min_periods=100).mean()
    F["qv24"] = qv.rolling(24).sum(); F["lq"] = np.log1p(F["qv24"])
    F["vz1"] = qv / m168; F["vz4"] = qv.rolling(4).sum() / (4 * m168)
    F["vz24"] = F["qv24"] / (24 * qv.rolling(720, min_periods=300).mean())
    F["tbr4"] = tb.rolling(4).sum() / qv.rolling(4).sum(); F["tbr24"] = tb.rolling(24).sum() / qv.rolling(24).sum()
    F["tbr_fark"] = F["tbr4"] - tb.rolling(168).sum() / qv.rolling(168).sum()
    F["nz4"] = n.rolling(4).sum() / (4 * n.rolling(168, min_periods=100).mean())
    F["islem_boy"] = np.log((qv.rolling(24).sum() / n.rolling(24).sum()) / (qv.rolling(168).sum() / n.rolling(168).sum()))
    sd = c.rolling(20).std(); bbw = 4 * sd / c.rolling(20).mean(); F["bbw"] = bbw
    F["bbw_pct"] = bbw.rolling(168, min_periods=100).rank(pct=True)
    F["d_hi168"] = (c - h.rolling(168).max()) / a; F["d_lo168"] = (c - l.rolling(168).min()) / a
    F["d_hi720"] = np.log(c / h.rolling(720, min_periods=300).max())
    F["yeni_tepe24"] = (h.rolling(24).max() >= h.rolling(168).max()).astype(float)
    r1 = np.log(c / c.shift()); F["rv24"] = r1.rolling(24).std(); F["rv_oran"] = F["rv24"] / r1.rolling(168).std()
    h4, l4 = h.rolling(4).max(), l.rolling(4).min(); F["ust_fitil4"] = (h4 - c) / (h4 - l4).replace(0, np.nan)
    # 4 saatlik çubuklar (UTC 00,04,..), mum t+3 kapanışında tam kapanmış olur → 1h ızgarasına başlangıç+3s'e yerleştir
    g = d.resample("4h", label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    c4, h4b, l4b = [g[k].astype("float64") for k in ["c", "h", "l"]]; a4 = atr(h4b, l4b, c4)
    G = pd.DataFrame(index=g.index + pd.Timedelta(hours=3))
    G["atr4"] = a4.values
    G["e4"] = ((ema(c4, 20) - ema(c4, 50)) / a4).values; G["d4_e20"] = ((c4 - ema(c4, 20)) / a4).values; G["d4_e50"] = ((c4 - ema(c4, 50)) / a4).values
    ad4, di4 = adx(h4b, l4b, c4); G["adx4"] = ad4.values; G["di4"] = di4.values; G["rsi4"] = rsi(c4).values
    F = F.join(G, how="left"); F[G.columns] = F[G.columns].ffill(limit=3)
    F["yas"] = np.arange(len(F)); F["c"] = c; F["atr"] = a
    # olay bazlı etiket: giriş o[t+1], stop −k×ATR (1h ya da 4h tabanlı), hedef +hR, en fazla 'sure' saat
    MALIYET, STOP_ATR, HEDEF_R, SURE = ETIKET["maliyet"], ETIKET["stop_atr"], ETIKET["hedef_r"], ETIKET["sure"]
    oo, hh, ll, cc = o.values, h.values, l.values, c.values
    aa = (F["atr4"].values if ETIKET["atr_tabani"] == "4h" else a.values); N = len(cc)
    idx = np.arange(N); ok = idx + SURE < N
    giris = np.full(N, np.nan); giris[:-1] = oo[1:]
    R = np.full(N, np.nan); ex8 = np.full(N, np.nan)
    j = np.where(ok)[0]
    if len(j):
        H = np.stack([hh[j + k] for k in range(1, SURE + 1)], 1); L = np.stack([ll[j + k] for k in range(1, SURE + 1)], 1)
        e = giris[j]; risk = STOP_ATR * aa[j]; st = e - risk; tp = e + HEDEF_R * risk
        vs = L <= st[:, None]; vt = H >= tp[:, None]
        fs = np.where(vs.any(1), vs.argmax(1), 999); ft = np.where(vt.any(1), vt.argmax(1), 999)
        son = cc[j + SURE]
        r = np.where((fs < 999) & (fs <= ft), -1.0, np.where(ft < 999, HEDEF_R, (son - e) / risk))
        R[j] = r - MALIYET * e / risk
        ex8[j] = np.log(cc[j + 8] / e)
    F["risk_pct"] = STOP_ATR * aa / c.values
    F["R"] = R; F["g8"] = ex8
    return F

def tablo(P, min_risk=0.0):
    """Tüm coinler → karar anı satırları (uygunluk filtresi + kesitsel + piyasa özellikleri)."""
    tum = pd.date_range(min(d.index.min() for d in P.values()), max(d.index.max() for d in P.values()), freq="h")
    parcalar = []
    btc = tek(P["BTC"].reindex(tum))
    for s, d in P.items():
        try: F = tek(d.reindex(tum))
        except Exception as e: print("özellik hatası", s, e); continue
        F = F[F.index.hour.isin(ETIKET["karar_saat"])]
        F = F[(F.qv24 >= 2e6) & (F.yas >= 720) & F.c.notna() & (F.risk_pct >= min_risk)]
        if re.fullmatch(r"[A-Z]{3,6}B", s) and s not in BEYAZ_B: F = F[F.c <= 5]
        if not len(F): continue
        F = F.assign(coin=s); parcalar.append(F)
    T = pd.concat(parcalar); T.index.name = "t"; T = T.reset_index()
    B = btc.loc[btc.index.hour.isin(ETIKET["karar_saat"]), ["r4", "r24", "r72", "r168", "d4_e50", "atrp", "rsi4", "e4"]].add_prefix("btc_")
    T = T.merge(B, left_on="t", right_index=True, how="left")
    for k in ["r24", "r72", "r168"]: T[f"rs{k[1:]}"] = T[k] - T[f"btc_{k}"]
    g = T.groupby("t")
    T["genislik_e50"] = g["d_e50"].transform(lambda x: (x > 0).mean()); T["piyasa_r24"] = g["r24"].transform("median")
    T["evren_n"] = g["coin"].transform("size")
    for k in ["r24", "r168", "rs168", "vz24", "tbr24", "d_e20", "adx4", "lq", "rsi1", "bbw_pct"]:
        T[f"k_{k}"] = g[k].rank(pct=True)
    T["saat_tr"] = (T["t"].dt.hour + 1 + 3) % 24          # karar = mum kapanışı (t+1s), TR = UTC+3
    T["gun"] = T["t"].dt.dayofweek
    T["ex8"] = T["g8"] - g["g8"].transform("median")
    T["ay"] = T["t"].dt.strftime("%Y-%m")
    return T

OZELLIKLER = ["atrp", "d_e20", "d_e50", "d_e200", "e20_e50", "e20_egim", "rsi1", "adx1", "di1", "r1", "r4", "r24", "r72", "r168", "r720", "lq",
              "vz1", "vz4", "vz24", "tbr4", "tbr24", "tbr_fark", "nz4", "islem_boy", "bbw", "bbw_pct", "d_hi168", "d_lo168", "d_hi720", "yeni_tepe24",
              "rv24", "rv_oran", "ust_fitil4", "e4", "d4_e20", "d4_e50", "adx4", "di4", "rsi4", "rs24", "rs72", "rs168",
              "btc_r4", "btc_r24", "btc_r72", "btc_r168", "btc_d4_e50", "btc_atrp", "btc_rsi4", "btc_e4", "genislik_e50", "piyasa_r24", "evren_n",
              "k_r24", "k_r168", "k_rs168", "k_vz24", "k_tbr24", "k_d_e20", "k_adx4", "k_lq", "k_rsi1", "k_bbw_pct", "saat_tr", "gun"]
