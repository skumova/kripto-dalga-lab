# 🎯 +%10'da satmalı mı, stopu yükseltip beklemeli mi?

Seçim 986 · sınav 668 · canlı 216 sinyal; +%10'a ulaşan 462 / 288 / 45 · spec `b0751f9138fa` · yön başı %0,20 masraf

Sayılar yalnız **+%10'a ulaşan** sinyallerin ortalama neti (seçim / sınav / canlı). Ulaşmayanlarda sonuç zaten aynı.

| Kural | Seçim | Sınav | Canlı | +%20 üstü biten | +%10'dan az biten |
|---|---|---|---|---|---|
| hacim sinyal anındaki kadar güçlüyse tut; stop +%8'e; hacim yarıya inince sat | %+9.80 | %+8.89 | %+9.04 | %3 | %53 |
| hacim sinyal anındaki kadar güçlüyse tut; stop +%5'e; tepeden %10 geri gelince sat | %+9.73 | %+9.49 | %+8.51 | %6 | %51 |
| **+%10'da sat (bugünkü)** | %+9.60 | %+9.60 | %+9.60 | %0 | %0 |
| hacim sinyal anındaki kadar güçlüyse tut; stop +%8'e; tepeden %5 geri gelince sat | %+9.55 | %+8.93 | %+9.42 | %2 | %48 |
| her zaman tut; stop +%8'e; hacim yarıya inince sat | %+9.53 | %+8.62 | %+9.11 | %4 | %80 |
| hacim önceki saatin ≥3 katıysa tut; stop +%8'e; tepeden %5 geri gelince sat | %+9.45 | %+9.30 | %+8.88 | %2 | %34 |
| hacim önceki saatin ≥3 katıysa tut; stop +%8'e; hacim yarıya inince sat | %+9.40 | %+9.31 | %+8.76 | %3 | %41 |
| hacim güçlü ve alıcı ≥%55 ise tut; stop +%8'e; tepeden %5 geri gelince sat | %+9.38 | %+9.05 | %+9.48 | %1 | %31 |
| hacim önceki saatin ≥3 katıysa tut; stop +%8'e; tepeden %10 geri gelince sat | %+9.32 | %+9.13 | %+8.60 | %3 | %41 |
| hacim sinyal anındaki kadar güçlüyse tut; stop +%8'e; tepeden %10 geri gelince sat | %+9.31 | %+8.73 | %+8.74 | %4 | %56 |
| hacim sinyal anındaki kadar güçlüyse tut; stop +%8'e; tepeden %8 geri gelince sat | %+9.31 | %+8.85 | %+8.96 | %4 | %53 |
| hacim önceki saatin ≥3 katıysa tut; stop +%8'e; tepeden %8 geri gelince sat | %+9.30 | %+9.24 | %+8.77 | %3 | %38 |
| hacim güçlü ve alıcı ≥%55 ise tut; stop +%8'e; hacim yarıya inince sat | %+9.29 | %+9.07 | %+9.45 | %2 | %35 |
| hacim sinyal anındaki kadar güçlüyse tut; stop +%5'e; hacim yarıya inince sat | %+9.22 | %+8.76 | %+9.01 | %4 | %48 |
| hacim önceki saatin ≥3 katıysa tut; stop +%5'e; tepeden %5 geri gelince sat | %+9.21 | %+9.25 | %+8.89 | %3 | %31 |
| hacim önceki saatin ≥3 katıysa tut; stop +%5'e; hacim yarıya inince sat | %+9.17 | %+8.80 | %+8.42 | %4 | %38 |
| hacim güçlü ve alıcı ≥%55 ise tut; stop +%8'e; tepeden %8 geri gelince sat | %+9.17 | %+9.01 | %+9.33 | %2 | %34 |
| her zaman tut; stop +%8'e; tepeden %5 geri gelince sat | %+9.17 | %+9.06 | %+9.38 | %3 | %72 |
| hacim güçlü ve alıcı ≥%55 ise tut; stop +%8'e; tepeden %10 geri gelince sat | %+9.15 | %+8.92 | %+9.22 | %2 | %35 |
| hacim güçlü ve alıcı ≥%55 ise tut; stop +%5'e; tepeden %5 geri gelince sat | %+9.15 | %+9.29 | %+9.86 | %2 | %28 |
| hacim sinyal anındaki kadar güçlüyse tut; stop +%5'e; tepeden %5 geri gelince sat | %+9.06 | %+9.45 | %+9.44 | %3 | %43 |
| her zaman tut; stop +%5'e; tepeden %10 geri gelince sat | %+8.97 | %+9.20 | %+10.10 | %9 | %77 |
| hacim güçlü ve alıcı ≥%55 ise tut; stop +%5'e; hacim yarıya inince sat | %+8.91 | %+8.75 | %+9.66 | %3 | %31 |
| her zaman tut; stop +%8'e; tepeden %8 geri gelince sat | %+8.91 | %+8.81 | %+10.75 | %6 | %80 |
| her zaman tut; stop +%8'e; tepeden %10 geri gelince sat | %+8.89 | %+8.69 | %+10.40 | %5 | %84 |
| her zaman tut; stop +%5'e; hacim yarıya inince sat | %+8.82 | %+8.34 | %+8.85 | %5 | %73 |
| hacim önceki saatin ≥3 katıysa tut; stop +%5'e; tepeden %10 geri gelince sat | %+8.74 | %+8.70 | %+8.38 | %4 | %37 |
| hacim önceki saatin ≥3 katıysa tut; stop +%5'e; tepeden %8 geri gelince sat | %+8.72 | %+8.85 | %+8.75 | %4 | %34 |
| her zaman tut; stop +%5'e; tepeden %5 geri gelince sat | %+8.69 | %+9.38 | %+9.54 | %5 | %66 |
| hacim sinyal anındaki kadar güçlüyse tut; stop +%5'e; tepeden %8 geri gelince sat | %+8.65 | %+9.37 | %+9.00 | %6 | %47 |
| hacim güçlü ve alıcı ≥%55 ise tut; stop +%5'e; tepeden %8 geri gelince sat | %+8.44 | %+9.20 | %+9.76 | %4 | %30 |
| hacim güçlü ve alıcı ≥%55 ise tut; stop +%5'e; tepeden %10 geri gelince sat | %+8.28 | %+9.54 | %+9.50 | %4 | %32 |
| her zaman tut; stop +%5'e; tepeden %8 geri gelince sat | %+8.04 | %+9.14 | %+10.78 | %9 | %71 |

## Karar: geçmedi — hacim sinyal anındaki kadar güçlüyse tut; stop +%8'e; hacim yarıya inince sat

Sınavda üstün olma güveni %3 (gereken %90) · en iyi 3 coin (AT, MIRA, VANA) hariç fark eksi

## +%10'a ulaşınca hacim durumu ne söylüyor?

| Ulaşma anında | Adet | 24 saatte +%20 gören | +%30 gören |
|---|---|---|---|
| hacim sinyal anındaki kadar güçlü | 526 | %56 | %32 |
| hacim sinyal anındaki kadar güçlü değil | 269 | %48 | %25 |
| hacim önceki saatin ≥3 katı | 388 | %52 | %28 |
| hacim önceki saatin ≥3 katı değil | 407 | %54 | %30 |
| hacim güçlü ve alıcı ≥%55 | 331 | %53 | %31 |
| hacim güçlü ve alıcı ≥%55 değil | 464 | %53 | %28 |

## Canlıda +%10'a ulaşanlar: satsak +%9,6; 'hacim sinyal anındaki kadar güçlüyse tut; stop +%8'e; hacim yarıya inince sat' olsaydı

| Coin | Sinyal (TR) | En yüksek | Bu kuralla | |
|---|---|---|---|---|
| AMP | 31.12 15:32 | %+25.55 | %+14.01 | sürüyor |
| SOMI | 31.12 04:09 | %+17.53 | %+7.60 | sürüyor |
| BANANAS31 | 31.12 03:18 | %+12.17 | %+9.61 | sürüyor |
| TURBO | 31.12 01:12 | %+41.43 | %+9.60 | sürüyor |
| SIGN | 31.12 01:12 | %+15.38 | %+7.60 | sürüyor |
| ATOM | 31.12 01:12 | %+10.95 | %+8.93 | sürüyor |
| ARKM | 30.12 23:39 | %+17.01 | %+9.60 | sürüyor |
| CTSI | 30.12 23:21 | %+14.69 | %+7.51 | sürüyor |
| ENJ | 30.12 21:17 | %+70.93 | %+9.60 | sürüyor |
| BARD | 30.12 19:18 | %+12.85 | %+9.60 | sürüyor |
| BLUR | 30.12 17:07 | %+12.36 | %+9.60 | sürüyor |
| C | 30.12 14:49 | %+14.71 | %+9.60 |  |
| BANANAS31 | 30.12 13:09 | %+17.93 | %+10.13 |  |
| MAGIC | 30.12 12:25 | %+16.21 | %+9.60 |  |
| OG | 30.12 12:16 | %+11.61 | %+9.60 |  |
| MAV | 30.12 11:40 | %+11.89 | %+9.60 |  |
| ZKC | 30.12 11:39 | %+13.53 | %+7.60 |  |
| TURBO | 30.12 11:39 | %+38.02 | %+9.60 |  |
| BERA | 30.12 11:32 | %+13.37 | %+4.11 |  |
| ARKM | 30.12 11:00 | %+27.56 | %+7.60 |  |
| ZAMA | 30.12 10:55 | %+32.89 | %+4.16 |  |
| SUPER | 30.12 10:49 | %+29.35 | %+15.51 |  |
| RED | 30.12 10:46 | %+96.99 | %+9.60 |  |
| PROVE | 30.12 10:34 | %+63.63 | %+20.84 |  |
| ZEN | 30.12 10:32 | %+13.52 | %+5.51 |  |
| ACT | 30.12 10:32 | %+11.73 | %+9.60 |  |
| SOMI | 30.12 08:19 | %+29.13 | %+7.15 |  |
| BIO | 30.12 08:17 | %+17.74 | %+7.60 |  |
| DASH | 30.12 08:11 | %+23.02 | %+10.77 |  |
| ZEC | 30.12 08:10 | %+16.33 | %+9.60 |  |
| HAEDAL | 30.12 07:54 | %+10.75 | %+7.60 |  |
| ROBO | 30.12 06:40 | %+16.10 | %+7.60 |  |
| COW | 30.12 06:22 | %+44.60 | %+9.60 |  |
| BANANA | 30.12 06:00 | %+96.66 | %+9.60 |  |
| STRK | 30.12 05:39 | %+25.28 | %+9.60 |  |
| ENJ | 30.12 05:03 | %+71.28 | %+13.03 |  |
| WIF | 29.12 20:18 | %+12.80 | %+9.54 |  |
| ZAMA | 29.12 20:03 | %+31.49 | %+9.60 |  |
| GENIUS | 29.12 19:56 | %+20.46 | %+9.60 |  |
| DASH | 29.12 19:18 | %+16.42 | %+10.96 |  |
| ZEC | 29.12 19:17 | %+12.91 | %+9.60 |  |
| MAV | 29.12 19:08 | %+22.14 | %+9.60 |  |
| HAEDAL | 29.12 18:58 | %+24.76 | %+7.60 |  |
| STRK | 29.12 17:30 | %+24.37 | %+8.72 |  |
| YB | 29.12 14:41 | %+45.28 | %+7.60 |  |
| FOGO | 29.12 12:17 | %+16.91 | %+7.60 |  |
| BANANA | 29.12 11:34 | %+153.41 | %+9.60 |  |
| EDEN | 29.12 10:26 | %+17.59 | %+7.60 |  |
| DIA | 29.12 09:19 | %+20.26 | %+7.60 |  |
| BANANA | 28.12 22:02 | %+34.32 | %+9.60 |  |
| DCR | 28.12 21:41 | %+15.22 | %+7.60 |  |
| BARD | 28.12 21:19 | %+10.80 | %+9.60 |  |
| FOGO | 28.12 20:02 | %+23.26 | %+7.35 |  |
| FRAX | 28.12 18:10 | %+49.91 | %+7.60 |  |
| HOLO | 28.12 13:39 | %+13.32 | %+7.60 |  |
| HOME | 28.12 11:49 | %+69.39 | %+7.60 |  |

<sub>112 sn · alım önerisi değildir</sub>