# KDL-v2 (fonlama) geliştirme — ❌ hiçbir hipotez geçmedi

Spec v2 hash `5728ecf146a3` · 2021-01-01 → 2023-12-31 · fonlamalı coin/gün ort. 68 · H6 sinyal günü 148 (tüm veri)
Saklı sınav **açılmadı** (veri 2024-01-20'de kesildi).

### H4_FUNDING_NEGATIF — Short yığılması: 3 günlük toplam fonlama < 0 ve kesitin en düşük %10'u (fonlaması olan evren coinleri içinde)
**Karar: ❌ ELENDİ** · etiket: **BOĞA-ODAKLI** · kümülatif BH q = 0.9459

- ✅ İşlem ≥ 150
- ❌ Excess > 0 ve kümülatif BH q ≤ 0.05 (v1+v2 = 6 test)
- ❌ Net R > 0 (maliyet sonrası)
- ❌ İki yarıda excess > 0 ve net R > 0
- ❌ En iyi 10 gün hariç net R > 0
- ❌ Portföy son > 1 ve maks. düşüş > %-35

| | İşlem | Net R ort. | Kazanma | Rastgele R | Excess | t |
|---|---|---|---|---|---|---|
| Tümü | 1885 | -0.043 | 40% | -0.026 | -0.018 | -0.85 |
| 1. yarı | 941 | -0.033 | 41% | -0.028 | -0.005 | +0.19 |
| 2. yarı | 944 | -0.053 | 39% | -0.023 | -0.030 | -1.35 |
| BTC DÜŞÜŞ | 859 | -0.070 | 41% | -0.066 | -0.004 | +0.19 |
| BTC NÖTR | 350 | -0.016 | 43% | +0.004 | -0.020 | -1.31 |
| BTC YÜKSELİŞ | 676 | -0.023 | 37% | +0.011 | -0.034 | -0.64 |
| 2021 | 564 | +0.033 | 42% | +0.060 | -0.027 | -0.63 |
| 2022 | 791 | -0.119 | 40% | -0.111 | -0.008 | -0.03 |
| 2023 | 530 | -0.011 | 38% | +0.011 | -0.021 | -0.69 |

En iyi 10 gün hariç net R: **-0.070** · Portföy (5 pozisyon, %1 risk): son **0.70×**, yıllık **%-11.1**, maks. düşüş **%-54.9**, alınan 984 · yıllar: 2021 %+15, 2022 %-38, 2023 %+1, 2024 %-2

### H5_SPOT_LIDERLI — Kaldıraçsız yükseliş: 7 günlük getiri kesitin ilk %20'si VE 3 günlük fonlama kesit medyanının altında (yükselişi kaldıraç değil spot alım taşıyor)
**Karar: ❌ ELENDİ** · etiket: **BOĞA-ODAKLI** · kümülatif BH q = 0.4544

- ✅ İşlem ≥ 150
- ❌ Excess > 0 ve kümülatif BH q ≤ 0.05 (v1+v2 = 6 test)
- ❌ Net R > 0 (maliyet sonrası)
- ❌ İki yarıda excess > 0 ve net R > 0
- ❌ En iyi 10 gün hariç net R > 0
- ❌ Portföy son > 1 ve maks. düşüş > %-35

| | İşlem | Net R ort. | Kazanma | Rastgele R | Excess | t |
|---|---|---|---|---|---|---|
| Tümü | 3516 | -0.007 | 43% | -0.019 | +0.012 | +1.26 |
| 1. yarı | 1754 | +0.040 | 45% | +0.027 | +0.013 | +0.84 |
| 2. yarı | 1762 | -0.054 | 40% | -0.065 | +0.011 | +0.95 |
| BTC DÜŞÜŞ | 1317 | -0.074 | 42% | -0.083 | +0.009 | +0.28 |
| BTC NÖTR | 491 | +0.048 | 48% | +0.047 | +0.000 | +0.44 |
| BTC YÜKSELİŞ | 1708 | +0.028 | 42% | +0.010 | +0.017 | +1.22 |
| 2021 | 1374 | +0.080 | 47% | +0.056 | +0.024 | +1.26 |
| 2022 | 1189 | -0.130 | 39% | -0.139 | +0.009 | +0.17 |
| 2023 | 953 | +0.018 | 42% | +0.021 | -0.002 | +0.52 |

En iyi 10 gün hariç net R: **-0.031** · Portföy (5 pozisyon, %1 risk): son **0.98×**, yıllık **%-0.6**, maks. düşüş **%-52.8**, alınan 1104 · yıllar: 2021 %+36, 2022 %-33, 2023 %+7, 2024 %-0

### H6_PIYASA_FUNDING — Piyasa zamanlaması: evrendeki coinlerin 3 günlük fonlama MEDYANI < 0 (piyasa geneli short yığılması) → en likit 20 coinlik eşit ağırlıklı sepet
**Karar: ❌ ELENDİ** · etiket: **TÜM-REJİM** · kümülatif BH q = 0.4544

- ❌ İşlem ≥ 150
- ❌ Excess > 0 ve kümülatif BH q ≤ 0.05 (v1+v2 = 6 test)
- ✅ Net R > 0 (maliyet sonrası)
- ❌ İki yarıda excess > 0 ve net R > 0
- ❌ En iyi 10 gün hariç net R > 0
- ✅ Portföy son > 1 ve maks. düşüş > %-35

| | İşlem | Net R ort. | Kazanma | Rastgele R | Excess | t |
|---|---|---|---|---|---|---|
| Tümü | 44 | +0.081 | 48% | +0.003 | +0.078 | +1.03 |
| 1. yarı | 22 | -0.020 | 36% | -0.002 | -0.018 | -0.16 |
| 2. yarı | 22 | +0.182 | 59% | +0.007 | +0.175 | +1.71 |
| BTC DÜŞÜŞ | 34 | +0.081 | 50% | +0.005 | +0.076 | +0.88 |
| BTC NÖTR | 7 | -0.012 | 43% | -0.003 | -0.009 | -0.05 |
| BTC YÜKSELİŞ | 3 | +0.298 | 33% | -0.007 | +0.306 | +0.86 |
| 2021 | 6 | +0.170 | 50% | -0.003 | +0.172 | +0.64 |
| 2022 | 31 | +0.036 | 45% | +0.007 | +0.029 | +0.34 |
| 2023 | 7 | +0.207 | 57% | -0.012 | +0.218 | +0.98 |

En iyi 10 gün hariç net R: **-0.124** · Portföy (5 pozisyon, %1 risk): son **1.04×**, yıllık **%1.5**, maks. düşüş **%-2.4**, alınan 44 · yıllar: 2021 %+1, 2022 %+1, 2023 %+2
