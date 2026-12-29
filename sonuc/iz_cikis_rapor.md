# 🚪 Çıkış öğrenme: ilk sinyalden sonra ne zaman satmalı?

3,869 geçmiş sinyal, sonraki 24 saat dakika dakika · spec `47100bc78ef9` · masraf dahil

## Sessiz coinler — yeni model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (237 sinyal, son 45 gün): öğrenilen %-0.99 · şu anki kural %-0.39 → şu anki kural kalır
- Seçim (403 sinyal): öğrenilen %+0.78 · şu anki %-1.10
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.5 üstünü görüyor; tepe ortanca 5.5 saat sonra. +%5 gören %29, +%10 gören %7
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.78) · stop %4, en çok 24 saat (%+0.56) · stop %6, en çok 24 saat (%+0.46)

## Hareketli coinler — yeni model

- Öğrenilen kural: **stop %4, hedef +%12, en çok 24 saat**
- Sınav (638 sinyal, son 45 gün): öğrenilen %-0.54 · şu anki kural %-0.06 → şu anki kural kalır
- Seçim (874 sinyal): öğrenilen %+0.24 · şu anki %-0.06
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+7.5 üstünü görüyor; tepe ortanca 2.3 saat sonra. +%5 gören %61, +%10 gören %43
- Seçimde en iyi 3: stop %4, hedef +%12, en çok 24 saat (%+0.24) · stop %4, hedef +%10, en çok 24 saat (%+0.09) · stop %3, hedef +%10, en çok 24 saat (%+0.06)

## Sessiz coinler — bugünkü model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (236 sinyal, son 45 gün): öğrenilen %-1.06 · şu anki kural %-0.52 → şu anki kural kalır
- Seçim (402 sinyal): öğrenilen %+0.68 · şu anki %-1.27
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.5 üstünü görüyor; tepe ortanca 5.6 saat sonra. +%5 gören %28, +%10 gören %7
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.68) · stop %4, en çok 24 saat (%+0.46) · stop %6, en çok 24 saat (%+0.33)

## Hareketli coinler — bugünkü model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (463 sinyal, son 45 gün): öğrenilen %+0.02 · şu anki kural %+0.02 → şu anki kural kalır
- Seçim (616 sinyal): öğrenilen %+0.03 · şu anki %+0.03
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+6.4 üstünü görüyor; tepe ortanca 5.0 saat sonra. +%5 gören %54, +%10 gören %33
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%+0.03) · stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%20, en çok 24 saat (%-0.02) · stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%-0.04)

<sub>117 sn · alım önerisi değildir</sub>