# Strateji turnuvası v2 — TREND_DIP

## Sonuç: ❌ GEÇMEDİ — canlıya alınmaz

**Ne test edildi:** Yükseliş trendindeki bir coin kısa vadede aşırı satıma düştüğünde (4H RSI-2 < 10, 1H z-skor < −2 ya da 1H alt Bollinger altı) almak.
**İşlem kuralı:** sinyal mumunun kapanışında al · stop %2 ya da 1,5×ATR(4H) (hangisi genişse) · hedef 1,5R · 24 saatte sonuç yoksa çık · komisyon+kayma %0.3 düşüldü.
**Veri:** Binance spot, delist olanlar dahil, günlük hacmi ≥ 2M$ coinler · geliştirme 2024-02–2026-07 · saklı sınav 2026-08–2026-11 (kural önceden yazıldı, spec `98f19ddff5f2`).

## İşlem sonuçları

| | Geliştirme (30 ay) | Saklı sınav (4 ay) |
|---|---|---|
| İşlem sayısı | 36,287 (günde ~40) | 2,704 (günde ~22) |
| Kazanan işlem oranı | %45 | %46 |
| Kazananların ortalaması | %+4.8 | %+4.6 |
| Kaybedenlerin ortalaması | %-4.2 | %-4.2 |
| İşlem başı ortalama (net) | **%-0.13** (-0.044R) | **%-0.19** (-0.040R) |
| Kâr faktörü (kazanç ÷ kayıp) | 0.89 | 0.89 |
| Kârlı ay | 6/30 | 2/4 |
| İstatistiksel güç (t) | 0.3 | -1.1 |

## Kıyas — aynı işlem kurallarıyla (işlem başı net R)

| Strateji | Geliştirme | Saklı sınav |
|---|---|---|
| **TREND_DIP** | **-0.044R** | **-0.040R** |
| Rastgele coin al (aynı saatler) | -0.084R | -0.070R |
| Mevcut ana liste (4H plan) | -0.050R | -0.022R |

## Kasa simülasyonu

İşlem başına kasanın %0.5'i risk · aynı anda en fazla 3 işlem · aynı saatte birden çok sinyal varsa en derin aşırı satım önce.

| | Geliştirme | Saklı sınav |
|---|---|---|
| 10.000 $ → | 3,445 $ | 9,493 $ |
| Yıllık getiri | %-35 | %-15 (yıllığa çevrilmiş) |
| En büyük düşüş | %-67.9 | %-13.8 |
| Ayda işlem | ~95 | ~95 |

## Saklı sınav ayları (işlem başı net R)

| 2026-08 | 2026-09 | 2026-10 | 2026-11 |
|---|---|---|---|
| +0.031 | +0.052 | -0.160 | -0.276 |

## İki dönemde de kârlı kalan varyantlar (bilgi amaçlı — karar kriteri değil)

| Varyant | İşlem (gel.) | Gel. R | Gel. kârlı ay | Saklı R | Saklı kârlı ay |
|---|---|---|---|---|---|
| + 1H alıcı baskısı teyidi | 236 | +0.195R | 18/28 | +0.314R | 3/4 |

<sub>Geçme kriteri (önceden yazıldı): geliştirmede işlem başı net ≥ +0,05R, t ≥ 2,5 (tek hipotez), ayların ≥ %60'ı pozitif, kâr faktörü ≥ 1,1, rastgeleden iyi; saklı sınavda işlem başı net > 0R ve 4 ayın ≥ 3'ü pozitif. Geliştirme: ❌ · saklı sınav: ❌. Yatırım tavsiyesi değildir.</sub>