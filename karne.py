"""Plan karnesi: canlı taramanın önerdiği planların GERÇEK sonucunu sonuc/plan_karnesi.csv'ye geri yazar.

Önceden anlik.py planları yalnız e-postada gösteriyor, sonucu dosyaya yazmıyordu (her satır sonsuza dek
"BEKLİYOR" kalıyordu). Bu modül her koşuda bekleyen/açık planları kapanmış 1 saatlik mumlarla çözer:

* Dolum   : plan saatinden SONRA açılan ilk mumda düşük ≤ bant üstü → giriş = min(açılış, bant üstü).
            24 saatte dolmazsa "GELMEDİ".
* Sonuç   : dolum mumundan itibaren önce stop mu TP1 mi (aynı mumda ikisi → stop, kötümser).
            7 gün içinde ikisi de yoksa son kapanıştan "SÜRE DOLDU".
* R       : (çıkış − giriş) / planlanan risk (bant üstü − stop) − maliyet (%0,3 gidiş-dönüş, R cinsinden).
            Stop'un altında açılan dolum GEÇERSİZ sayılır (o plan alınmazdı).
* Özet    : aynı plan saatlerce tekrar yazıldığı için (coin, kural, bant üstü) başına ilk kayıt sayılır.
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

MALIYET = 0.003
DOLMA_SAAT = 24
SURE_SAAT = 168
COZULMUS = ("STOP", "TP1", "TP1+TP2", "SÜRE DOLDU")
# 23.12: elenen listeler özetten çıkarıldı (kayıt ELENENLER.md'de)
ELENEN_KURAL = {"1H_trend_geri_cekilme", "ALIM_LISTESI_15m_vur-kaç", "ALIM_LISTESI_1H_gün_içi", "ALIM_LISTESI_4H_swing", "ALIM_LISTESI_Momentum_lideri"}


def _coz(p: pd.Series, H: pd.DataFrame, simdi: pd.Timestamp) -> dict | None:
    t0 = pd.Timestamp(p["zaman_utc"])
    zt = pd.to_datetime(H["t"], unit="ms")
    H = H.assign(zt=zt)[zt >= t0.ceil("h")]                       # plan saatinden sonra açılan mumlar
    if pd.to_datetime(H["t"].min() if len(H) else 0, unit="ms") > t0.ceil("h") + pd.Timedelta(hours=1):
        return None
    dolum = H[(H["l"] <= p["ust"]) & (H["zt"] < t0 + pd.Timedelta(hours=DOLMA_SAAT))]
    if not len(dolum):
        if simdi - t0 > pd.Timedelta(hours=DOLMA_SAAT):
            return {"durum": "GELMEDİ"}
        return None
    i0 = dolum.index[0]
    giris = min(float(H.loc[i0, "o"]), float(p["ust"]))
    if giris <= float(p["stop"]):                                  # stop'un altında açıldı → plan geçersiz, alınmaz
        return {"durum": "GEÇERSİZ"}
    risk = float(p["ust"]) - float(p["stop"])                     # R birimi: planlanan risk (bant üstü − stop)
    if risk <= 0:
        return {"durum": "GEÇERSİZ"}
    h2 = H.loc[i0:]
    st = h2.index[h2["l"] <= p["stop"]]; t1 = h2.index[h2["h"] >= p["tp1"]]
    if len(st) and (not len(t1) or st[0] <= t1[0]):
        j = st[0]                                                  # boşlukla stop altında açılırsa açılıştan çıkar
        cikis = min(float(h2.loc[j, "o"]), float(p["stop"])) if j != i0 else float(p["stop"])
        durum, zx = "STOP", h2.loc[j, "zt"]
    elif len(t1):
        tp2 = (h2.loc[t1[0]:, "h"] >= p["tp2"]).any() if np.isfinite(p.get("tp2", np.nan)) else False
        cikis, durum, zx = float(p["tp1"]), "TP1+TP2" if tp2 else "TP1", h2.loc[t1[0], "zt"]
    elif simdi - H.loc[i0, "zt"] > pd.Timedelta(hours=SURE_SAAT):
        son = h2[h2["zt"] <= H.loc[i0, "zt"] + pd.Timedelta(hours=SURE_SAAT)].iloc[-1]
        cikis, durum, zx = float(son["c"]), "SÜRE DOLDU", son["zt"]
    else:
        return {"durum": "AÇIK", "giris": giris}
    R = (cikis - giris) / risk - MALIYET * giris / risk
    return {"durum": durum, "giris": giris, "cikis": cikis, "R": R, "cikis_utc": zx.strftime("%Y-%m-%d %H:%M")}


def karne_guncelle(yol: str, H1C: dict, simdi: pd.Timestamp | None = None) -> list[str]:
    """Bekleyen/açık planları çözer, dosyaya geri yazar, e-posta için özet satırları döndürür."""
    if not os.path.exists(yol):
        return []
    simdi = simdi or pd.Timestamp.now("UTC").tz_localize(None)
    K = pd.read_csv(yol)
    for k in ("giris", "cikis", "R", "cikis_utc"):
        if k not in K.columns:
            K[k] = np.nan
    K["cikis_utc"] = K["cikis_utc"].astype("object")
    for i in K.index[K["durum"].isin(["BEKLİYOR", "AÇIK"])]:
        H = H1C.get(K.at[i, "coin"])
        if H is None or not len(H):
            if simdi - pd.Timestamp(K.at[i, "zaman_utc"]) > pd.Timedelta(hours=SURE_SAAT + DOLMA_SAAT):
                K.at[i, "durum"] = "VERİ YOK"
            continue
        sonuc = _coz(K.loc[i], H, simdi)
        if sonuc is None and simdi - pd.Timestamp(K.at[i, "zaman_utc"]) > pd.Timedelta(hours=SURE_SAAT + DOLMA_SAAT):
            sonuc = {"durum": "VERİ YOK"}
        if sonuc:
            for k, v in sonuc.items():
                K.at[i, k] = v
    K.to_csv(yol, index=False)
    return ozet(K)


def ozet(K: pd.DataFrame) -> list[str]:
    tek = K[~K["kural"].isin(ELENEN_KURAL)].drop_duplicates(["coin", "kural", "ust"], keep="first")
    c = tek[tek["durum"].isin(COZULMUS)]
    L = ["## 🧾 Plan karnesi — önerilen planların gerçekleşen sonucu", ""]
    if not len(c):
        return L + [f"Henüz sonuçlanan plan yok (bekleyen {int(tek['durum'].isin(['BEKLİYOR', 'AÇIK']).sum())}).", ""]
    L += ["| Kural | Sonuçlanan | Kazanan | Ort. R (maliyet dahil) | Toplam R | Dolmayan |", "|---|---|---|---|---|---|"]
    for kural, g in c.groupby("kural"):
        gel = int((tek[tek["kural"] == kural]["durum"] == "GELMEDİ").sum())
        L.append(f"| {kural} | {len(g)} | %{100 * (g['R'] > 0).mean():.0f} | {g['R'].mean():+.2f} | {g['R'].sum():+.1f} | {gel} |")
    L += ["", f"Toplam {len(c)} plan sonuçlandı · ort. {c['R'].mean():+.2f}R. Bir kuralın ort. R'si en az 30 planda sıfırın üstünde kalmadıkça gerçek parayla kullanılmamalı.", ""]
    return L
