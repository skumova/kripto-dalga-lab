"""
KRİPTO PUSULASI — Binance spot USDT pariteleri için Mini-Aladdin
================================================================

Al-sat sinyali üretmez; büyük paranın (BlackRock'ın spot Bitcoin/Ethereum ETF'leri dahil)
izini sürer, onun gibi düşünür ve portföyün riskini ölçer. Spot, kaldıraçsız, yalnız alım.

  1) İZ        BlackRock IBIT (Bitcoin ETF) ve ETHA (Ethereum ETF) para akışı (CMF20, hacim),
               USDT dominansı (stablecoin'e kaçış), BTC dominansı (altcoin sezonu mu?).
  2) DÜŞÜNCE   Rejim → faktörler (momentum, BTC'ye göre güç, trend kalitesi, düşük oynaklık,
               likidite) → çekirdek (BTC+ETH) + uydu (altcoin) model portföy. Rejim kötüleştikçe
               uydu payı küçülür; RİSK-OFF'ta yalnız çekirdek.
  3) RİSK      Portföyün: risk katkısı, 1 aylık %95 VaR/CVaR, BTC betası, etkin bahis sayısı,
               korelasyon çiftleri, en kötü düşüş.
  4) SENARYO   BTC −%30, ayı piyasası BTC −%50, ETH −%40, ETF çıkışı (IBIT −%20),
               stablecoin'e kaçış (USDT.D +%20) ve geçmişin en kötü 20 günü.
  5) EKSTRA    Aylık katkının rejime göre dağıtımı, uyarılar, model karnesi, faktör kanıtı.

Veri: data-api.binance.vision (spot), TradingView/tvDatafeed (IBIT, ETHA, CRYPTOCAP:USDT.D, BTC.D).
Çıktılar: pusula.md (mail), sonuc/pusula/panel.json (panel), sonuc/pusula/*.csv (geçmiş).

Kullanım:
  python kripto_pusula.py --selftest
  python kripto_pusula.py --gunluk
  python kripto_pusula.py --haftalik
  python kripto_pusula.py --haftalik --portfoy "BTC:0.01,ETH:0.2,SOL:3"
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import warnings
from datetime import datetime, timezone

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

KLASOR = os.path.join("sonuc", "pusula")
PANEL = os.path.join(KLASOR, "panel.json")
MODEL_GECMIS = os.path.join(KLASOR, "model_gecmisi.csv")
PLAN = "kripto_plani.json"
API = "https://data-api.binance.vision/api/v3"

GUN = 365                      # kripto 7/24: yıllıklaştırma 365 gün
MIN_HACIM_M = 10.0             # 30g medyan günlük hacim ≥ 10M USDT
EVREN_N = 120                  # en likit 120 parite
UYDU_N = 8
MAKS_UYDU = 0.10
CEKIRDEK = {"BTC": 0.6, "ETH": 0.4}       # çekirdek içi oran (BlackRock: IBIT ≫ ETHA)
REJIM_CEKIRDEK = {"RİSK-ON": 0.5, "NÖTR": 0.7, "RİSK-OFF": 1.0}
REJIM_YATIRIM = {"RİSK-ON": 1.0, "NÖTR": 0.6, "RİSK-OFF": 0.25}
VARSAYILAN_KATKI_USDT = 250.0

FAKTORLER = ["momentum", "btc_guc", "trend", "dusuk_oynaklik", "likidite"]
FAKTOR_AD = {"momentum": "Momentum (90g)", "btc_guc": "BTC'ye göre güç (30g)", "trend": "Trend kalitesi",
             "dusuk_oynaklik": "Düşük oynaklık", "likidite": "Likidite"}
REJIM_FAKTOR_W = {
    "RİSK-ON":  {"momentum": .30, "btc_guc": .30, "trend": .20, "dusuk_oynaklik": .05, "likidite": .15},
    "NÖTR":     {"momentum": .20, "btc_guc": .25, "trend": .25, "dusuk_oynaklik": .10, "likidite": .20},
    "RİSK-OFF": {"momentum": .10, "btc_guc": .20, "trend": .25, "dusuk_oynaklik": .20, "likidite": .25},
}
DIS = {"ibit": ("IBIT", "NASDAQ"), "etha": ("ETHA", "NASDAQ"),
       "usdt_d": ("USDT.D", "CRYPTOCAP"), "btc_d": ("BTC.D", "CRYPTOCAP")}
SENARYOLAR = [("BTC −%30 (sert düzeltme)", "BTC", -0.30), ("Ayı piyasası: BTC −%50", "BTC", -0.50),
              ("ETH −%40", "ETH", -0.40), ("ETF çıkışı: IBIT −%20", "ibit", -0.20),
              ("Stablecoin'e kaçış: USDT.D +%20", "usdt_d", 0.20)]
STABIL = {"USDC", "FDUSD", "TUSD", "BUSD", "DAI", "USDP", "USDS", "PYUSD", "USD1", "EUR", "EURI", "AEUR",
          "TRY", "BRL", "GBP", "PAXG", "XUSD", "USDE", "BFUSD", "RLUSD", "U", "WBTC", "WBETH", "BNSOL"}


# ============================================================ yardımcılar
def _f(x, d=1):
    try:
        if x is None or (isinstance(x, float) and np.isnan(x)):
            return "–"
        return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    except Exception:  # noqa: BLE001
        return str(x)


def _z(s):
    s = pd.to_numeric(s, errors="coerce")
    s = s.clip(s.quantile(0.02), s.quantile(0.98))
    sd = s.std()
    return (s - s.mean()) / sd if sd and sd > 0 else s * 0


def _csv_oku(yol):
    try:
        return pd.read_csv(yol, dtype={"tarih": str})
    except Exception:  # noqa: BLE001
        return pd.DataFrame()


def sma(s, n):
    return s.rolling(n, min_periods=n).mean()


def cmf(df, n=20):
    rng = (df["high"] - df["low"]).replace(0, np.nan)
    clv = (((df["close"] - df["low"]) - (df["high"] - df["close"])) / rng).fillna(0)
    return (clv * df["volume"]).rolling(n).sum() / df["volume"].rolling(n).sum().replace(0, np.nan)


def _bugun():
    return datetime.now(timezone.utc).date()


# ============================================================ VERİ
def _get(yol, params=None, deneme=4):
    import requests  # noqa: PLC0415
    for i in range(deneme):
        try:
            r = requests.get(f"{API}/{yol}", params=params, timeout=30)
            if r.status_code == 200:
                return r.json()
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1.5 * (i + 1))
    return None


def evren():
    """Binance spot USDT pariteleri: stablecoin ve kaldıraçlı token hariç, hacme göre ilk N."""
    t = _get("ticker/24hr") or []
    sat = []
    for x in t:
        s = x.get("symbol", "")
        if not s.endswith("USDT"):
            continue
        baz = s[:-4]
        if baz in STABIL or baz.endswith(("UP", "DOWN", "BULL", "BEAR")) or not baz:
            continue
        try:
            qv = float(x.get("quoteVolume", 0))
        except ValueError:
            continue
        if qv > 0 and float(x.get("count", 1)) > 0:
            sat.append((baz, qv))
    sat.sort(key=lambda z: -z[1])
    return [b for b, _ in sat[: EVREN_N * 2]]


def kline(baz, limit=1000):
    k = _get("klines", {"symbol": f"{baz}USDT", "interval": "1d", "limit": limit})
    if not k:
        return None
    d = pd.DataFrame(k, columns=["t", "open", "high", "low", "close", "volume", "ct", "qv", "n", "tb", "tq", "x"])
    d.index = pd.to_datetime(d["t"], unit="ms").dt.normalize()
    d = d[["open", "high", "low", "close", "volume", "qv"]].astype(float)
    return d.iloc[:-1] if len(d) and d.index[-1] >= pd.Timestamp(_bugun()) else d   # açık günü at


def coinler_indir(semboller):
    veri = {}
    for i, b in enumerate(semboller, 1):
        if i % 40 == 0:
            print(f"  {i}/{len(semboller)}")
        d = kline(b)
        if d is not None and len(d) >= 120:
            veri[b] = d
    return veri


def dis_indir():
    """IBIT, ETHA, USDT.D, BTC.D — tvDatafeed. Alınamayan atlanır."""
    out = {}
    try:
        from tvDatafeed import Interval, TvDatafeed  # noqa: PLC0415
        tv = TvDatafeed()
    except Exception as ex:  # noqa: BLE001
        print(f"  tvDatafeed yok: {ex}")
        return out
    for ad, (s, b) in DIS.items():
        for _ in range(3):
            try:
                d = tv.get_hist(s, exchange=b, interval=Interval.in_daily, n_bars=800)
                if d is not None and len(d):
                    d = d.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]]
                    d.index = pd.to_datetime(d.index).normalize()
                    out[ad] = d[~d.index.duplicated(keep="last")]
                    break
            except Exception:  # noqa: BLE001
                pass
        if ad not in out:
            print(f"  {s} alınamadı")
    return out


# ============================================================ 1) REJİM + İZ
def rejim_tablosu(btc, dis):
    idx = btc.index
    c = btc["close"]
    r = pd.DataFrame(index=idx)
    r["btc"] = c
    ma50 = sma(c, 50)
    r["s_trend"] = np.where((c > ma50) & (ma50.diff(10) > 0), 1, np.where((c < ma50) & (ma50.diff(10) < 0), -1, 0))
    if "ibit" in dis:
        ic = cmf(dis["ibit"], 20).reindex(idx).ffill()
        r["ibit_cmf"] = ic
        r["s_etf"] = np.where(ic > 0.05, 1, np.where(ic < -0.05, -1, 0))
    else:
        r["ibit_cmf"] = np.nan
        r["s_etf"] = 0
    if "usdt_d" in dis:
        u = dis["usdt_d"]["close"].reindex(idx).ffill()
        u20 = u.pct_change(20)
        r["usdt_d_20g"] = u20
        r["s_stabil"] = np.where(u20 < -0.03, 1, np.where(u20 > 0.03, -1, 0))   # stablecoin payı düşüyorsa risk iştahı
    else:
        r["usdt_d_20g"] = np.nan
        r["s_stabil"] = 0
    vol = np.log(c).diff().rolling(20).std()
    z = (vol - vol.rolling(365, min_periods=120).mean()) / vol.rolling(365, min_periods=120).std()
    r["vol_z"] = z
    r["s_vol"] = np.where(z > 1.5, -1, np.where(z < 0, 1, 0))
    r["skor"] = r[["s_trend", "s_etf", "s_stabil", "s_vol"]].sum(axis=1)
    r["rejim"] = np.select([r["skor"] >= 2, r["skor"] <= -2], ["RİSK-ON", "RİSK-OFF"], "NÖTR")
    return r


def rejim_dogrula(r, ufuk=20):
    fwd = r["btc"].shift(-ufuk) / r["btc"] - 1
    d = pd.DataFrame({"rejim": r["rejim"], "fwd": fwd}).dropna().iloc[::ufuk]
    return d.groupby("rejim")["fwd"].agg(ornek="count", ort="mean", pozitif=lambda x: (x > 0).mean())


def iz_analizi(dis, veri):
    out = {}
    for ad in ("ibit", "etha"):
        if ad in dis:
            d = dis[ad]
            c = d["close"]
            dv = c * d["volume"]
            out[ad] = {"cmf20": round(float(cmf(d, 20).iloc[-1]), 3),
                       "getiri_20g_%": round(float((c.iloc[-1] / c.iloc[-21] - 1) * 100), 1),
                       "hacim_z": round(float((dv.tail(5).mean() - dv.tail(120).mean()) / dv.tail(120).std()), 2)}
    for ad in ("usdt_d", "btc_d"):
        if ad in dis:
            c = dis[ad]["close"]
            out[ad] = {"son": round(float(c.iloc[-1]), 2),
                       "degisim_20g_%": round(float((c.iloc[-1] / c.iloc[-21] - 1) * 100), 1)}
    # altcoin sezonu: son 30 günde BTC'yi geçen likit alt oranı
    if "BTC" in veri:
        b30 = veri["BTC"]["close"].iloc[-1] / veri["BTC"]["close"].iloc[-31] - 1
        alts = [d["close"].iloc[-1] / d["close"].iloc[-31] - 1 for s, d in veri.items()
                if s not in ("BTC", "ETH") and len(d) > 31]
        if alts:
            out["altcoin_sezonu_%"] = round(float(np.mean(np.array(alts) > b30) * 100), 0)
    return out


# ============================================================ 2) DÜŞÜNCE
def faktor_tablosu(veri):
    btc = veri["BTC"]["close"]
    sat = []
    for s, d in veri.items():
        c = d["close"]
        r = np.log(c).diff()
        b = btc.reindex(c.index).ffill()
        ma50, ma200 = sma(c, 50), sma(c, 200)
        trend = (float(c.iloc[-1] > ma50.iloc[-1]) + float(c.iloc[-1] > ma200.iloc[-1] if pd.notna(ma200.iloc[-1]) else 0.5)
                 + float(ma50.iloc[-1] > ma50.iloc[-11]))
        sat.append({"coin": s,
                    "momentum": c.iloc[-8] / c.iloc[-min(len(c), 91)] - 1 if len(c) > 60 else np.nan,
                    "btc_guc": (c.iloc[-1] / c.iloc[-31]) / (b.iloc[-1] / b.iloc[-31]) - 1 if len(c) > 31 else np.nan,
                    "trend_ham": trend,
                    "oynaklik": float(r.tail(90).std() * np.sqrt(GUN)),
                    "hacim30": float(d["qv"].tail(30).median())})
    t = pd.DataFrame(sat).set_index("coin")
    t["momentum_z"] = _z(t["momentum"]).fillna(0)
    t["btc_guc_z"] = _z(t["btc_guc"]).fillna(0)
    t["trend_z"] = _z(t["trend_ham"]).fillna(0)
    t["dusuk_oynaklik_z"] = _z(-t["oynaklik"]).fillna(0)
    t["likidite_z"] = _z(np.log(t["hacim30"].clip(lower=1))).fillna(0)
    return t


def bilesik(t, rejim):
    w = REJIM_FAKTOR_W.get(rejim, REJIM_FAKTOR_W["NÖTR"])
    return sum(w[f] * t[f + "_z"] for f in FAKTORLER)


def model_portfoy(t, rejim):
    cek = REJIM_CEKIRDEK.get(rejim, 0.7)
    sat = [{"coin": c, "rol": "çekirdek", "agirlik": cek * w} for c, w in CEKIRDEK.items() if c in t.index]
    uydu_pay = 1 - cek
    if uydu_pay > 0:
        u = t[(t["hacim30"] >= MIN_HACIM_M * 1e6) & ~t.index.isin(list(CEKIRDEK)) & t["oynaklik"].notna()].copy()
        u["skor"] = bilesik(u, rejim)
        u = u[u["trend_ham"] >= 2].sort_values("skor", ascending=False).head(UYDU_N)   # yalnız yükselen trenddekiler
        if len(u):
            iw = 1 / u["oynaklik"].clip(lower=0.3)
            iw = iw / iw.sum() * uydu_pay
            for _ in range(20):
                fazla = (iw - MAKS_UYDU).clip(lower=0).sum()
                iw = iw.clip(upper=MAKS_UYDU)
                serbest = iw < MAKS_UYDU - 1e-12
                if fazla <= 1e-12 or not serbest.any():
                    break
                iw[serbest] += fazla * iw[serbest] / iw[serbest].sum()
            for c, w in iw.items():
                sat.append({"coin": c, "rol": "uydu", "agirlik": float(w)})
    m = pd.DataFrame(sat).set_index("coin")
    m["agirlik"] = m["agirlik"] / m["agirlik"].sum()   # uydu tavanla kısıldıysa kalan çekirdeğe
    m = m.join(t[["momentum", "btc_guc", "oynaklik", "hacim30"]])
    m["skor"] = bilesik(t.loc[m.index], rejim)
    return m.sort_values("agirlik", ascending=False)


def faktor_kaniti(veri, ufuk=20, isinma=200, min_kesit=25):
    """Geçmişte faktörlerin 20g ileri getiriyle (BTC'ye göre) kesitsel IC'si, örtüşmesiz.
    Not: evren bugün listelenen coinler → hayatta-kalan yanlılığı içerir; raporda belirtilir."""
    kap = pd.DataFrame({s: d["close"] for s, d in veri.items()})
    if kap.shape[1] < min_kesit or len(kap) < isinma + ufuk + 20:
        return None
    btc = kap["BTC"]
    lr = np.log(kap).diff()
    fak = {"momentum": kap.shift(7) / kap.shift(90) - 1,
           "btc_guc": (kap / kap.shift(30)).div(btc / btc.shift(30), axis=0) - 1,
           "dusuk_oynaklik": -lr.rolling(90, min_periods=60).std()}
    fwd = (kap.shift(-ufuk) / kap - 1).sub(btc.shift(-ufuk) / btc - 1, axis=0)
    hacim = pd.DataFrame({s: d["qv"] for s, d in veri.items()}).rolling(30).median()
    likit = hacim.rank(axis=1, pct=True) >= 0.4
    sonuc = {k: [] for k in fak}
    for t in kap.index[isinma::ufuk]:
        m = likit.loc[t] & fwd.loc[t].notna()
        if m.sum() < min_kesit:
            continue
        f = fwd.loc[t][m].rank()
        for ad, x in fak.items():
            xx = x.loc[t][m]
            if xx.notna().sum() >= min_kesit:
                sonuc[ad].append(xx.rank().corr(f))
    out = {}
    for ad, ic in sonuc.items():
        ic = np.array([v for v in ic if pd.notna(v)])
        if len(ic) >= 8:
            out[ad] = {"donem": len(ic), "ic_ort": round(float(ic.mean()), 3),
                       "t": round(float(ic.mean() / (ic.std(ddof=1) / np.sqrt(len(ic)))), 2),
                       "pozitif_%": round(float((ic > 0).mean() * 100), 0)}
    return out


# ============================================================ 3) RİSK + 4) SENARYO
def getiri_matrisi(veri, coinler, gun=500):
    kap = pd.DataFrame({s: veri[s]["close"] for s in coinler if s in veri}).tail(gun + 1)
    return np.log(kap.ffill(limit=3)).diff().dropna(how="all").fillna(0)


def risk_analizi(agirlik, deger, veri):
    R = getiri_matrisi(veri, list(agirlik.index))
    w = agirlik.reindex(R.columns).fillna(0).values
    S = R.cov().values
    S = 0.8 * S + 0.2 * np.diag(np.diag(S))
    v = float(w @ S @ w)
    rc = w * (S @ w) / v if v > 0 else w * 0
    rp = R.values @ w
    r30 = pd.Series(rp).rolling(30).sum().dropna()
    var95 = -np.quantile(r30, 0.05) if len(r30) > 30 else np.nan
    cvar = -r30[r30 <= np.quantile(r30, 0.05)].mean() if len(r30) > 30 else np.nan
    br = np.log(veri["BTC"]["close"]).diff().reindex(R.index).fillna(0)
    beta = float(np.cov(rp, br)[0, 1] / br.var()) if br.var() > 0 else np.nan
    yol = np.exp(np.cumsum(rp))
    mdd = float((yol / np.maximum.accumulate(yol) - 1).min())
    C = R.corr()
    ciftler = [(a, b, round(float(C.loc[a, b]), 2)) for i, a in enumerate(C.columns)
               for b in C.columns[i + 1:] if C.loc[a, b] >= 0.85]
    tablo = sorted([{"coin": c, "agirlik_%": round(w[i] * 100, 1), "risk_katki_%": round(rc[i] * 100, 1),
                     "oynaklik_%": round(float(R[c].std() * np.sqrt(GUN) * 100), 1)}
                    for i, c in enumerate(R.columns)], key=lambda r: -r["risk_katki_%"])
    return {"vol_yil_%": round(np.sqrt(v * GUN) * 100, 1), "var95_1ay_%": round(var95 * 100, 1),
            "cvar95_1ay_%": round(cvar * 100, 1), "var95_1ay_usdt": round(var95 * deger, 2),
            "beta_btc": round(beta, 2), "en_kotu_dusus_%": round(mdd * 100, 1),
            "etkin_bahis": round(float(1 / np.sum(rc ** 2)), 1) if np.sum(rc ** 2) > 0 else None,
            "coin_sayisi": len(R.columns), "korelasyon_ciftleri": ciftler, "tablo": tablo}


def senaryo_analizi(agirlik, deger, veri, dis):
    R = getiri_matrisi(veri, list(agirlik.index))
    w = agirlik.reindex(R.columns).fillna(0)
    surucu = {"BTC": veri.get("BTC"), "ETH": veri.get("ETH"), **dis}
    out = []
    for ad, s, sok in SENARYOLAR:
        d = surucu.get(s)
        if d is None:
            continue
        f = np.log(d["close"]).diff().reindex(R.index)
        ok = f.notna()
        if ok.sum() < 60 or f[ok].var() <= 0:
            continue
        betalar = R[ok].apply(lambda col, f=f[ok]: np.cov(col, f)[0, 1] / f.var())
        etki = betalar * np.log1p(sok)
        p = float(np.expm1((w * etki).sum()))
        en = etki.idxmin()
        out.append({"senaryo": ad, "portfoy_%": round(p * 100, 1), "usdt": round(p * deger, 2),
                    "en_cok_etkilenen": f"{en} %{_f(np.expm1(etki[en]) * 100)}"})
    b = veri["BTC"]["close"].reindex(R.index).ffill()
    b20 = (b / b.shift(20) - 1).dropna()
    if len(b20):
        bit = b20.idxmin()
        i1 = R.index.get_loc(bit)
        p = float(np.expm1((R.iloc[i1 - 19: i1 + 1] * w).sum(axis=1).sum()))
        out.append({"senaryo": f"Tarihsel en kötü 20 gün ({(bit - pd.Timedelta(days=20)).date()} → {bit.date()}, "
                               f"BTC %{_f(b20.min() * 100)})", "portfoy_%": round(p * 100, 1),
                    "usdt": round(p * deger, 2), "en_cok_etkilenen": ""})
    return out


# ============================================================ 5) EKSTRA
def portfoy_oku(elle=None):
    if elle:
        p = {}
        for parca in str(elle).replace(";", ",").split(","):
            if ":" in parca:
                c, a = parca.split(":", 1)
                p[c.strip().upper()] = p.get(c.strip().upper(), 0) + float(a)
        return {c: a for c, a in p.items() if a > 0}, "elle"
    try:
        with open(PLAN, encoding="utf-8") as f:
            plan = json.load(f)
        p = {}
        for i in plan.get("islemler", []):
            sgn = -1 if str(i.get("tip", "alis")).lower().startswith("sat") else 1
            p[i["coin"].upper()] = p.get(i["coin"].upper(), 0) + sgn * float(i["adet"])
        p = {c: a for c, a in p.items() if a > 0}
        if p:
            return p, "plan"
    except Exception:  # noqa: BLE001
        pass
    return {}, None


def katki_dagit(mevcut, hedef_w, katki, rejim, fiyat):
    yatir = katki * REJIM_YATIRIM.get(rejim, 0.6)
    toplam = sum(mevcut.values()) + yatir
    eksik = {c: max(hedef_w[c] * toplam - mevcut.get(c, 0), 0) for c in hedef_w}
    te = sum(eksik.values())
    dag = {c: (yatir * e / te if te > 0 else yatir * hedef_w[c]) for c, e in eksik.items()}
    liste = [{"coin": c, "tutar_usdt": round(v, 2), "fiyat": fiyat.get(c),
              "adet": round(v / fiyat[c], 6) if fiyat.get(c) else None}
             for c, v in sorted(dag.items(), key=lambda x: -x[1]) if v >= 5]
    return {"yatirilacak_usdt": round(yatir, 2), "nakit_bekleyen_usdt": round(katki - yatir, 2), "liste": liste}


def uyarilar(risk, senaryo, rejim, iz):
    u = []
    for r in risk["tablo"]:
        if r["coin"] not in CEKIRDEK and r["agirlik_%"] > 15:
            u.append(f"🔴 {r['coin']} tek başına portföyün %{_f(r['agirlik_%'])} kadarı — altcoin için yüksek (sınır %15).")
        if r["risk_katki_%"] > 1.6 * r["agirlik_%"] and r["risk_katki_%"] > 15:
            u.append(f"🟠 {r['coin']}: ağırlık %{_f(r['agirlik_%'])}, ama risk payı %{_f(r['risk_katki_%'])}.")
    if risk["etkin_bahis"] is not None and risk["etkin_bahis"] < 3 and risk["coin_sayisi"] >= 5:
        u.append(f"🟠 {risk['coin_sayisi']} coin var ama etkin bahis sayısı {_f(risk['etkin_bahis'])} — "
                 "hepsi BTC ile birlikte hareket ediyor.")
    for a, b, c in risk["korelasyon_ciftleri"][:3]:
        u.append(f"🟡 {a} ile {b} korelasyonu {_f(c, 2)} — neredeyse aynı bahis.")
    kotu = min(senaryo, key=lambda x: x["portfoy_%"]) if senaryo else None
    if kotu and kotu["portfoy_%"] < -40:
        u.append(f"🔴 En kötü senaryoda ({kotu['senaryo']}) kayıp %{_f(-kotu['portfoy_%'])}.")
    if rejim == "RİSK-OFF":
        u.append("🔴 Rejim RİSK-OFF: model yalnız BTC/ETH; bu ayın katkısının %25'i piyasaya, kalanı USDT'de bekler.")
    if iz.get("ibit", {}).get("cmf20", 0) < -0.1:
        u.append("🟠 BlackRock IBIT'ten para çıkışı belirgin (CMF20 < −0,10).")
    return u


def model_karne(model, bugun, veri, ufuk=20):
    g = _csv_oku(MODEL_GECMIS)
    if len(model):
        if len(g):
            g = g[g["tarih"] != str(bugun)]
        y = model[["agirlik"]].reset_index()
        y.columns = ["coin", "agirlik"]
        y["fiyat"] = [float(veri[c]["close"].iloc[-1]) if c in veri else np.nan for c in y["coin"]]
        g = pd.concat([g, y.assign(tarih=str(bugun))[["tarih", "coin", "agirlik", "fiyat"]]])
        g.to_csv(MODEL_GECMIS, index=False)
    sonuc = []
    for t, grp in (g.groupby("tarih") if len(g) else []):
        if (pd.Timestamp(bugun) - pd.Timestamp(t)).days < ufuk:
            continue
        r = sum(x["agirlik"] * (veri[x["coin"]]["close"].iloc[-1] / x["fiyat"] - 1)
                for _, x in grp.iterrows() if x["coin"] in veri and x["fiyat"] > 0)
        b = veri["BTC"]["close"]
        b0 = b[b.index <= pd.Timestamp(t)]
        br = b.iloc[-1] / b0.iloc[-1] - 1 if len(b0) else np.nan
        sonuc.append({"tarih": t, "model_%": round(r * 100, 1), "btc_%": round(br * 100, 1),
                      "fark_%": round((r - br) * 100, 1)})
    return sonuc


# ============================================================ ÇALIŞTIR
def calistir(haftalik=False, rapor_yolu="pusula.md", elle=None):
    os.makedirs(KLASOR, exist_ok=True)
    bugun = _bugun()
    print("Evren…")
    ev = evren()
    portfoy, kaynak = portfoy_oku(elle)
    secim = list(dict.fromkeys(["BTC", "ETH", *ev, *portfoy]))
    print(f"Coinler ({len(secim)})…")
    veri = coinler_indir(secim)
    if "BTC" not in veri:
        raise RuntimeError("BTC verisi alınamadı")
    # likidite: 30g medyan hacme göre en likit EVREN_N (çekirdek + portföy her zaman dahil)
    h = pd.Series({s: d["qv"].tail(30).median() for s, d in veri.items()})
    tut = set(h.sort_values(ascending=False).head(EVREN_N).index) | {"BTC", "ETH"} | set(portfoy)
    veri = {s: d for s, d in veri.items() if s in tut}
    print("Dış veriler (IBIT, ETHA, USDT.D, BTC.D)…")
    dis = dis_indir()

    rj = rejim_tablosu(veri["BTC"], dis)
    son = rj.iloc[-1]
    rejim = str(son["rejim"])
    iz = iz_analizi(dis, veri)
    ft = faktor_tablosu(veri)
    model = model_portfoy(ft, rejim)

    fiyat = {c: float(d["close"].iloc[-1]) for c, d in veri.items()}
    if portfoy:
        deger = {c: a * fiyat[c] for c, a in portfoy.items() if c in fiyat}
        eksik = [c for c in portfoy if c not in fiyat]
        toplam = sum(deger.values())
        agirlik = pd.Series(deger) / toplam
        analiz_adi = "Senin portföyün"
    else:
        eksik, toplam = [], 1000.0
        agirlik = model["agirlik"]
        deger = {}
        analiz_adi = "Model portföy (portföyün henüz girilmedi — 1.000 USDT varsayımı)"
    risk = risk_analizi(agirlik, toplam, veri)
    senaryo = senaryo_analizi(agirlik, toplam, veri, dis)

    plan = {}
    try:
        with open(PLAN, encoding="utf-8") as f:
            plan = json.load(f)
    except Exception:  # noqa: BLE001
        pass
    katki_usdt = float(plan.get("aylik_katki_usdt", VARSAYILAN_KATKI_USDT))
    hedef = plan.get("hedef") or {}
    hw = {c.upper(): float(v) for c, v in hedef.items()} if hedef else model["agirlik"].to_dict()
    hs = sum(hw.values()) or 1
    hw = {c: v / hs for c, v in hw.items()}
    katki = katki_dagit(deger, hw, katki_usdt, rejim, fiyat)
    katki["hedef_kaynak"] = "senin hedef ağırlıkların" if hedef else "model portföy"
    katki["katki_varsayim"] = "aylik_katki_usdt" not in plan

    uy = uyarilar(risk, senaryo, rejim, iz)
    onceki = {}
    try:
        with open(PANEL, encoding="utf-8") as f:
            onceki = json.load(f)
    except Exception:  # noqa: BLE001
        pass
    kanit = faktor_kaniti(veri) if haftalik else onceki.get("faktor_kaniti")
    karne = model_karne(model, bugun, veri) if haftalik else onceki.get("model_karne", [])
    rd = rejim_dogrula(rj)

    panel = {
        "guncelleme": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "tarih": str(veri["BTC"].index[-1].date()),
        "rejim": {"ad": rejim, "skor": int(son["skor"]),
                  "bilesenler": {"BTC trendi": int(son["s_trend"]), "BlackRock IBIT akışı": int(son["s_etf"]),
                                 "Stablecoin payı (USDT.D)": int(son["s_stabil"]), "Oynaklık stresi": int(son["s_vol"])},
                  "gecmis": [{"tarih": str(i.date()), "btc": round(float(v), 2), "skor": int(s)}
                             for i, v, s in zip(rj.index[-365:], rj["btc"].tail(365), rj["skor"].tail(365))],
                  "dogrulama": [{"rejim": k, "ornek": int(v["ornek"]), "ort_%": round(float(v["ort"]) * 100, 1),
                                 "pozitif_%": round(float(v["pozitif"]) * 100, 0)} for k, v in rd.iterrows()]},
        "iz": iz,
        "faktor_agirlik": REJIM_FAKTOR_W[rejim],
        "cekirdek_payi_%": round(REJIM_CEKIRDEK[rejim] * 100),
        "model": [{"coin": c, "rol": r["rol"], "agirlik_%": round(r["agirlik"] * 100, 1),
                   "momentum_%": None if pd.isna(r["momentum"]) else round(float(r["momentum"]) * 100, 1),
                   "btc_guc_%": None if pd.isna(r["btc_guc"]) else round(float(r["btc_guc"]) * 100, 1),
                   "oynaklik_%": round(float(r["oynaklik"]) * 100, 1),
                   "hacim_m": round(float(r["hacim30"]) / 1e6, 1)} for c, r in model.iterrows()],
        "analiz_adi": analiz_adi, "portfoy_kaynak": kaynak, "portfoy_deger_usdt": round(toplam, 2),
        "eksik_veri": eksik, "risk": risk, "senaryo": senaryo, "katki": katki, "uyarilar": uy,
        "faktor_kaniti": kanit, "model_karne": karne,
    }
    with open(PANEL, "w", encoding="utf-8") as f:
        json.dump(panel, f, ensure_ascii=False, indent=1, default=lambda o: None)
    md = rapor_md(panel, haftalik)
    with open(rapor_yolu, "w", encoding="utf-8") as f:
        f.write(md)
    yol = os.environ.get("GITHUB_OUTPUT")
    if yol:
        with open(yol, "a", encoding="utf-8") as f:
            f.write(f"rejim={rejim}\nacil={'true' if (portfoy and any(x.startswith('🔴') for x in uy)) else 'false'}\n")
    print(md)
    return panel


# ============================================================ RAPOR
ACIK = {"RİSK-ON": "🟢 Büyük para kriptoda risk alıyor.", "NÖTR": "🟡 Büyük para kararsız.",
        "RİSK-OFF": "🔴 Büyük para kriptodan kaçıyor — USDT'de bekleme zamanı."}


def rapor_md(p, haftalik):
    r = p["rejim"]
    L = [f"# 🧭 Kripto Pusulası — {p['tarih']}", "",
         f"## 1 · Rejim: **{r['ad']}** ({r['skor']:+d}/4) — {ACIK[r['ad']]}",
         " · ".join(f"{k} {v:+d}" for k, v in r["bilesenler"].items()), ""]
    iz = p["iz"]
    L.append("## 2 · BlackRock'ın izi")
    for ad, isim in (("ibit", "IBIT (Bitcoin ETF)"), ("etha", "ETHA (Ethereum ETF)")):
        if ad in iz:
            x = iz[ad]
            L.append(f"- {isim}: para akışı CMF20 **{_f(x['cmf20'], 3)}**, 20g **%{_f(x['getiri_20g_%'])}**, hacim z **{_f(x['hacim_z'], 2)}**")
    if "usdt_d" in iz:
        L.append(f"- USDT dominansı %{_f(iz['usdt_d']['son'], 2)} (20g %{_f(iz['usdt_d']['degisim_20g_%'])}) — artış = stablecoin'e kaçış")
    if "btc_d" in iz:
        L.append(f"- BTC dominansı %{_f(iz['btc_d']['son'], 2)} (20g %{_f(iz['btc_d']['degisim_20g_%'])})")
    if "altcoin_sezonu_%" in iz:
        L.append(f"- Son 30 günde BTC'yi geçen likit altcoin oranı: **%{_f(iz['altcoin_sezonu_%'], 0)}**")
    L += ["", f"## 3 · Model portföy — çekirdek (BTC+ETH) %{p['cekirdek_payi_%']}, uydu %{100 - p['cekirdek_payi_%']}",
          "| Coin | Rol | Ağırlık | 90g mom. | BTC'ye göre 30g | Oynaklık | Hacim M$ |", "|---|---|---|---|---|---|---|"]
    for x in p["model"]:
        L.append(f"| **{x['coin']}** | {x['rol']} | %{_f(x['agirlik_%'])} | %{_f(x['momentum_%'])} | %{_f(x['btc_guc_%'])} | "
                 f"%{_f(x['oynaklik_%'])} | {_f(x['hacim_m'])} |")
    rk = p["risk"]
    L += ["", f"## 4 · Risk röntgeni — {p['analiz_adi']}",
          f"Değer **{_f(p['portfoy_deger_usdt'], 2)} USDT** · yıllık oynaklık **%{_f(rk['vol_yil_%'])}** · "
          f"1 aylık %95 VaR **%{_f(rk['var95_1ay_%'])}** (≈{_f(rk['var95_1ay_usdt'], 2)} USDT) · CVaR **%{_f(rk['cvar95_1ay_%'])}** · "
          f"BTC betası **{_f(rk['beta_btc'], 2)}** · en kötü düşüş **%{_f(-rk['en_kotu_dusus_%'])}** · etkin bahis **{_f(rk['etkin_bahis'])}** / {rk['coin_sayisi']}",
          "", "| Coin | Ağırlık | Risk katkısı | Oynaklık |", "|---|---|---|---|"]
    for x in rk["tablo"]:
        L.append(f"| {x['coin']} | %{_f(x['agirlik_%'])} | **%{_f(x['risk_katki_%'])}** | %{_f(x['oynaklik_%'])} |")
    L += ["", "## 5 · Kriz provası", "| Senaryo | Portföy | USDT | En çok etkilenen |", "|---|---|---|---|"]
    for s in p["senaryo"]:
        L.append(f"| {s['senaryo']} | **%{_f(s['portfoy_%'])}** | {_f(s['usdt'], 2)} | {s['en_cok_etkilenen']} |")
    k = p["katki"]
    L += ["", f"## 6 · Bu ayın katkısı — {_f(k['yatirilacak_usdt'], 2)} USDT piyasaya, {_f(k['nakit_bekleyen_usdt'], 2)} USDT bekler ({k['hedef_kaynak']})"]
    if k.get("katki_varsayim"):
        L.append(f"_Aylık kripto katkısı tanımlı değil; {_f(VARSAYILAN_KATKI_USDT, 0)} USDT varsayıldı (`kripto_plani.json` → `aylik_katki_usdt`)._")
    L += ["| Coin | USDT | Fiyat | ≈ Adet |", "|---|---|---|---|"]
    for x in k["liste"]:
        L.append(f"| {x['coin']} | {_f(x['tutar_usdt'], 2)} | {_f(x['fiyat'], 4)} | {_f(x['adet'], 6)} |")
    if p["uyarilar"]:
        L += ["", "## ⚠️ Uyarılar"] + [f"- {u}" for u in p["uyarilar"]]
    if haftalik:
        L += ["", "## 7 · Kanıt — faktörler kriptoda çalışıyor mu? (20g, BTC'ye göre fazla getiri)"]
        fk = p.get("faktor_kaniti")
        if fk:
            L += ["| Faktör | Dönem | Ort. IC | t | IC>0 |", "|---|---|---|---|---|"]
            for ad, x in fk.items():
                L.append(f"| {FAKTOR_AD.get(ad, ad)} | {x['donem']} | {_f(x['ic_ort'], 3)} | {_f(x['t'], 2)} | %{_f(x['pozitif_%'], 0)} |")
            L.append("_Evren bugün listelenen coinler: delist olanlar yok, sonuçlar biraz iyimser olabilir. |t| < 2 kanıt sayılmaz._")
        L += ["", "**Rejim geçmişte işe yaradı mı?** (BTC, sonraki 20 gün)", "| Rejim | Örnek | Ort. | Pozitif |", "|---|---|---|---|"]
        for x in p["rejim"]["dogrulama"]:
            L.append(f"| {x['rejim']} | {x['ornek']} | %{_f(x['ort_%'])} | %{_f(x['pozitif_%'], 0)} |")
        L += ["", "## 8 · Model karnesi (BTC'ye karşı)"]
        if p["model_karne"]:
            L += ["| Kayıt | Model | BTC | Fark |", "|---|---|---|---|"]
            for x in p["model_karne"][-8:]:
                L.append(f"| {x['tarih']} | %{_f(x['model_%'])} | %{_f(x['btc_%'])} | **%{_f(x['fark_%'])}** |")
        else:
            L.append("Henüz 20 günlük kayıt yok — her hafta kaydediliyor.")
    if p["portfoy_kaynak"] is None:
        L += ["", "💡 Gerçek kripto portföyün için `kripto_plani.json` → `islemler` alanına "
              "`{\"tarih\",\"coin\",\"adet\",\"fiyat\"}` gir ya da Actions'ta `portfoy` kutusuna `BTC:0.01,ETH:0.2` yaz."]
    L += ["", "_Spot, kaldıraçsız. Bilgi amaçlıdır, yatırım tavsiyesi değildir._"]
    return "\n".join(L)


# ============================================================ SELFTEST
def _sent(n, rng, drift=0.0005, vol=0.035, base=100.0, idx=None, hacim=2e7):
    c = base * np.exp(np.cumsum(rng.normal(drift, vol, n)))
    o = np.r_[base, c[:-1]]
    h = np.maximum(o, c) * (1 + abs(rng.normal(0, 0.01, n)))
    lo = np.minimum(o, c) * (1 - abs(rng.normal(0, 0.01, n)))
    v = rng.lognormal(np.log(hacim / base), 0.3, n)
    return pd.DataFrame({"open": o, "high": h, "low": lo, "close": c, "volume": v, "qv": v * c}, index=idx)


def selftest():
    rng = np.random.default_rng(3)
    idx = pd.date_range("2024-01-01", periods=700, freq="D")
    btc = _sent(700, rng, 0.001, 0.03, 40000, idx, 1e9)
    bz = np.log(btc["close"]).diff().fillna(0).values
    veri = {"BTC": btc}
    for i in range(50):
        b = 0.8 + rng.random()
        c = 10 * np.exp(np.cumsum(b * bz + rng.normal(0, 0.03, 700)))
        d = _sent(700, rng, idx=idx, hacim=5e6)
        d["close"] = c
        d["open"], d["high"], d["low"] = c * 0.999, c * 1.02, c * 0.98
        d["qv"] = d["volume"] * c
        veri["ETH" if i == 0 else f"A{i:02d}"] = d
    dis = {"ibit": _sent(700, rng, idx=idx), "usdt_d": _sent(700, rng, 0, 0.01, 5, idx)}
    rj = rejim_tablosu(btc, dis)
    assert rj["skor"].between(-4, 4).all() and set(rj["rejim"]) <= {"RİSK-ON", "NÖTR", "RİSK-OFF"}
    ft = faktor_tablosu(veri)
    for rejim in ("RİSK-ON", "NÖTR", "RİSK-OFF"):
        m = model_portfoy(ft, rejim)
        assert abs(m["agirlik"].sum() - 1) < 1e-9
        cek = m[m["rol"] == "çekirdek"]["agirlik"].sum()
        assert cek >= REJIM_CEKIRDEK[rejim] - 1e-9, (rejim, cek)
        assert (m[m["rol"] == "uydu"]["agirlik"] <= MAKS_UYDU + 1e-9).all()
    assert set(model_portfoy(ft, "RİSK-OFF").index) == {"BTC", "ETH"}
    m = model_portfoy(ft, "RİSK-ON")
    rk = risk_analizi(m["agirlik"], 1000, veri)
    assert abs(sum(x["risk_katki_%"] for x in rk["tablo"]) - 100) < 1.0
    assert 0.5 < rk["beta_btc"] < 1.8 and rk["cvar95_1ay_%"] >= rk["var95_1ay_%"]
    sn = senaryo_analizi(m["agirlik"], 1000, veri, dis)
    b30 = next(s for s in sn if s["senaryo"].startswith("BTC −%30"))
    assert -50 < b30["portfoy_%"] < -15, b30
    k = katki_dagit({"BTC": 500}, {"BTC": 0.5, "ETH": 0.5}, 200, "NÖTR", {"BTC": 1, "ETH": 1})
    assert k["yatirilacak_usdt"] == 120 and k["liste"][0]["coin"] == "ETH"
    assert portfoy_oku("btc:0.1, sol:2") == ({"BTC": 0.1, "SOL": 2}, "elle")
    fk = faktor_kaniti(veri, min_kesit=20)
    assert fk and "momentum" in fk
    d = veri["A05"].copy()
    a = faktor_tablosu({"BTC": btc.iloc[:-30], "A05": d.iloc[:-30]}).loc["A05", "momentum"]
    d.iloc[-30:] *= 4
    assert a == faktor_tablosu({"BTC": btc.iloc[:-30], "A05": d.iloc[:-30]}).loc["A05", "momentum"]
    iz = iz_analizi(dis, veri)
    p = {"tarih": "2026-12-14", "rejim": {"ad": "NÖTR", "skor": 1, "bilesenler": {"a": 1},
         "dogrulama": [{"rejim": "NÖTR", "ornek": 3, "ort_%": 1.0, "pozitif_%": 60}]}, "iz": iz,
         "faktor_agirlik": REJIM_FAKTOR_W["NÖTR"], "cekirdek_payi_%": 70,
         "model": [{"coin": "BTC", "rol": "çekirdek", "agirlik_%": 42, "momentum_%": 1, "btc_guc_%": 0, "oynaklik_%": 50, "hacim_m": 900}],
         "analiz_adi": "x", "portfoy_deger_usdt": 1000, "risk": rk, "senaryo": sn,
         "katki": {**k, "hedef_kaynak": "x", "katki_varsayim": True}, "uyarilar": uyarilar(rk, sn, "RİSK-OFF", iz),
         "faktor_kaniti": fk, "model_karne": [], "portfoy_kaynak": None}
    md = rapor_md(p, True)
    assert "Kriz provası" in md and "BlackRock" in md
    print(md[:1200])
    print("SELFTEST OK")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--gunluk", action="store_true")
    ap.add_argument("--haftalik", action="store_true")
    ap.add_argument("--portfoy", default=os.environ.get("PORTFOY") or None)
    ap.add_argument("--rapor", default="pusula.md")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    elif a.gunluk or a.haftalik:
        calistir(haftalik=a.haftalik, rapor_yolu=a.rapor, elle=a.portfoy)
    else:
        ap.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
