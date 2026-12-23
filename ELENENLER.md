# ⛔ ELENENLER — tekrar denenmeyecek stratejiler

Bu repoda dürüst testi (ön-kayıtlı kurallar, maliyet dahil, delist olmuş coinler dahil, saklı dönem) geçemeyen stratejiler. Kodları repodan silindi; git geçmişinde duruyor. Spec hash'leri `elenenler.json`'da: `elenen_kontrol.py` bu ayarlarla bir araştırma koşusunu başlatmaz.

**Kural:** Aynı fikrin parametresi oynanmış hâli ancak (1) buradaki neden okunduktan, (2) yeni bir ön-kayıt yazıldıktan ve (3) Sertan onay verdikten sonra denenir.

| Tarih | Strateji | Spec | Neden elendi |
|---|---|---|---|
| 2026-12-14 | KDL-v1 (H1 BANKER-K, H2 RS-BTC, H3 KAPİTÜLASYON) | `94326708a2de` | Geliştirme 2021-23: hiçbir hipotez excess>0 & BH q≤0,05 kapısını geçemedi. |
| 2026-12-14 | KDL-v2 (fonlama: H4 FUNDING_NEGATIF, H5, H6) | `b3a85daaa8d3` | Geliştirme 2021-23: kümülatif BH q≈0,95; net R negatif. |
| 2026-12-14 | KTS-v1 (T1/T2/T3, hedef oynaklık %40) | `ff0b97ffa396` | Geliştirme: en kötü yıl −%20,1 (kapı −%20). Yerine KTS-v2 (risk %30) geçti ve saklı sınavı geçti. |
| 2026-12-20 | GİL-v1 (ML coin sıralaması) | `570873bd9e53` | İlk-5 işlem başı net −0,10R (kapı ≥ +0,05R). Sıralama evrenden iyi ama mutlak kâr yok. |
| 2026-12-20 | GİL-v3 | `5cd761930dce` | İlk-5 net −0,063R (kapı ≥ +0,05R). |
| 2026-12-21 | TURNUVA-v1 (78 teknik/order-flow/faktör sinyali) | `3b04cb73ac4c` | Geliştirmeyi geçen sinyal yok (t ≥ 3,3 çoklu test kapısı). |
| 2026-12-21 | TURNUVA-v2 TREND_DIP (trendde aşırı satım alımı) | `98f19ddff5f2` | Geliştirme −0,044R, saklı sınav −0,040R; kasa simülasyonu −%35/yıl. |
| 2026-12-11 | KGİ-Lab Faz 1 (gün içi 144 varyant: CAPIT, LEAD-LAG, XS-MOM, VOL-SQZ, FLOW, VWAP-MR, SESSION, TREND-PB) | `colab:spec_faz1` | 5 pozisyonlu portföyde 2022 ve 2023 tüm adaylarda zarar; maks. düşüş −%42…−%95. Kazanç Nisan–Mayıs 2021'e sıkışık. |
| 2026-12-14 | KYT v1 (4H kurulum tarayıcısı: breakout-retest, sweep-reclaim) | `repo-silindi` | Backtest başarısız; repo silindi. |

## Canlıda olan (geçti / izlemede)

| Sistem | Durum |
|---|---|
| **KTS-v2** (BTC/ETH trend + oynaklık + VIX) | ✅ Saklı sınavı geçti (2024-01 → 2026-11: yıllık +%15,1, maks. düşüş −%18,7). Kilitli: `kilit/trend2_kilit.json`. |
| GİL-v2 (ML coin sıralaması) | 🧪 Gölge mod. 4 aylık saklı sınavı geçti; canlı sınav sürüyor. |
| Canlı tarama listeleri (4H/1H plan, 15m) | 🧪 İleri test. Sonuçlar `sonuc/plan_karnesi.csv`'de; bir kural ≥30 sonuçlanmış planda ort. R > 0 göstermezse buraya eklenir. |
