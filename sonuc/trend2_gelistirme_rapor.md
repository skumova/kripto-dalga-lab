# KTS-v2 geliştirme (2018-01-01 → 2023-12-31) — ❌ hiçbir varyant geçmedi

Spec `f8e704d64a17` · BTC+ETH 50/50 kollar · giriş ertesi gün açılışı · maliyet taraf başı %0,15 · saklı dönem (2024+) yüklenmedi

| | Yıllık bileşik | Maks. düşüş | Calmar | Sharpe | En kötü yıl | Pozitif ay | Ort. piyasada | Toplam |
|---|---|---|---|---|---|---|---|---|
| AL-TUT 50/50 | %+24.8 | %-87.9 | 0.28 | 0.68 | %-76.9 | %56 (72 ay) | %100 | 3.78× |
| T3_TREND_VOL_VIX | %+23.7 | %-26.7 | 0.89 | 1.23 | %-15.6 | %47 (70 ay) | %22 | 3.58× |

| Yıl | AL-TUT 50/50 | T3_TREND_VOL_VIX |
|---|---|---|
| 2018 | %-77 | %-11 |
| 2019 | %+42 | %+45 |
| 2020 | %+395 | %+87 |
| 2021 | %+199 | %+28 |
| 2022 | %-65 | %-16 |
| 2023 | %+123 | %+38 |

### T3_TREND_VOL_VIX — Trend oylaması × min(1, %30 / 30g oynaklık) × VIX çarpanı (>25 → 0.5, >35 → 0): ❌
- ✅ Yıllık bileşik > 0
- ✅ Maks. düşüş > %-35
- ✅ En kötü takvim yılı > %-20
- ✅ Calmar (getiri/maks. düşüş) 0.89 > al-tut 0.28
- ✅ İki yarı pozitif (2018-20 %+34/yıl, 2021-23 %+14/yıl)
- ❌ Pozitif ay oranı ≥ %50
