# 🚪 Çıkış öğrenme: ilk sinyalden sonra ne zaman satmalı?

3,673 geçmiş sinyal, sonraki 24 saat dakika dakika · spec `47100bc78ef9` · masraf dahil

## Sessiz coinler — yeni model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (215 sinyal, son 45 gün): öğrenilen %-1.41 · şu anki kural %-0.93 → şu anki kural kalır
- Seçim (339 sinyal): öğrenilen %+0.44 · şu anki %-1.27
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.2 üstünü görüyor; tepe ortanca 4.3 saat sonra. +%5 gören %21, +%10 gören %7
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.44) · stop %4, en çok 24 saat (%+0.38) · stop %6, en çok 24 saat (%+0.32)

## Hareketli coinler — yeni model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (616 sinyal, son 45 gün): öğrenilen %+0.86 · şu anki kural %+0.86 → şu anki kural kalır
- Seçim (791 sinyal): öğrenilen %-0.28 · şu anki %-0.28
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+8.4 üstünü görüyor; tepe ortanca 2.6 saat sonra. +%5 gören %61, +%10 gören %48
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%-0.28) · stop %4, hedef +%10, en çok 24 saat (%-0.28) · stop %3, hedef +%10, en çok 24 saat (%-0.31)

## Sessiz coinler — bugünkü model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (234 sinyal, son 45 gün): öğrenilen %-1.20 · şu anki kural %-0.59 → şu anki kural kalır
- Seçim (404 sinyal): öğrenilen %+0.77 · şu anki %-1.11
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.3 üstünü görüyor; tepe ortanca 5.8 saat sonra. +%5 gören %27, +%10 gören %8
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.77) · stop %4, en çok 24 saat (%+0.56) · stop %6, en çok 24 saat (%+0.43)

## Hareketli coinler — bugünkü model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (470 sinyal, son 45 gün): öğrenilen %-0.11 · şu anki kural %-0.11 → şu anki kural kalır
- Seçim (604 sinyal): öğrenilen %+0.09 · şu anki %+0.09
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+6.4 üstünü görüyor; tepe ortanca 4.8 saat sonra. +%5 gören %54, +%10 gören %33
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%+0.09) · stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%20, en çok 24 saat (%+0.04) · stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%+0.03)

<sub>92 sn · alım önerisi değildir</sub>