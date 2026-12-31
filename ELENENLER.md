# ⛔ ELENENLER — tekrar denenmeyecek stratejiler

Bu repoda dürüst testi (ön-kayıtlı kurallar, maliyet dahil, delist olmuş coinler dahil, saklı dönem) geçemeyen stratejiler. Kodları repodan silindi; git geçmişinde duruyor. Spec hash'leri `elenenler.json`'da: `elenen_kontrol.py` bu ayarlarla bir araştırma koşusunu başlatmaz.

**Kural:** Aynı fikrin parametresi oynanmış hâli ancak (1) buradaki neden okunduktan, (2) yeni bir ön-kayıt yazıldıktan ve (3) Sertan onay verdikten sonra denenir.

| Tarih | Strateji | Spec | Neden elendi |
|---|---|---|---|
| 2026-12-14 | KDL-v1 (H1 BANKER-K, H2 RS-BTC, H3 KAPİTÜLASYON) | `94326708a2de` | Geliştirme 2021-23: hiçbir hipotez excess>0 & BH q≤0,05 kapısını geçemedi. |
| 2026-12-14 | KDL-v2 (fonlama: H4 FUNDING_NEGATIF, H5, H6) | `b3a85daaa8d3` | Geliştirme 2021-23: kümülatif BH q≈0,95; net R negatif. |
| 2026-12-14 | KTS-v1 (T1/T2/T3, hedef oynaklık %40) | `ff0b97ffa396` | Geliştirme: en kötü yıl −%20,1 (kapı −%20). Yerine KTS-v2 (risk %30) geçti ve saklı sınavı geçti. |
| 2026-12-20 | GİL-v1 (ML coin sıralaması) | `570873bd9e53` | İlk-5 işlem başı net −0,10R (kapı ≥ +0,05R). Sıralama evrenden iyi ama mutlak kâr yok. |
| 2026-12-20 | GİL-v3 | `5cd761930dce` | İlk-5 net −0,063R (kapı ≥ +0,05R). |
| 2026-12-21 | TURNUVA-v1 (78 teknik/order-flow/faktör sinyali) | `3b04cb73ac4c` | Geliştirmeyi geçen sinyal yok (t ≥ 3,3 çoklu test kapısı). |
| 2026-12-21 | TURNUVA-v2 TREND_DIP (trendde aşırı satım alımı) | `98f19ddff5f2` | Geliştirme −0,044R, saklı sınav −0,040R; kasa simülasyonu −%35/yıl. |
| 2026-12-11 | KGİ-Lab Faz 1 (gün içi 144 varyant: CAPIT, LEAD-LAG, XS-MOM, VOL-SQZ, FLOW, VWAP-MR, SESSION, TREND-PB) | `colab:spec_faz1` | 5 pozisyonlu portföyde 2022 ve 2023 tüm adaylarda zarar; maks. düşüş −%42…−%95. Kazanç Nisan–Mayıs 2021'e sıkışık. |
| 2026-12-14 | KYT v1 (4H kurulum tarayıcısı: breakout-retest, sweep-reclaim) | `repo-silindi` | Backtest başarısız; repo silindi. |
| 2026-12-23 | Canlı liste: 1H trend geri çekilme | `canli-liste:1H_trend_geri_cekilme` | Canlı karne 16-23.12: 321 plan, %34 kazanan, ort. −0,35R (maliyet dahil); 2,5 yıllık testte t −3,5. |
| 2026-12-23 | Canlı liste: 15 dk vur-kaç | `canli-liste:15m_vur_kac` | Canlı karne: 99 plan, %28 kazanan, ort. −0,53R. |
| 2026-12-23 | Canlı liste: 1H gün içi | `canli-liste:1H_gun_ici` | Canlı karne: 56 plan, %20 kazanan, ort. −0,66R. |
| 2026-12-23 | Canlı liste: 4H swing (⭐ olmayan) | `canli-liste:4H_swing` | Canlı karne: 38 plan, %37 kazanan, ort. −0,22R. (4H ⭐ alt türü +0,53R ile izlemede kalıyor.) |
| 2026-12-23 | Canlı liste: Momentum lideri | `canli-liste:momentum_lideri` | Canlı karne: 9 plan, %0 kazanan, −1,05R; ileri testte evrene göre −1,1 puan, kötü sonuç oranı %21,5. |
| 2026-12-23 | Olay: Binance spot listeleme sonrası alım | `c638f77e25d2` | 2021-26, 518 olay, giriş listelemeden 1 saat sonra: 72 saatte ort. net −%5,9, %30 kazanan, t −3,6 (anlamlı NEGATİF); BTC düşüşteyken −%5,7. Listeleme sonrası fiyat sistematik olarak düşüyor. |
| 2026-12-23 | Olay: vadeli açılış sonrası spot alım | `c638f77e25d2` | 166 olay: 72 saatte ort. net −%2,7, %33 kazanan, t −1,3; iki dönemde de negatif. |
| 2026-12-23 | Telegram: Lookonchain akıllı para alımı | `65e870a7261a` | 622 olay (2024-08→), 15 dk giriş/24 saat: ort. net +%0,54, medyan −%0,48, %45 kazanan, t 0,8 — anlamsız; 72 saatte eksi. |
| 2026-12-23 | Telegram: Binance duyurusunda anılan coin | `65e870a7261a` | 2.545 olay, 15 dk/24 saat: ort. net −%1,32, t −4,6 (anlamlı NEGATİF); BTC düşüşünde −%2,1. |
| 2026-12-23 | Telegram: haber kanallarında anılan coin (WatcherGuru, Wu Blockchain, Cointelegraph) | `65e870a7261a` | 4.793 olay, 15 dk/24 saat: ort. net −%1,20, t −5,2 (anlamlı NEGATİF); 5/15/60 dk girişleri arasında fark yok. |
| 2026-12-23 | Pump erken yakalama (1m hacim patlaması + kırılım, herkese açık veri) | `7502812d290a` | 17.421 tetik, 590 coin (delist dahil), 1 dk giriş/15 dk tutma: ort. net −%0,62, %31 kazanan, t −13,2; hiçbir giriş/tutma kombinasyonu artıda değil, BTC düşüşünde daha kötü. |
| 2026-12-24 | KESİŞME-v1 (ULUDAG LRC yeşil→turuncu; 1S/4S/1G; T0, T1, T2) | `363202655eee` | 9 testin 9'u kapıyı geçemedi (727 coin, delist dahil). Kontrole farkın en iyi t'si 1,1 (gereken 2,8). 1G T2: net +%2,84, rastgele +%1,82. 4S T2 rastgeleden anlamlı KÖTÜ (fark −%1,32, t −2,6). 1S her varyant net eksi. Düşük hacim alt grubu (1G T1 <2M$) da kapandı: kazancın tamamı 4 aydan, kalan 55 işlem net −%0,67. |
| 2026-12-27 | HACIM-GRUP-v1 (4H ⭐ kuralı, dört hacim grubu) | `031cce451d30` | 19.296 işlem, 550 coin: her hacim grubunda net eksi (≥10M −%1,30; 2–10M −%0,46; 0,5–2M −%0,34; 0,1–0,5M −%0,86). Rastgeleden iyi ama masrafı yenemiyor. |
| 2026-12-27 | REJIM-CIKIS-v1 (4H ⭐ + BTC trendi/piyasa genişliği, iz süren çıkış; 6 deneme) | `e46933218895` | Hiçbiri geliştirmeyi geçemedi. En iyisi iki koşul birden + hedefli çıkış: −%0,16 (t −2,7); saklı +%0,34 (t −0,3). |
| 2026-12-27 | SEPET-TREND-v1 (en likit 10/30 coin günlük trend sepeti; 4 deneme) | `fa501f412b62` | Geliştirme −%8…−%27, saklı −%5…+%1. Aynı dönemde 30 coin al-tut −%84. |
| 2026-12-27 | BENZERLIK-v1 (patlama öncesi benzerlik, hemen alım; 2 deneme) | `60c1e936ccc8` | %20+ yükseleni yakalama 4 kat (saklı %27 / taban %7) ama net −%1,06…−%1,37: aynı coinler düşüşte de sert. Yönü bilmiyor. Puan izleme listesi olarak v2'de denendi. |
| 2026-12-27 | BENZERLIK-v2 (izleme listesi + yukarı kırılım onayı; 4 deneme) | `4f3accd60aac` | Kırılımla alım daha KÖTÜ: net −%1,1…−%2,7, liste dışındakinden de geri. Bu coinlerde kırılımlar geri veriliyor. |
| 2026-12-27 | BENZERLIK-v3 (izleme listesi + ani düşüşte limit alım; 2 deneme) | `df6025e8a349` | −%6 limit: %55 kazanan ama net −%0,51; saklı −%0,52. −%10 limit: −%0,58; saklı −%0,05. Yeni veri birikmeden bu aileden test yok. |
| 2026-12-27 | GRAFIK-BENZER-v1 (geçmiş grafik eşleştirme, ilk 5) | `c8039147f174` | 24 saat net −%0,78, %40 kazanan. Hareketin büyüklüğünü söylüyor, yönünü söylemiyor. |
| 2026-12-27 | IPUCU-v1 (ani patlama öncesi saatlik izler, ilk 3 alım) | `71f386d59dcd` | Patlamayı yakalama saklıda %28,5 (taban %1,4) ama net −%1,53, %30 kazanan. Alım değil, oynaklık uyarısı olarak kullanılabilir. |
| 2026-12-27 | VADELI-YON-v1 (vadeli pozisyonla yön ayırma) | `4c865017322a` | 5.195 saklı sinyal: en iyi dilim net −%0,91, aylık t −3,1, artı ay 1/6. Sıra korelasyonu +0,038 zayıf; masrafı karşılamıyor. |
| 2026-12-27 | PARITE-IZ-v1 (TRY/USDC/BTC/FDUSD paritelerinde ayak izi) | `311e27d4f9cc` | 503 coin, 1183 ek parite: yakalama artmadı (saklı %28,6→%28,1; sessizlikte %1,8→%1,7). Yön: en iyi dilim net −%0,58, artı ay 0/6. Pariteler aynı dakikada birlikte hareket ediyor. |
| 2026-12-28 | ZINCIR-AKIS-v1 (Binance cüzdanından büyük çıkışta alım, 24s/72s; 2 deneme) | `6a77080e2981` | 10,5 milyon transfer, 200 coin: saklı net −%0,96 / −%1,43, kontrolden kötü. Bilgi: büyük girişten sonra patlama yarı yarıya seyrek. |
| 2026-12-28 | DAKIKA-IZ-v1 (patlamadan önceki dakikalarda iz, alarmla alım) | `a8ce3a403ef8` | İz gerçek (10 dk önce AUC 0,75; 5 dk 0,80; saklı) ama patlama 1.706 sessiz saatte 1: günde 100 alarmda isabet %2,6, net −%0,63; günde 20 alarmda net −%1,18. |
| 2026-12-28 | DAKIKA-IZ-v2 (hareketli coinlerde dakikalık izle alım) | `7320891f646e` | İz daha güçlü (saklı, 10 dk önce 0,82); günde 100 alarmda isabet %29 ama net −%1,26, günde 500'de −%0,71: bu coinler boş çıkınca daha sert düşüyor. |
| 2026-12-28 | KADEME-v1 (+%10/15/20'de ana parayı ya da yarısını çek, kalanı bırak) | `4363bb03eadf` | 18 kademeli seçenek 1.071 sinyalde: hiçbiri +%10'da hepsini satmayı iki dönemde birden geçemedi (ana para çek: −%0,02 / +%0,11; hepsi: +%0,08 / +%0,11). |
| 2026-12-28 | GECMIS-v1 (merdiven kalıbı: sıçramalarını koruyan, 7 günde ≥%20, hacim ≥1,5 kat; ve zemin şartı) | `dfe81029471a` | Merdiven: önceki 5 ay −%2,46 (101), son 45 gün +%2,43 (41). Zemin iyi: −%0,70 (370) / +%3,70 (48). İkisi de iki dönemde birden tutmadı. |
| 2026-12-28 | ONCESI-v1 (tutan/tutmayan sinyali önceki 24 saatten ayıran 16 özellikli model) | `4c712bb95f12` | Üst yarı −%1,54 / +%0,25, alt yarı +%1,04 / +%0,03; ayırma 0,51. Tek tutarlı iz: önceki 3 saatte hacim artışı (0,55 / 0,55; şansla olma ihtimali %9), tek başına kural değil. |
| 2026-12-29 | EDEN-IZI-v1 (24s tepesi + alıcı ≥%70 + 5/8 yükselen saat + öncesi sakin) | `3b5151d0fa6a` | Hareketli grupta 1.079 sinyalin yalnız 10'unda görüldü (7 + 3), değerlendirilemedi. Gevşek hali (tepe + alıcı) −%4,38 / −%0,88. |
| 2026-12-29 | ALFA-CIKIS-v1 (Alpha: stop %8, +%20 sonrası tepeden %20) | `e4acee2e16a0` | Seçim +%1,06, sınav −%0,97 (bugünkü kural −%0,73); 33 kuralın hepsi sınavda ekside. |
| 2026-12-29 | ATES-v1 (5 dk ateşleme + kesişim puanı ile giriş) | `0bbe9cccdf7b` | Kesişim puanı ≥4: devam oranı %37-39 (hepsi %18-23) ama işlem ortalaması seçimde −1,45, sınavda −1,08; stop %6 ile −1,16 / −1,06. |
| 2026-12-29 | ATES-1DK-v1 (1-2-3 dakikalık başlangıç tetikleri) | `ebc77b6baff3` | 90 birleşimin en iyisi (3 dk +%2, hacim artıyor, ayda ≥3 sıçrama; stop %6 hedef %10): seçim +%0,01, sınav −%0,05, en iyi 3 coin hariç −%0,80. |
| 2026-12-30 | GUNLUK-DIRENC-v1 (günlük direnci hacimle kırınca al) | `67b2d4a58918` | Kırılım + hacim ≥3 kat +%20 şansını 24 saatte %2,4'ten %21-28'e çıkarıyor, ama 96 birleşimin en iyisi seçimde −%0,57, sınavda −%2,75; kıranların %77'si 7 günde −%10 da görüyor. |
| 2026-12-30 | DBS-v1 (referans mum tepesi + magicma üstü) | `53f27a2f73a7` | SMA9/34 kesişim mumu tepesi + SMA121/134 üstü. 30 günde +%50 görme %19-27 (rastgele %13-15), ama 40 birleşimin hepsi seçimde ekside; en iyisi −%0,68 / −%0,48, rastgele girişten farksız. |
| 2026-12-30 | DBS-v2 (yeni direncin ilk hacimli kırılışı) | `13346f32464e` | Yeni direncin ilk hacimli kırılışı. Seçimde en iyi (günlük, dönüşte giriş, hacim ≥1,5, magicma üstü) +%2,95, sınavda −%0,88. 240 birleşimden 2'si iki dönemde artıda; biri DBS-ILERI-v1 olarak yalnız ileri testte izlenir. |
| 2026-12-30 | DBS-v3 (direnç + magicma üst üste) | `f9b3774744ca` | Günlük direnç + magicma üst üste kırılış. Seçimde en iyi (fark ≤%3, hacim ≥1,5) +%0,13, sınav +%0,50, en iyi 3 coin hariç −%0,41. Üst üste olmayan kırılıştan iki dönemde de iyi; DBS-ILERI-v2 olarak yalnız ileri testte. |
| 2026-12-30 | DBS-v2b (düzeltilmiş referans: ilk hacimli kırılış) | `51e93e9f0182` | Seçimde en iyi +%4,37, sınav −%0,77. Günlük, hacim ≥3, magicma üstü, 3 kat risk hedefi +%2,09 / +%1,62 → DBS-ILERI-v1 ileri testte sürüyor. |
| 2026-12-30 | DBS-v3b (düzeltilmiş referans: direnç + magicma üst üste) | `2b88ee5d3974` | Fark ≤%5, hacim ≥1,5: seçim −%2,31, sınav +%0,36. v3'teki +%2,64 yanlış referanstan geliyordu. İleri testte yalnız gözlem. |
| 2026-12-30 | DBS-GIRIS-v1 (en iyi giriş yeri/zamanı) | `8d9fbb4c4daf` | 11 giriş × 3 yer × 5 çıkış. Seçimde en iyi (kapanışın %5 altına limit, 3 risk hedef) +%4,13, sınav +%0,38, en iyi 3 coin hariç −%0,28. Kapıda/anında/saatlik girişler zayıf; günlük kapanış ve geri dönüş daha iyi. Aday: DBS-ILERI-v3. |
| 2026-12-30 | IVME-v1 (sinyalden sonra hacim ivmesiyle giriş) | `c89a7aed2173` | 72 birleşim. Bilgi güçlü (hacim ivmelenince sonraki 24 saatte +%10 görme %16'dan %39-44'e), işlem zararda: seçimde en iyi (5 dk, ivme, stop %6 hedef %10) −%0,22, sınav −%0,62, en iyi 3 coin hariç −%1,23. Etiket ve alarm olarak canlıda: IVME-ILERI-v1. |
| 2026-12-30 | IVME-CIKIS-v1 (hacim sürdükçe çıkma) | `28e11798bcf9` | 2.996 ani çıkış, 12 birleşim. Hacim sürdükçe tutmak çok yükselenlerde (%30+) ortalamayı +%3,4'ten +%6-14'e çıkarıyor ama toplamda canlı kuraldan kötü (seçim en iyi −%0,87'ye karşı −%0,79; sınav −%1,02'ye karşı −%0,78). Çıkış kuralı değişmedi; tekrar uyarı bilgi olarak canlıda. |
| 2026-12-30 | CIKIS-AKILLI-v1 (uyarlanabilir ve öğrenen çıkışlar) | `3fd64a50b160` | 21 çıkış (oynaklığa göre, zamana göre, parçalı, BTC'ye göre, öğrenen). Sinyal rastgeleden iyi (60 dk'da +%5: %13'e karşı %0-2) ama seçimde en iyi çıkış −%0,34, sınav −%0,40, canlı −%0,30. Hareketli coinlerde %6/%10 ve 30 dk kuralı üç dönemde de hafif artıda → HAREKETLI-30DK-v1 ileri sınavı. |
| 2026-12-31 | KACINCI-IZ-v1 (24 saatte 3+ iz veren coine gir) | `b267f8f830f2` | 60 gün, 6.000 rastgele coin-gün, 2.126 iz. Sıra arttıkça hareket büyüyor: 24 saatte +%10 görme %15 (1.) → %31 (3.) → %58 (6+), ama −%5 görme de %37 → %79. 3+ iz, stop %6 hedef %10, yön başı %0,20: ilk 30 gün −%0,70, son 30 gün +%0,55, en iyi 3 coin hariç −%0,22. Ayrıca ⚡ hareketli coinlerin ilk izi bu bağımsız örnekte −%0,02 / −%0,98: CIKIS-AKILLI alt grup bulgusu desteklenmedi. |
| 2026-12-31 | KOVALAMA-v1 (hızlı mumu ele / bekle) | `c2a06c736356` | 988+668 arşiv, 332 canlı sinyal; 14 kural. 5 dk'da hızlı yükselmiş sinyalleri elemek, geri çekilme ya da teyit beklemek ortalamayı anlamlı değiştirmiyor (en iyi eleme: −%0,11/+%0,07/+%1,70; hemen: −%0,16/+%0,07/+%1,69). 10 dk içinde stop oranı ise %0-2'den %18-37'ye çıkıyor. Risk düzeni olarak ≥%6'da 5 dk teyit listeye giriş kuralı yapıldı. |
| 2026-12-31 | HEDEF-UZAT-v1 (+%10'da satma, stopu yükselt) | `b0751f9138fa` | 1.654 arşiv + 216 canlı sinyal, +%10'a ulaşan 795; 32 birleşim. En iyisi (hacim güçlüyse tut, stop +%8, hacim yarıya inince sat) +%9,80/+%8,89/+%9,04, +%10'da satmak +%9,60; sınavda üstünlük güveni %3. +%10'da hacim güçlü olanların %56'sı, zayıf olanların %48'i +%20 gördü: fark küçük. |
| 2026-12-28 | IZ-KIRILIM-v1 (hareketli coinlerde 3+10 günlük kırılım şartı) | `a18ea94af701` | Son 45 gün +%1,20 ama önceki 5 ay −%1,05: iki dönemde birden tutmadı. |

## Canlıda olan (geçti / izlemede)

| Sistem | Durum |
|---|---|
| **KTS-v2** (BTC/ETH trend + oynaklık + VIX) | ✅ Saklı sınavı geçti (2024-01 → 2026-11: yıllık +%15,1, maks. düşüş −%18,7). Kilitli: `kilit/trend2_kilit.json`. |
| GİL-v2 (ML coin sıralaması) | 🧪 Gölge mod. 4 aylık saklı sınavı geçti; canlı sınav sürüyor. |
| Canlı alım listesi: yalnız **4H swing ⭐** | 🧪 İleri test (canlı karne 16-23.12: 51 plan, %65 kazanan, +0,53R — tek haftalık veri). 4H trend geri çekilme planları (+0,18R) detay raporda izlemede. Bir kural ≥30 sonuçlanmış planda ort. R ≤ 0 olursa buraya eklenir. |
