# 🚪 Çıkış öğrenme: ilk sinyalden sonra ne zaman satmalı?

3,412 geçmiş sinyal, sonraki 24 saat dakika dakika · spec `47100bc78ef9` · masraf dahil

## Sessiz coinler — yeni model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (234 sinyal, son 45 gün): öğrenilen %-0.95 · şu anki kural %-0.52 → şu anki kural kalır
- Seçim (401 sinyal): öğrenilen %+0.78 · şu anki %-1.11
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.7 üstünü görüyor; tepe ortanca 6.4 saat sonra. +%5 gören %28, +%10 gören %7
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.78) · stop %4, en çok 24 saat (%+0.57) · stop %6, en çok 24 saat (%+0.42)

## Hareketli coinler — yeni model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (466 sinyal, son 45 gün): öğrenilen %+0.11 · şu anki kural %+0.11 → şu anki kural kalır
- Seçim (605 sinyal): öğrenilen %+0.09 · şu anki %+0.09
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+5.6 üstünü görüyor; tepe ortanca 4.8 saat sonra. +%5 gören %52, +%10 gören %30
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%+0.09) · stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%20, en çok 24 saat (%+0.04) · stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%+0.02)

## Sessiz coinler — bugünkü model

- Öğrenilen kural: **stop %3, en çok 24 saat**
- Sınav (234 sinyal, son 45 gün): öğrenilen %-0.95 · şu anki kural %-0.52 → şu anki kural kalır
- Seçim (401 sinyal): öğrenilen %+0.78 · şu anki %-1.11
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+3.7 üstünü görüyor; tepe ortanca 6.4 saat sonra. +%5 gören %28, +%10 gören %7
- Seçimde en iyi 3: stop %3, en çok 24 saat (%+0.78) · stop %4, en çok 24 saat (%+0.57) · stop %6, en çok 24 saat (%+0.42)

## Hareketli coinler — bugünkü model

- Öğrenilen kural: **stop %6, hedef +%10, en çok 24 saat**
- Sınav (466 sinyal, son 45 gün): öğrenilen %+0.11 · şu anki kural %+0.11 → şu anki kural kalır
- Seçim (605 sinyal): öğrenilen %+0.09 · şu anki %+0.09
- Tepe: sinyallerin yarısı ilk fiyatın en çok %+5.6 üstünü görüyor; tepe ortanca 4.8 saat sonra. +%5 gören %52, +%10 gören %30
- Seçimde en iyi 3: stop %6, hedef +%10, en çok 24 saat (%+0.09) · stop %6, +%8 sonrası tepeden %2 geri çekilince, hedef +%20, en çok 24 saat (%+0.04) · stop %6, +%8 sonrası tepeden %2 geri çekilince, en çok 24 saat (%+0.02)

<sub>45 sn · alım önerisi değildir</sub>