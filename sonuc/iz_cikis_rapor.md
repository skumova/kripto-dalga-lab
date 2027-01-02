# 🚪 Çıkış öğrenme: ilk sinyalden sonra ne zaman satmalı?

3,333 geçmiş sinyal, sonraki 24 saat dakika dakika · spec `47100bc78ef9` · masraf dahil

## Sessiz coinler — yeni model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (214 sinyal, son 45 gün): öğrenilen %-1.49 · şu anki kural %-1.18 → şu anki kural kalır
- Seçim (342 sinyal): öğrenilen %+0.56 · şu anki %-1.11
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+2.9 üstünü görüyor; tepe ortanca 2.2 saat sonra. +%5 gören %20, +%10 gören %7
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.56) · stop %4, en çok 24 saat (%+0.56) · stop %6, en çok 24 saat (%+0.48)

## Hareketli coinler — yeni model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (446 sinyal, son 45 gün): öğrenilen %-0.09 · şu anki kural %-0.09 → şu anki kural kalır
- Seçim (605 sinyal): öğrenilen %+0.30 · şu anki %+0.30
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+6.6 üstünü görüyor; tepe ortanca 5.3 saat sonra. +%5 gören %54, +%10 gören %33
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%+0.30) · stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%20, en çok 24 saat (%+0.29) · stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%+0.29)

## Sessiz coinler — bugünkü model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (238 sinyal, son 45 gün): öğrenilen %-1.25 · şu anki kural %-0.64 → şu anki kural kalır
- Seçim (406 sinyal): öğrenilen %+0.74 · şu anki %-1.23
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.3 üstünü görüyor; tepe ortanca 5.6 saat sonra. +%5 gören %27, +%10 gören %8
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.74) · stop %4, en çok 24 saat (%+0.52) · stop %6, en çok 24 saat (%+0.39)

## Hareketli coinler — bugünkü model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (465 sinyal, son 45 gün): öğrenilen %-0.51 · şu anki kural %-0.51 → şu anki kural kalır
- Seçim (617 sinyal): öğrenilen %+0.14 · şu anki %+0.14
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+6.1 üstünü görüyor; tepe ortanca 5.3 saat sonra. +%5 gören %54, +%10 gören %31
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%+0.14) · stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%20, en çok 24 saat (%+0.07) · stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%+0.05)

<sub>74 sn · alım önerisi değildir</sub>