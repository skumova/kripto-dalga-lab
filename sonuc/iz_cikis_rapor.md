# 🚪 Çıkış öğrenme: ilk sinyalden sonra ne zaman satmalı?

3,392 geçmiş sinyal, sonraki 24 saat dakika dakika · spec `47100bc78ef9` · masraf dahil

## Sessiz coinler — yeni model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (229 sinyal, son 45 gün): öğrenilen %-1.06 · şu anki kural %-0.46 → şu anki kural kalır
- Seçim (399 sinyal): öğrenilen %+0.50 · şu anki %-1.17
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.9 üstünü görüyor; tepe ortanca 4.7 saat sonra. +%5 gören %30, +%10 gören %9
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.50) · stop %4, en çok 24 saat (%+0.23) · stop %6, en çok 24 saat (%+0.04)

## Hareketli coinler — yeni model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (459 sinyal, son 45 gün): öğrenilen %-0.59 · şu anki kural %-0.59 → şu anki kural kalır
- Seçim (596 sinyal): öğrenilen %+0.11 · şu anki %+0.11
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+4.7 üstünü görüyor; tepe ortanca 4.8 saat sonra. +%5 gören %50, +%10 gören %30
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%+0.11) · stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%8, en çok 24 saat (%+0.09) · stop %6, hedef +%8, en çok 24 saat (%+0.09)

## Sessiz coinler — bugünkü model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (232 sinyal, son 45 gün): öğrenilen %-1.13 · şu anki kural %-0.51 → şu anki kural kalır
- Seçim (404 sinyal): öğrenilen %+0.77 · şu anki %-1.11
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.7 üstünü görüyor; tepe ortanca 6.2 saat sonra. +%5 gören %28, +%10 gören %7
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.77) · stop %4, en çok 24 saat (%+0.56) · stop %6, en çok 24 saat (%+0.43)

## Hareketli coinler — bugünkü model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (466 sinyal, son 45 gün): öğrenilen %+0.08 · şu anki kural %+0.08 → şu anki kural kalır
- Seçim (607 sinyal): öğrenilen %+0.04 · şu anki %+0.04
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+6.8 üstünü görüyor; tepe ortanca 5.3 saat sonra. +%5 gören %56, +%10 gören %34
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%+0.04) · stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%20, en çok 24 saat (%-0.02) · stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%-0.03)

<sub>59 sn · alım önerisi değildir</sub>