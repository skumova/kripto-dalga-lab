# KESİŞME örnek kartları (turuncu mumunun kapanışındaki durum) — HİPOTEZ TOPLAMA, kanıt değil
Akış: Sertan iyi + kötü örnek ekler → her birine aynı kart → ortak noktalar → yeni spec + onay → tüm coinlerde test → geçerse tarama.
SAR = 0,02/0,02/0,2 (kendi hesabımız) · TSI grafikten okundu (yaklaşık).

| | STRK 1G 17.09.26 | STRAX 4S 10.08.26 | INIT 1G 20.05.26 |
|---|---|---|---|
| Sonuç | iyi: 24 günde +%336 | geç iyi: önce −%6,5, 5 hafta sonra +%54 | kötü: 7 günde −%21, 70 günde −%44; asıl yükseliş Ağustos sonunda |
| SAR | fiyatın üstünde (3 mum) | üstünde (5 mum) | üstünde (8 mum) |
| Fiyat / SMA20 | +%2,7 | −%0,3 | −%9,7 |
| SMA20 / SMA50 | +%7,5 | +%0,3 | +%5,5 |
| Son 20 mum | +%17,5 | −%0,1 | −%6,6 |
| 50 mumluk aralıktaki yeri | %56 | %43 | %27 |
| Son 5 mumun boyu / 50 mum ort. | 0,95 | 0,94 | 0,64 |
| TSI | okunmadı | ≈ −0,3, düşüyor | ≈ −0,65, dipten dönüyor |

- INIT, H1 (hacim 0,8M$), H2 (yeşil mum), H3 (SMA20>SMA50) ve uzun yeşil evre (91 mum) şartlarının hepsini geçti ve yine düştü.
- Aday H5: turuncu kapanışında fiyat SMA20'nin belirgin altında olmamalı. n=3, sınanmadı.
- INIT'te ~26.08 "Silver Cross" (kapanış 0,0547) sonrası tepe 0,395 (11.11); turuncudan ~98 gün sonra, yani KESİŞME'ye yazılamaz. Aynı grafikteki Mart ve Nisan Silver Cross'larından büyük yükseliş gelmedi.

## Toplu kart: 23 günlük turuncu (24.12.2026, Sertan'ın 13 grafiği + önceki örnekler)
tepe = 90 mumda en yüksek artış %, net = test işlem kuralıyla % (None: testten hariç tutulan örnek; −1: ölçülmedi). Hesap: kesisme/ornek_kartlari.py
```
sinyal            tepe    net | c/20  20/50  son20  son5  yer%  20lik egim n
STRK 17.09.26      336   None |  +2.7  +7.5  +17.5  +0.3   69  +1.8  51
MAGIC 09.08.26     293   None |  -0.0  -1.8   -2.3  +3.0   36  -0.4  51
PUMP 29.07.26      265   None |  +5.5 +11.3  +26.1  +1.7   72  +5.9  50
ENA 18.08.26       256   47.1 |  -4.7  +4.1   +6.0  -3.7   53  -0.2  50
MMT 01.09.26       108   11.4 |  -6.6  -4.4  -14.7  -2.5    5  -5.5  50
EGLD 06.08.26      106   43.8 |  -2.5  +1.2  -14.1  +4.9   32  -3.9  50
CRV 06.08.26        94   12.3 |  +2.9  +0.6   -1.6  +7.2   75  -1.3  50
LDO 07.07.26        63   13.5 | +18.2  -8.2  +12.4 +20.6   61  +0.9  51
LDO 05.06.26        60   26.5 | -21.6  -9.3  -27.0 -21.2    0  -6.0  51
LDO 14.07.26        52   10.7 | +19.5  -1.1  +31.2 +11.3   92  +4.5  51
JST 30.01.23        37   13.1 |  +3.4 +10.7  +19.6  -0.4   72  +6.5  51
CYBER 06.08.26      34   None |  -0.8  -6.3   -6.3  +4.7   21  -2.7  50
CRV 22.05.26        26  -25.5 |  -8.1  +6.3   -3.8  -0.8   27  +0.2  50
MAGIC 04.06.26      14   None | -15.1  -7.0  -22.9 -13.2    0  -5.7  51
MAGIC 04.05.26      14   None |  -0.4  +5.4   +7.2  +1.7   61  +1.1  51
SAPIEN 03.09.26     11  -22.9 |  +0.7  -0.1   +3.2  -1.4   51  +0.2  51
CYBER 14.06.26      11   None | -10.7 -16.1  -24.7  +2.6    9  -7.6  50
AUDIO 29.09.25       9  -13.9 |  -9.8  -4.0  -13.1  -5.1    4  -3.0  50
INIT 20.05.26        5  -25.5 |  -9.7  +5.5   -6.6  -3.8   26  -1.9  51
WLFI 30.10.26        4   None |  -8.3  -2.2  -12.1  -5.3    0  -2.0  50
TIA 19.09.25         3   None |  -0.3  -1.1   +3.7  -3.6   32  +1.0  50
HOT 02.10.25         2  -14.8 |  +0.2  -3.1   -8.7  +7.0   43  -2.7  51
TIA 09.06.26        -1   None | -15.9  -0.5  -20.6  -3.6   14  -5.0  51
iyi: tepe>=50 10 12 {'c/20': np.float64(0.71), '20/50': np.float64(0.54), 'son20': np.float64(0.63), 'son5': np.float64(0.68), 'yer': np.float64(0.72), 'egim': np.float64(0.57)}
iyi: tepe>=30 12 10 {'c/20': np.float64(0.77), '20/50': np.float64(0.57), 'son20': np.float64(0.69), 'son5': np.float64(0.72), 'yer': np.float64(0.75), 'egim': np.float64(0.62)}
29.07-17.09 penceresi iyi 7 / 9  disi 3 / 13
```
- EN GÜÇLÜ AYIRICI DÖNEM: 29.07-17.09.2026 içinde 7/9 iyi (tepe ≥ %50), dışında 3/13.
- İkinci: fiyatın SMA20'ye yeri (AUC 0,71). SMA20>SMA50 (H3) 0,54 = ayırmıyor.
- SAR yönü ayırmıyor: ENA, EGLD, CRV 08.26, MMT, STRK iyi ama SAR üstte; SAPIEN kötü ama SAR altta.
- Hacim ve yeşil süresi ayırmıyor: INIT, HOT, AUDIO, SAPIEN <1M$ ve kötü; ENA, MMT, PUMP >7M$ ve iyi. Yeşil süresi iyi: 1-120, kötü: 1-91 mum.
- WLFI ~28.06.26 etiketi göstergenin çizilmeye başladığı ilk mumda: sinyal sayılmaz. MMT ve SAPIEN etiketleri de çizgilerin başlamasından birkaç gün sonra.
- ARK 4S 14.11 ve 19.11: 90 mumda +%5 ve +%1 (kötü). 15.12 pump'ı turuncudan ~26 gün sonra.
- Taslak KESİŞME-v2 (ONAY BEKLİYOR): 1G; turuncudan sonraki 30 mumda piyasa kapısı açık (coinlerin yarısından fazlası kendi SMA50'si üstünde) + kapanış SMA20 üstünde → giriş. Kontrol: aynı gün, benzer hacimli rastgele coin; ayrıca kapının tek başına getirisi ölçülür.
