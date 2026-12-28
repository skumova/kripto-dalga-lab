# Tutan ve tutmayan sinyaller, sinyalden önce farklı mıydı?

1071 geçmiş ilk sinyal (hareketli) · 532 tanesi +%10'a ulaştı · spec `4c712bb95f12` · masraf dahil

## Tek tek farklar

| Sinyalden önce | Tutan (ortanca) | Tutmayan (ortanca) | Ayırma 5 ay | Ayırma 45 gün | |
|---|---|---|---|---|---|
| önceki 3 saatte hacim artışı | 2.15 | 1.59 | 0.55 | 0.55 | ✅ |
| son 15 dakikadaki yükseliş | 0.0282 | 0.0328 | 0.46 | 0.41 |  |
| 24 saatlik tepeden beri geçen süre (saat) | 1.58 | 3.77 | 0.47 | 0.43 |  |
| önceki 3 saatte alıcı payı | 0.526 | 0.516 | 0.55 | 0.53 |  |
| sıkışma (3 saat / 24 saat dalga) | 0.496 | 0.444 | 0.53 | 0.53 |  |
| önceki 3 saatin dalga genişliği | 0.0852 | 0.0809 | 0.54 | 0.51 |  |
| önceki 3 saatin tepesini aşma | 0.00787 | 0.00983 | 0.49 | 0.44 |  |
| önceki 24 saatin en sert 1 saatlik çıkışı | 0.0762 | 0.0806 | 0.49 | 0.48 |  |
| ondan önceki 3 saatte fiyat | 0.0396 | 0.0323 | 0.55 | 0.51 |  |
| yükselen saat sayısı (son 8) | 5 | 5 | 0.50 | 0.55 |  |
| son 15 dk alıcı payı | 0.573 | 0.573 | 0.48 | 0.50 |  |
| son 15 dk hacim patlaması | 5.93 | 5.87 | 0.52 | 0.50 |  |
| 24 saatlik tepeye uzaklık | -0.0136 | -0.0171 | 0.53 | 0.49 |  |
| ondan önceki 24 saatte fiyat | 0.0745 | 0.073 | 0.52 | 0.49 |  |
| 24 saatlik dipten yükseklik | 0.149 | 0.16 | 0.52 | 0.47 |  |
| ortalama işlem büyüklüğü artışı (3 saat) | 1.06 | 1.05 | 0.47 | 0.54 |  |

İki dönemde de aynı yönde ayıran: **1** · rastgele olsaydı ortalama 0.1 beklenirdi (şansla 1+ olma ihtimali %9)

<sub>Ayırma: 0,50 = hiç fark yok, 1,00 = kusursuz</sub>

## Hepsi birlikte

| Dönem | Puan | Sinyal | Net/işlem | +%10'a ulaşan |
|---|---|---|---|---|
| önceki 5 ay | üst yarı | 303 | %-1.54 | %24 |
| önceki 5 ay | alt yarı | 302 | %+1.04 | %34 |
| önceki 5 ay | en iyi %20 | 121 | %-0.46 | %32 |
| son 45 gün | üst yarı | 204 | %+0.25 | %34 |
| son 45 gün | alt yarı | 262 | %+0.03 | %26 |
| son 45 gün | en iyi %20 | 92 | %-1.96 | %27 |

Birlikte ayırma: 5 ay 0.51, 45 gün 0.51

## Karar: geçmedi

## Bugünkü sinyaller (sinyal anındaki hal)

| Coin | Saat | Gördüğü tepe | Puan sırası | 3s önce | 24s önce | 3s hacim | 24s dipten | En sert 1s çıkış |
|---|---|---|---|---|---|---|---|---|
| FRAX | 18:10 | %+34 | %89 | %+4.2 | %+11.3 | ×3.1 | %+14 | %+4 |
| HOME | 11:49 | %+30 | %25 | %+0.9 | %+25.9 | ×0.7 | %+34 | %+13 |
| BANK | 12:34 | %+22 | %81 | %+8.5 | %+17.6 | ×4.3 | %+22 | %+8 |
| HOLO | 13:39 | %+13 | %28 | %+5.4 | %+8.5 | ×0.8 | %+20 | %+14 |
| BEL | 17:49 | %+9 | %4 | %-3.2 | %+8.1 | ×0.5 | %+17 | %+12 |
| MEME | 17:17 | %+5 | %89 | %+6.6 | %+4.3 | ×6.7 | %+12 | %+5 |
| INIT | 17:39 | %+5 | %29 | %+1.2 | %+6.4 | ×0.8 | %+20 | %+6 |
| DIA | 16:17 | %+4 | %87 | %+9.0 | %+6.8 | ×3.2 | %+13 | %+5 |
| PREDICT | 14:17 | %+4 | %85 | %+4.8 | %+4.1 | ×3.2 | %+8 | %+4 |
| HYPER | 14:17 | %+2 | %38 | %+2.1 | %+6.5 | ×1.5 | %+16 | %+4 |
| FOGO | 20:02 | %+2 | %87 | %+6.0 | %+1.6 | ×2.9 | %+14 | %+4 |
| ZRO | 14:19 | %+0 | %6 | %+0.2 | %-11.0 | ×1.2 | %+6 | %+3 |
| SAGA | 14:24 | %+0 | %3 | %+0.0 | %-7.0 | ×0.6 | %+5 | %+1 |

<sub>97 sn · alım önerisi değildir</sub>