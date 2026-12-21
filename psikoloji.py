# 🧠 Piyasa psikolojisi katmanı (21.12): kalabalık ne hissediyor, kaldıraç nerede, kim tasfiye oluyor, para nereye kaçıyor?
# Kaynaklar (hepsi ücretsiz, anahtarsız): alternative.me Korku&Açgözlülük · Gate.io USDT vadeli (fonlama, açık pozisyon, long/short, tasfiye)
# · CoinGecko global (BTC ve stabil coin hakimiyeti) · kendi taramamız (genişlik). Her ölçü kendi 30 günlük geçmişine göre z-skorlanır.
import time, requests, numpy as np, pandas as pd
GATE = "https://api.gateio.ws/api/v4"; UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}

def _j(url, params=None, n=3):
    for i in range(n):
        try:
            r = requests.get(url, params=params, timeout=20, headers=UA)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(1 + i)
    return None

def korku_acgozluluk():
    j = _j("https://api.alternative.me/fng/", {"limit": 31})
    if not j or not j.get("data"): return None
    v = [int(x["value"]) for x in j["data"]]; return dict(fng=v[0], fng_dun=v[1], fng_7g=v[7] if len(v) > 7 else np.nan, fng_30ort=float(np.mean(v[:30])), fng_etiket=j["data"][0]["value_classification"])

def gate_istatistik(kontrat="BTC_USDT"):
    j = _j(f"{GATE}/futures/usdt/contract_stats", {"contract": kontrat, "interval": "1h", "limit": 720})
    if not j: return None
    d = pd.DataFrame(j).sort_values("time"); d["t"] = pd.to_datetime(d.time, unit="s")
    for c in ["lsr_taker", "lsr_account", "long_liq_usd", "short_liq_usd", "open_interest_usd", "top_lsr_account", "top_lsr_size", "mark_price"]:
        if c in d: d[c] = pd.to_numeric(d[c], errors="coerce")
    return d

def gate_fonlama():
    j = _j(f"{GATE}/futures/usdt/tickers")
    if not j: return None
    d = pd.DataFrame(j)
    for c in ["funding_rate", "volume_24h_quote", "change_percentage"]: d[c] = pd.to_numeric(d.get(c), errors="coerce")
    d = d[d.volume_24h_quote > 5e6]
    if not len(d): return None
    w = d.volume_24h_quote; alt = d[~d.contract.isin(["BTC_USDT", "ETH_USDT"])]
    return dict(fon_piyasa=float((d.funding_rate * w).sum() / w.sum()), fon_alt=float((alt.funding_rate * alt.volume_24h_quote).sum() / max(alt.volume_24h_quote.sum(), 1)),
                fon_btc=float(d.loc[d.contract == "BTC_USDT", "funding_rate"].iloc[0]) if (d.contract == "BTC_USDT").any() else np.nan,
                fon_pozitif_pay=float((d.funding_rate > 0).mean()), fon_asiri=", ".join(d.sort_values("funding_rate", ascending=False).head(5).contract.str.replace("_USDT", "")),
                fon_negatif=", ".join(d[d.funding_rate < 0].sort_values("funding_rate").head(5).contract.str.replace("_USDT", "")))

def global_veri():
    j = _j("https://api.coingecko.com/api/v3/global")
    if not j or "data" not in j: return None
    m = j["data"]["market_cap_percentage"]
    return dict(btc_hakimiyet=m.get("btc", np.nan), stabil_hakimiyet=m.get("usdt", 0) + m.get("usdc", 0), toplam_degisim24=j["data"].get("market_cap_change_percentage_24h_usd", np.nan))

def z(s, son=None):
    s = s.dropna(); x = s.iloc[-1] if son is None else son
    return float((x - s.mean()) / s.std()) if len(s) > 48 and s.std() > 0 else 0.0

def olc(T, btc):
    """T: anlık tarama tablosu. Dönen: (ölçüler sözlüğü, rapor satırları, boyut çarpanı)."""
    M, puan, ac = {}, {}, {}
    f = korku_acgozluluk()
    if f:
        M.update(f); puan["Korku & Açgözlülük"] = np.clip((f["fng"] - 50) / 20, -2, 2)
        ac["Korku & Açgözlülük"] = (f"{f['fng']} ({f['fng_etiket']}) · dün {f['fng_dun']} · 30g ort. {f['fng_30ort']:.0f}",
                                    "aşırı korku — geçmişte BTC'de tepki eğilimi (7g ort. +%1,1), altlar ise zayıf kaldı (−%1,2)" if f["fng"] <= 20 else
                                    "korku — geçmişte BTC yatay (7g +%0,1), altlar −%0,7; trend aşağıysa en zayıf bölge" if f["fng"] <= 35 else
                                    "aşırı açgözlülük — sanılanın aksine geçmişte yükseliş SÜRDÜ (BTC 7g +%5,2, alt +%3,5); kovalamadan geri çekilmede al, stop takip" if f["fng"] >= 80 else
                                    "açgözlülük — geçmişte BTC 7g +%1,3 (ortalamanın biraz üstü)" if f["fng"] >= 65 else "nötr — geçmişte ortalama davranış")

    fn = gate_fonlama()
    if fn:
        M.update(fn); fp = fn["fon_piyasa"] * 100
        puan["Fonlama (kaldıraç yönü)"] = float(np.clip(fp / 0.015, -2, 2))
        ac["Fonlama (kaldıraç yönü)"] = (f"piyasa %{fp:+.4f} / 8s · altlar %{100*fn['fon_alt']:+.4f} · pozitif kontrat %{100*fn['fon_pozitif_pay']:.0f}",
                                         "negatif fonlama: short'lar kalabalık — geçmişte BTC 7g +%2,7, günlerin %59'u artıda (sıkışma yakıtı)" if fp < 0 else "long'lar aşırı kaldıraçlı — aşağı iğne (long tasfiyesi) riski" if fp > 0.03 else
                                         "long'lar hafif ağır — normal" if fp > 0.01 else "dengeli — kaldıraç ne yönde aşırı değil")
    g = gate_istatistik("BTC_USDT")
    if g is not None and len(g) > 72:
        son = g.iloc[-1]; oi24 = g.open_interest_usd.iloc[-1] / g.open_interest_usd.iloc[-25] - 1; px24 = g.mark_price.iloc[-1] / g.mark_price.iloc[-25] - 1
        ll, sl = g.long_liq_usd.iloc[-24:].sum(), g.short_liq_usd.iloc[-24:].sum(); lpay = ll / max(ll + sl, 1)
        M.update(oi24=oi24, px24=px24, long_tasfiye=ll, short_tasfiye=sl, long_tasfiye_pay=lpay, lsr_hesap=son.lsr_account, lsr_hesap_z=z(g.lsr_account),
                 lsr_buyuk=son.top_lsr_size, lsr_buyuk_z=z(g.top_lsr_size), lsr_taker24=g.lsr_taker.iloc[-24:].mean(), oi_z=z(g.open_interest_usd.pct_change(24)))
        kad = ("yeni long'lar giriyor — yükseliş kaldıraçla besleniyor" if px24 > 0 and oi24 > 0.02 else "short'lar kapanıyor — yükseliş zayıf, kalıcılığı şüpheli" if px24 > 0 and oi24 < -0.02 else
               "yeni short'lar açılıyor — düşüş kaldıraçla, sıkışma yakıtı birikiyor" if px24 < 0 and oi24 > 0.02 else "long'lar tasfiye oluyor — temizlik/teslimiyet, dip arayışı" if px24 < 0 and oi24 < -0.02 else "açık pozisyon yatay — kaldıraç hareketi yok")
        ac["Açık pozisyon (BTC vadeli, 24s)"] = (f"OI %{100*oi24:+.1f} · fiyat %{100*px24:+.1f}", kad)
        puan["Açık pozisyon (BTC vadeli, 24s)"] = float(np.clip(M["oi_z"], -2, 2)) * (1 if px24 >= 0 else 0.5)
        ac["Tasfiyeler (24s)"] = (f"long {ll/1e6:,.1f}M$ · short {sl/1e6:,.1f}M$ (long payı %{100*lpay:.0f})",
                                  "long'lar süpürüldü — zayıf eller çıktı, tepki ihtimali artar" if lpay >= 0.7 and ll > 0 else "short'lar süpürüldü — yükseliş zorla, kovalamak riskli" if lpay <= 0.3 and sl > 0 else "dengeli")
        puan["Tasfiyeler (24s)"] = float(np.clip((0.5 - lpay) * 4, -2, 2))
        ac["Kalabalık vs büyük oyuncular (BTC)"] = (f"hesap L/S {son.lsr_account:.2f} (z {M['lsr_hesap_z']:+.1f}) · büyük oyuncu pozisyon L/S {son.top_lsr_size:.2f} (z {M['lsr_buyuk_z']:+.1f})",
                                                    "küçük yatırımcı long'a yığılmış, büyükler değil — kalabalığın tersi riskli" if M["lsr_hesap_z"] > 1 and M["lsr_buyuk_z"] < 0 else
                                                    "büyükler long ekliyor, kalabalık korkuyor — sağlıklı birikim işareti" if M["lsr_buyuk_z"] > 1 and M["lsr_hesap_z"] < 0 else
                                                    "kalabalık short'a dönmüş — sıkışma potansiyeli" if M["lsr_hesap_z"] < -1 else "belirgin ayrışma yok")
        puan["Kalabalık vs büyük oyuncular (BTC)"] = float(np.clip(M["lsr_hesap_z"], -2, 2))
    gv = global_veri()
    if gv:
        M.update(gv); ac["Para nerede? (hakimiyet)"] = (f"BTC %{gv['btc_hakimiyet']:.1f} · stabil coin %{gv['stabil_hakimiyet']:.1f} · toplam piyasa 24s %{gv['toplam_degisim24']:+.1f}",
                                                       "para stabil coine kaçıyor — risk iştahı düşük" if gv["stabil_hakimiyet"] > 8 and gv["toplam_degisim24"] < 0 else "risk iştahı var" if gv["toplam_degisim24"] > 2 else "nötr")
    gen = (T.fiyat > T.e4_50).mean(); asiri = (T.rsi4 < 30).mean(); M.update(genislik=gen, asiri_satim_pay=asiri)
    puan["Piyasa genişliği"] = float(np.clip((gen - 0.5) / 0.2, -2, 2))
    ac["Piyasa genişliği"] = (f"coinlerin %{100*gen:.0f}'i 4H EMA50 üstünde · %{100*asiri:.0f}'i 4H aşırı satımda",
                              "neredeyse herkes düşüşte — kapitülasyon bölgesi" if gen < 0.2 else "zayıf, seçici piyasa" if gen < 0.4 else "geniş katılım — sağlıklı yükseliş" if gen > 0.65 else "karışık")
    isi = float(np.mean(list(puan.values()))) if puan else 0.0; M["isi"] = isi
    faz = ("😱 PANİK / TESLİMİYET" if isi <= -1.2 else "😨 KORKU" if isi <= -0.4 else "😐 KARARSIZLIK" if isi < 0.4 else "🙂 İYİMSERLİK" if isi < 1.2 else "🤑 COŞKU / AŞIRI AÇGÖZLÜLÜK")
    trend = btc["fiyat"] > btc["d20"]; M.update(faz=faz, trend_yukari=bool(trend))
    # boyut çarpanı ve yorum: 2018–2026 geçmiş doğrulamasına dayalı (sonuc/psikoloji_test_rapor.md)
    fv = M.get("fng", 50); fpz = M.get("fon_piyasa", 0.0001)
    carp = 1.0 if trend else 0.5; Y = []
    if fv <= 20: carp = min(carp, 0.5); Y.append("Aşırı korku: geçmişte **BTC** tepki verme eğiliminde, **altcoinler ise zayıf kaldı** → alt boyutu yarıya indir; tepki oyunu oynanacaksa BTC/ETH tercih et.")
    elif fv <= 35 and not trend: carp = min(carp, 0.25); Y.append("Düşüş trendinde korku: geçmişte **en zayıf bölge** (BTC 7g −%0,3, alt −%1,0). Alım yok ya da çeyrek boyut; sabır.")
    elif fv >= 80 and trend: Y.append("Aşırı açgözlülük + yükseliş trendi: geçmişte yükseliş sürdü (BTC 7g +%5,2). Satma ama **kovalama** — geri çekilmede al, stopları takip et.")
    elif fv >= 65 and not trend: Y.append("Düşüş trendinde açgözlülük: tepkiler kısa sürebilir; hızlı kâr al.")
    if fpz < 0: Y.append("Fonlama negatif: short'lar kalabalık — geçmişte BTC 7 günde ortalama +%2,7 (sıkışma). BTC lehine bir işaret.")
    if M.get("long_tasfiye_pay", 0.5) >= 0.7 and M.get("oi24", 0) < -0.02: Y.append("Long tasfiyesi + açık pozisyon düşüşü: zayıf eller temizleniyor; teslimiyet bitince tepki gelir — dönüş için BTC'nin 15m/1H EMA'ları geri alması beklenmeli.")
    if not Y: Y.append("Belirgin bir psikolojik uç yok; teknik kurallar ve trend belirleyici." if trend else "Belirgin bir psikolojik uç yok; düşüş trendi nedeniyle yarım boyut.")
    yorum = " ".join(Y)
    M["boyut_carpani"] = carp
    L = ["## 🧠 Piyasa psikolojisi", "", f"**Ruh hâli: {faz}** (ısı {isi:+.2f}; −2 panik … +2 coşku) · BTC günlük trend: **{'yukarı' if trend else 'aşağı'}** · **boyut çarpanı ×{carp:g}**", "", f"> {yorum}", "",
         "| Ölçü | Şu an | Ne söylüyor |", "|---|---|---|"] + [f"| {k} | {v[0]} | {v[1]} |" for k, v in ac.items()]
    if fn: L += ["", f"<sub>Fonlaması en yüksek (long'lar kalabalık): {fn['fon_asiri']} · negatif fonlama (short'lar kalabalık, sıkışma adayı): {fn['fon_negatif'] or '—'}</sub>"]
    L += ["", "**Davranış kontrolü:** stop sonrası 1 saat yeni işlem yok (intikam işlemi) · yeşil mum kovalanmaz (FOMO) · tek coin kasanın ≤%25'i · \"geri gelir\" diye stop kaldırılmaz.",
          "<sub>Psikoloji katmanı yorum ve boyut ayarıdır; tek başına al-sat sinyali değildir. Ölçüler her taramada kaydedilip test ediliyor.</sub>", ""]
    return M, L, carp
