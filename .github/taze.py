"""Zamanlanmış yedek koşu gerekli mi? Çıkış 0 = sonuç zaten taze (atla), 1 = çalış. Kullanım: TZ=Europe/Istanbul python3 .github/taze.py anlik|trend2_canli|sinav"""
import re, sys, datetime as dt
f = sys.argv[1]; now = dt.datetime.now()
try:
    if f == "anlik":
        g = re.search(r"(\d\d\.\d\d\.\d{4} \d\d:\d\d) TR", open("sonuc/anlik_rapor.md", encoding="utf-8").read(400)).group(1)
        taze = dt.timedelta(0) <= now - dt.datetime.strptime(g, "%d.%m.%Y %H:%M") < dt.timedelta(hours=3)
    elif f == "trend2_canli":
        g = re.search(r"\d\d\.\d\d\.\d{4}", open("sonuc/trend2_canli_son.md", encoding="utf-8").read(400)).group(0); taze = g == now.strftime("%d.%m.%Y")
    elif f == "sinav":
        g = open("sonuc/durum/ml_sinav_tarih.txt").read().strip(); taze = g == now.strftime("%Y-%m-%d")
    else: taze, g = False, "-"
except Exception as e: taze, g = False, repr(e)
print(f"{f}: son={g} taze={taze}"); sys.exit(0 if taze else 1)
