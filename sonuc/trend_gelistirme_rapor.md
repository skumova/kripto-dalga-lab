# KTS geliştirme (2018-01-01 → 2023-12-31) — ❌ hiçbir varyant geçmedi

Spec `ff0b97ffa396` · BTC+ETH 50/50 kollar · giriş ertesi gün açılışı · maliyet taraf başı %0,15 · saklı dönem (2024+) yüklenmedi

| | Yıllık bileşik | Maks. düşüş | Calmar | Sharpe | En kötü yıl | Pozitif ay | Ort. piyasada | Toplam |
|---|---|---|---|---|---|---|---|---|
| AL-TUT 50/50 | %+24.8 | %-87.9 | 0.28 | 0.68 | %-76.9 | %56 (72 ay) | %100 | 3.78× |
| T1_TREND | %+47.5 | %-48.5 | 0.98 | 1.10 | %-29.1 | %47 (70 ay) | %50 | 10.31× |
| T2_TREND_VOL | %+33.4 | %-35.1 | 0.95 | 1.23 | %-21.5 | %49 (70 ay) | %31 | 5.65× |
| T3_TREND_VOL_VIX | %+30.0 | %-33.9 | 0.88 | 1.20 | %-20.1 | %50 (70 ay) | %28 | 4.82× |

| Yıl | AL-TUT 50/50 | T1_TREND | T2_TREND_VOL | T3_TREND_VOL_VIX |
|---|---|---|---|---|
| 2018 | %-77 | %-25 | %-14 | %-14 |
| 2019 | %+42 | %+60 | %+57 | %+57 |
| 2020 | %+395 | %+222 | %+135 | %+122 |
| 2021 | %+199 | %+130 | %+49 | %+37 |
| 2022 | %-65 | %-29 | %-21 | %-20 |
| 2023 | %+123 | %+64 | %+52 | %+48 |

### T1_TREND — Yalnız trend oylaması: ❌
- ✅ Yıllık bileşik > 0
- ❌ Maks. düşüş > %-35
- ❌ En kötü takvim yılı > %-20
- ✅ Calmar (getiri/maks. düşüş) 0.98 > al-tut 0.28
- ✅ İki yarı pozitif (2018-20 %+57/yıl, 2021-23 %+39/yıl)
- ❌ Pozitif ay oranı ≥ %50

### T2_TREND_VOL — T1 × min(1, hedef oynaklık / 30g gerçekleşen oynaklık) — kaldıraç yok: ❌
- ✅ Yıllık bileşik > 0
- ❌ Maks. düşüş > %-35
- ❌ En kötü takvim yılı > %-20
- ✅ Calmar (getiri/maks. düşüş) 0.95 > al-tut 0.28
- ✅ İki yarı pozitif (2018-20 %+47/yıl, 2021-23 %+21/yıl)
- ❌ Pozitif ay oranı ≥ %50

### T3_TREND_VOL_VIX — T2 × global risk çarpanı: önceki günün VIX kapanışı > 25 → 0.5, > 35 → 0 (FRED VIXCLS): ❌
- ✅ Yıllık bileşik > 0
- ✅ Maks. düşüş > %-35
- ❌ En kötü takvim yılı > %-20
- ✅ Calmar (getiri/maks. düşüş) 0.88 > al-tut 0.28
- ✅ İki yarı pozitif (2018-20 %+44/yıl, 2021-23 %+17/yıl)
- ✅ Pozitif ay oranı ≥ %50
