"""TELEGRAM-v1: etkili/izleme Telegram kanallarındaki coin anmalarının getirisi.
python -m olay.telegram topla     # son mesajlar (2 saatte bir, ileriye dönük)
python -m olay.telegram gecmis    # 2023'ten bugüne geçmiş + olay testi
KDL_SAHTE=1 python -m olay.telegram   # öz test (ayrıştırma + değerlendirme)"""
import os, sys, re, json, time, hashlib, math
import numpy as np, pandas as pd, requests
from html import unescape

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK)
from olay.kripto import aylik_1h, t_kume, rejim_btc, STABIL  # noqa: E402

SP_YOL = os.path.join(KOK, "spec_telegram.json"); SP = json.load(open(SP_YOL, encoding="utf-8"))
SP_HASH = hashlib.sha256(open(SP_YOL, "rb").read()).hexdigest()[:12]
SONUC = os.environ.get("KDL_SONUC", os.path.join(KOK, "sonuc")); OUT = f"{SONUC}/sosyal"; os.makedirs(OUT, exist_ok=True)
MESAJ = f"{OUT}/telegram_mesaj.csv"
KANAL_YOL = f"{OUT}/telegram_kanallar.json"   # dinamik kanal havuzu (canlı)
BAS, BIT = (pd.Timestamp(x) for x in SP["donem"])
UA = {"User-Agent": "Mozilla/5.0 (kdl telegram arsivi)"}
ALIM = re.compile(r"\b(buy|bought|buying|accumulat\w*|withdr\w*|long(ed)?|added|adds)\b", re.I)
SATIS = re.compile(r"\b(sold|sell\w*|dump\w*|deposit\w*|short\w*|loss)\b", re.I)
BORSA = re.compile(r"from #?(binance|coinbase|okx|okex|bybit|kraken|bitfinex|kucoin|htx|huobi|gate\.?io|bitget)\b.*?to (an )?unknown", re.I)
BAG = re.compile(r'https?://t\.me/(?:s/)?([A-Za-z][A-Za-z0-9_]{4,31})(?=[/"?])')   # yönlendirme kaynağı ve kanal bağlantıları
BAG_HARIC = {"share", "joinchat", "addstickers", "proxy", "iv", "setlanguage", "login", "socks", "addlist", "boost", "contact"}
MSG = re.compile(r'data-post="[^/]+/(\d+)".*?<time datetime="([^"]+)"', re.S)


def sayfa(kanal, once=None):
    r = requests.get(f"https://t.me/s/{kanal}", params={"before": once} if once else None, headers=UA, timeout=30)
    r.raise_for_status(); html = r.text; out = []
    for blok in html.split('class="tgme_widget_message_wrap')[1:]:
        m = MSG.search(blok)
        if not m: continue
        tm = re.search(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blok, re.S)
        metin = unescape(re.sub(r"<[^>]+>", " ", tm.group(1))) if tm else ""
        bag = sorted({h for h in BAG.findall(blok) if h.lower() != kanal.lower() and h.lower() not in BAG_HARIC})
        out.append({"kanal": kanal, "id": int(m.group(1)), "zaman_utc": pd.Timestamp(m.group(2)).tz_convert("UTC").tz_localize(None),
                    "metin": re.sub(r"\s+", " ", metin).strip()[:300], "bag": ",".join(bag[:5])})
    return out


BITIS = time.time() + 60 * float(os.environ.get("KDL_SURE_DK", "115"))   # toplama süresi tavanı (iş zaman aşımından önce ölçüme geç)


def _ilerleme(metin):
    print(metin, flush=True)
    open(f"{SONUC}/telegram_ilerleme.log", "a").write(f"{pd.Timestamp.now('UTC'):%H:%M:%S} {metin}\n")


def kanal_cek(kanal, dur_id=None, dur_zaman=None, maks_sayfa=4000, once=None):
    """Geriye doğru sayfa sayfa; her 25 sayfada diske yazar ve ilerleme düşer (kesilirse kaldığı yerden devam).
    Üst üste 6 hata (ör. Telegram 429 sınırı) ya da süre tavanı → kanalı bırakır."""
    tum, hata, n = [], 0, 0
    while n < maks_sayfa and time.time() < BITIS:
        try:
            s = sayfa(kanal, once); hata = 0
        except (UnicodeError, TypeError, ValueError, KeyError, AttributeError) as e:
            _ilerleme(f"{kanal}: kod hatası, kanal bırakıldı — {type(e).__name__}: {str(e)[:120]}")   # ağ dışı hata: beklemek çözmez
            break
        except Exception as e:  # noqa: BLE001
            hata += 1
            bekle = 10 * hata
            ra = getattr(getattr(e, "response", None), "headers", {}) or {}
            if "Retry-After" in ra:
                bekle = max(bekle, min(300, int(float(ra["Retry-After"]))))
            _ilerleme(f"{kanal}: hata {hata}/6 — {type(e).__name__}: {str(e)[:120]} · {bekle} sn bekleniyor")
            if hata >= 6: break
            time.sleep(bekle); continue
        n += 1
        if not s: break
        tum += s; en_eski = min(s, key=lambda x: x["id"])
        if n % 25 == 0:
            kaydet(tum); tum = []
            _ilerleme(f"{kanal}: {n} sayfa · en eski {en_eski['zaman_utc']:%Y-%m-%d}")
        if (dur_id and en_eski["id"] <= dur_id) or (dur_zaman is not None and en_eski["zaman_utc"] < dur_zaman): break
        if once == en_eski["id"]: break
        once = en_eski["id"]; time.sleep(1.0)
    kaydet(tum)
    return n


def kaydet(satir):
    if not satir: return 0
    yeni = pd.DataFrame(satir); eski = pd.read_csv(MESAJ) if os.path.exists(MESAJ) else pd.DataFrame()
    d = pd.concat([eski, yeni]).drop_duplicates(["kanal", "id"]).sort_values(["kanal", "id"])
    d.to_csv(MESAJ, index=False); return len(d) - len(eski)


AK = SP["aktiflik"]


def aktiflik(M, simdi=None):
    """Kanal başına: son mesaj, son 30 günde mesaj sayısı, aktif mi (spec kuralı)."""
    simdi = simdi or pd.Timestamp.now("UTC").tz_localize(None)
    if not len(M): return pd.DataFrame(columns=["son", "ay", "aktif"])
    z = pd.to_datetime(M["zaman_utc"], format="mixed")
    T = pd.DataFrame({"son": z.groupby(M["kanal"]).max(), "ay": (z >= simdi - pd.Timedelta(days=30)).groupby(M["kanal"]).sum()})
    T["aktif"] = (T.son >= simdi - pd.Timedelta(days=AK["son_mesaj_gun"])) & (T.ay >= AK["ay_mesaj_min"])
    return T.sort_values("ay", ascending=False)


def havuz_oku():
    H = json.load(open(KANAL_YOL, encoding="utf-8")) if os.path.exists(KANAL_YOL) else {}
    H.setdefault("havuz", {}); H.setdefault("reddedilen", []); H.setdefault("takip", [])
    for k, g in SP["kanallar"].items():
        H["havuz"].setdefault(k, g)
    return H


def aday_degerlendir(kanal, B):
    """Aday kanal: herkese açık önizleme + ilk sayfada coin anma oranı + 30 günlük tahmini mesaj hızı."""
    try:
        s = sayfa(kanal)
    except Exception:  # noqa: BLE001
        return None
    if len(s) < 5: return None
    oran = np.mean([bool(semboller(x["metin"], B)) for x in s])
    z = sorted(x["zaman_utc"] for x in s); gun = max((z[-1] - z[0]).total_seconds() / 86400, 0.05)
    yeni = (pd.Timestamp.now("UTC").tz_localize(None) - z[-1]) <= pd.Timedelta(days=AK["son_mesaj_gun"])
    return {"oran": float(oran), "ay_tahmin": len(s) / gun * 30, "yeni": bool(yeni), "mesaj": s}


def topla():
    """Canlı toplayıcı (2 saatte bir): havuz → aday keşfi → en aktif kanalları seç → yeni mesajları indir."""
    eski = pd.read_csv(MESAJ) if os.path.exists(MESAJ) else pd.DataFrame(columns=["kanal", "id", "zaman_utc", "metin", "bag"])
    H = havuz_oku(); B = bazlar()
    # 1) keşif: takip edilen kanalların yönlendirme/bağlantılarından en sık geçen yeni adaylar
    if "bag" in eski.columns and len(eski):
        son = eski[pd.to_datetime(eski.zaman_utc, format="mixed") >= pd.Timestamp.now("UTC").tz_localize(None) - pd.Timedelta(days=60)]
        sayac = pd.Series([h for b in son["bag"].dropna() for h in str(b).split(",") if h]).value_counts()
        bilinen = {k.lower() for k in H["havuz"]} | {k.lower() for k in H["reddedilen"]}
        adaylar = [h for h in sayac.index if h.lower() not in bilinen][: AK["aday_kontrol_kosu_basina"]]
        for h in adaylar:
            d = aday_degerlendir(h, B)
            if d and d["oran"] >= AK["coin_orani_min"] and d["yeni"]:
                H["havuz"][h] = "HABER"; kaydet(d["mesaj"])
                print(f"  yeni aday kanal havuza girdi: {h} (coin oranı %{d['oran'] * 100:.0f}, ~{d['ay_tahmin']:.0f} mesaj/ay)")
            else:
                H["reddedilen"].append(h)
            time.sleep(1.0)
    # 2) havuzdaki her kanaldan yeni mesajlar (takipte olmayanlar yalnız 1 sayfa: aktiflik ölçümü için)
    eski = pd.read_csv(MESAJ) if os.path.exists(MESAJ) else eski
    son_id = eski.groupby("kanal")["id"].max().to_dict() if len(eski) else {}
    takip = set(H["takip"]) or set(SP["kanallar"])
    n = 0
    for k in H["havuz"]:
        n += kanal_cek(k, dur_id=son_id.get(k), maks_sayfa=(5 if son_id.get(k) else 1) if k in takip else 1)
    # 3) seçim: aktif kanallar, 30 günlük mesaja göre en aktif N (aktif çekirdek kanallar her zaman içeride)
    M = pd.read_csv(MESAJ); A = aktiflik(M[M.kanal.isin(H["havuz"])]); aktif = A[A.aktif]
    cekirdek = [k for k in SP["kanallar"] if k in aktif.index]
    digerleri = [k for k in aktif.index if k not in cekirdek]
    H["takip"] = (cekirdek + digerleri)[: max(AK["takip_sayisi"], len(cekirdek))]
    H["guncelleme"] = f"{pd.Timestamp.now('UTC'):%Y-%m-%dT%H:%M}Z"
    H["durum"] = {k: {"son": f"{r.son:%Y-%m-%d %H:%M}", "ay": int(r.ay), "aktif": bool(r.aktif)} for k, r in A.iterrows()}
    H["reddedilen"] = sorted(set(H["reddedilen"]))[-500:]
    json.dump(H, open(KANAL_YOL, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("telegram: indirilen sayfa", n, "· takip:", H["takip"])


def bazlar():
    yol = f"{OUT}/binance_bazlar.csv"
    if os.path.exists(yol): return set(pd.read_csv(yol)["baz"])
    from lab.veri import s3_liste
    on, _ = s3_liste("data/spot/monthly/klines/")
    B = sorted({p.split("/")[-2][:-4] for p in on if p.split("/")[-2].endswith("USDT")} - STABIL - {"BTC", "ETH", ""})
    pd.DataFrame({"baz": B}).to_csv(yol, index=False); return set(B)


YAYGIN = {"THE", "FOR", "AND", "ARE", "YOU", "ALL", "NOT", "NEW", "NOW", "ONE", "CAN", "GET", "BUY", "OUT", "HOT", "TOP", "BIG", "USD", "WHY",
          "HOW", "WHO", "ANY", "OWN", "DAY", "WIN", "PAY", "GAS", "LOW", "HIGH", "FREE", "JUST", "LIKE", "MOON", "HOLD", "SELL", "AI", "IT", "IS",
          "ON", "UP", "GO", "OR", "SO", "TA", "ME", "BE", "US", "UK", "EU", "CEO", "SEC", "ETF", "FED", "CPI", "GDP", "IN", "AT", "TO", "OF", "BY",
          "AN", "AS", "IF", "NO", "WE", "MY", "DO", "WILL", "LIST", "OPEN", "LIVE", "NEWS", "TRUMP", "API", "VIP", "APR", "APY", "NFT", "DEX", "CEX"}


def semboller(metin, B):
    etiket = set(re.findall(r"[$#]([A-Za-z][A-Za-z0-9]{1,11})\b", metin))
    buyuk = set(re.findall(r"\b([A-Z][A-Z0-9]{2,9})\b", metin))
    return sorted(({e.upper() for e in etiket} | buyuk) & B - YAYGIN)


GRUP = dict(SP["kanallar"])   # gecmis()/topla() havuzdaki yeni kanalları (HABER) buna ekler


def olaylari_cikar(M, B):
    R = []
    for _, m in M.iterrows():
        grup = GRUP.get(m.kanal); metin = str(m.metin)
        for s in semboller(metin, B):
            if grup == "AKILLI_PARA" and ALIM.search(metin) and not SATIS.search(metin): tur = "AKILLI_PARA_ALIM"
            elif grup == "BALINA" and BORSA.search(metin): tur = "BALINA_BORSADAN_CEKIS"
            elif grup == "BINANCE_DUYURU": tur = "BINANCE_DUYURU"
            elif grup == "HABER": tur = "HABER_ANMA"
            else: continue
            R.append({"tur": tur, "coin": s + "USDT", "t": pd.Timestamp(m.zaman_utc)})
    R = pd.DataFrame(R)
    if not len(R): return R
    R = R.sort_values("t"); keep, son = [], {}
    for i, r in R.iterrows():
        k = (r.tur, r.coin)
        if k not in son or (r.t - son[k]) > pd.Timedelta(hours=72): keep.append(i)
        son[k] = r.t if k not in son or (r.t - son[k]) > pd.Timedelta(hours=72) else son[k]
    R = R.loc[keep]
    return R[(R.t >= BAS) & (R.t <= BIT)].reset_index(drop=True)


def dakika_fiyat(coin, t, gecikmeler):
    """Mesajdan d dakika sonraki 1m mumun açılışı (data.binance.vision günlük 1m dosyaları)."""
    from lab.veri import al, ARSIV
    import io, zipfile
    out, gunler = {}, sorted({(t + pd.Timedelta(minutes=d)).strftime("%Y-%m-%d") for d in gecikmeler})
    parca = []
    for g in gunler:
        r = al(f"{ARSIV}/data/spot/daily/klines/{coin}/1m/{coin}-1m-{g}.zip")
        if r is None: continue
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            d = pd.read_csv(z.open(z.namelist()[0]), header=None)
        if not str(d.iat[0, 0]).strip().isdigit(): d = d.iloc[1:]
        tt = d.iloc[:, 0].astype("int64"); tt = np.where(tt > 10 ** 14, tt // 1000, tt)
        parca.append(pd.Series(d.iloc[:, 1].astype(float).values, index=pd.to_datetime(tt, unit="ms")))
    if not parca: return out
    o = pd.concat(parca).sort_index()
    for d in gecikmeler:
        hedef = (t + pd.Timedelta(minutes=d)).ceil("min"); i = o.index.searchsorted(hedef)
        if i < len(o) and o.index[i] - hedef <= pd.Timedelta(minutes=5): out[d] = (o.index[i], float(o.iloc[i]))
    return out


def olc_hepsi(R):
    btc = aylik_1h("spot", "BTCUSDT", [str(p) for p in pd.period_range(BAS - pd.Timedelta(days=40), BIT + pd.Timedelta(days=40), freq="M")])
    from concurrent.futures import ThreadPoolExecutor  # noqa: PLC0415
    gruplar = list(R.groupby([R.coin, R.t.dt.to_period("M")]))
    _ilerleme(f"ölçüm: {len(R)} olay · {len(gruplar)} coin-ay için saatlik veri indiriliyor (12 paralel)")
    def indir(anahtar):
        coin, ay = anahtar
        try: return aylik_1h("spot", coin, [str(ay), str(ay + 1)])
        except Exception: return None  # noqa: BLE001
    out = []
    with ThreadPoolExecutor(12) as ex:
        for i, (((coin, ay), g), S) in enumerate(zip(gruplar, ex.map(indir, [k for k, _ in gruplar])), 1):
            if i % 200 == 0: _ilerleme(f"ölçüm: saatlik veri {i}/{len(gruplar)}")
            if S is None or not len(S): continue
            for _, r in g.iterrows():
                out.append((r, coin, S))
    _ilerleme(f"ölçüm: {len(out)} olay için dakikalık giriş fiyatları alınıyor")
    G = SP["giris_gecikme_dk"]
    def bir(x):
        r, coin, S = x
        try: dk = dakika_fiyat(coin, r.t, G)
        except Exception: return None
        sat = {"tur": r.tur, "coin": coin, "t": r.t}
        for d, (tg, pin) in dk.items():
            for h in SP["ufuklar_saat"]:
                ct = tg + pd.Timedelta(hours=h); s2 = S.loc[tg.floor("h"):ct]
                if len(s2) < h * 0.8 or s2.index[-1] < ct - pd.Timedelta(hours=2): continue
                sat[f"r{h}_{d}"] = s2["c"].iloc[-1] / pin - 1
                b = btc.loc[tg.floor("h"):ct]; sat[f"b{h}_{d}"] = b["c"].iloc[-1] / b["o"].iloc[0] - 1 if len(b) else np.nan
        return sat if len(sat) > 3 else None
    with ThreadPoolExecutor(12) as ex: X = [x for x in ex.map(bir, out) if x]
    _ilerleme(f"ölçüm bitti: {len(X)} olay ölçüldü")
    return pd.DataFrame(X)


def degerlendir(X, dusus):
    out = []
    for tur, g in X.groupby("tur"):
      for dk in SP["giris_gecikme_dk"]:
        for h in SP["ufuklar_saat"]:
            if f"r{h}_{dk}" not in g: continue
            x = g.dropna(subset=[f"r{h}_{dk}"]).copy()
            if not len(x): continue
            c = SP["maliyet_taraf"]; x["net"] = (1 + x[f"r{h}_{dk}"]) * (1 - c) / (1 + c) - 1; x["fazla"] = x.net - x[f"b{h}_{dk}"].fillna(0)
            x["gun"] = pd.to_datetime(x.t).dt.floor("D"); x["dusus"] = x.gun.map(dusus).fillna(False).astype(bool)
            d = x[x.dusus]; y1, y2 = x[x.gun < "2025-01-01"], x[x.gun >= "2025-01-01"]; t = t_kume(x.net, x.gun)
            out.append({"tur": tur, "gecikme_dk": dk, "ufuk_s": h, "birincil": h == SP["birincil_ufuk_saat"] and dk == SP["birincil_gecikme_dk"], "n": len(x), "ort_net_%": 100 * x.net.mean(),
                        "medyan_%": 100 * x.net.median(), "kazanan_%": 100 * (x.net > 0).mean(), "t": t, "fazla_btc_%": 100 * x.fazla.mean(),
                        "dusus_n": len(d), "dusus_ort_%": 100 * d.net.mean() if len(d) else np.nan,
                        "y1_%": 100 * y1.net.mean() if len(y1) else np.nan, "y2_%": 100 * y2.net.mean() if len(y2) else np.nan,
                        "p": 0.5 * math.erfc(t / np.sqrt(2)) if np.isfinite(t) else 1.0})
    T = pd.DataFrame(out); B = T[T.birincil].copy(); p = B.p.to_numpy(); o = np.argsort(p)
    q = np.minimum.accumulate((p[o] * len(p) / (np.arange(len(p)) + 1))[::-1])[::-1]; B.loc[B.index[o], "q"] = np.minimum(q, 1); T["q"] = B["q"]
    K = SP["kapilar"]
    T["GECTI"] = (T.birincil & (T.n >= K["n_min"]) & (T["ort_net_%"] > 0) & (T.t >= K["t_min_gun_kumeli"]) & (T.q <= K["bh_q"])
                  & (T.dusus_n >= K["dusus_n_min"]) & (T["dusus_ort_%"] > 0) & (T["y1_%"] > 0) & (T["y2_%"] > 0))
    return T


def rapor(T, M):
    ad = {"AKILLI_PARA_ALIM": "Lookonchain akıllı para alımı", "BALINA_BORSADAN_CEKIS": "Whale Alert borsadan çekiş",
          "BINANCE_DUYURU": "Binance duyurusunda anılan coin", "HABER_ANMA": "Haber kanallarında anılan coin"}
    L = [f"# 📣 Telegram olay testi ({SP['surum']})", "", f"Spec `{SP_HASH}` · {SP['donem'][0]} → {SP['donem'][1]} · {len(M):,} mesaj · giriş: mesajdan 5 / 15 / 60 dk sonra (1 dakikalık mum) · maliyet dahil", "",
         "Kullanılan aktif kanallar (veri başlangıcı): " + " · ".join(f"{k} ({pd.to_datetime(g.zaman_utc, format="mixed").min():%Y-%m})" for k, g in M.groupby("kanal")), ""]
    for tur, a in ad.items():
        g = T[T.tur == tur]
        if not len(g): L += [f"## {a} — olay yok", ""]; continue
        b = g[g.birincil].iloc[0]
        L += [f"## {a} — {'✅ GEÇTİ (canlı ileri teste)' if b.GECTI else '❌ GEÇMEDİ (ELENENLER)'}", "",
              "| Giriş | Tutma | Olay | Ort. net | Medyan | Kazanan | t | BTC'ye göre | BTC düşüşteyken (n) | 2023-24 | 2025-26 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for _, r in g.iterrows():
            v = "**" if r.birincil else ""
            L.append(f"| {v}{r.gecikme_dk} dk{v} | {v}{r.ufuk_s} saat{v} | {r.n} | %{r['ort_net_%']:+.2f} | %{r['medyan_%']:+.2f} | %{r['kazanan_%']:.0f} | {r.t:+.2f} | %{r['fazla_btc_%']:+.2f} | %{r['dusus_ort_%']:+.2f} ({r.dusus_n}) | %{r['y1_%']:+.2f} | %{r['y2_%']:+.2f} |")
        L.append("")
    L += ["_Geçme şartı (ön-kayıt, birincil: 15 dk sonra giriş, 24 saat tutma): ≥40 olay · ort. net > 0 · gün-kümeli t ≥ 2 · BH q ≤ 0,05 · BTC düşüşteyken de > 0 (≥10) · iki yarıda > 0._"]
    return "\n".join(L)


def gecmis():
    from elenen_kontrol import kontrol; kontrol(SP_HASH, SP["surum"])
    eski = pd.read_csv(MESAJ) if os.path.exists(MESAJ) else pd.DataFrame(columns=["kanal", "id", "zaman_utc"])
    eksik = []
    for k in SP["kanallar"]:
        ek = eski[eski.kanal == k] if len(eski) else eski
        ilk = pd.to_datetime(ek["zaman_utc"]).min() if len(ek) else None
        if ilk is not None and pd.notna(ilk) and ilk <= BAS: continue
        if time.time() >= BITIS:
            eksik.append(k); continue
        bas_id = int(ek["id"].min()) if len(ek) else None        # önceki koşudan kaldığı yer
        _ilerleme(f"{k} başladı" + (f" (kaldığı yer: {ilk:%Y-%m-%d})" if bas_id else ""))
        kanal_cek(k, dur_zaman=BAS, once=bas_id)
        son = pd.read_csv(MESAJ) if os.path.exists(MESAJ) else eski
        sk = pd.to_datetime(son[son.kanal == k]["zaman_utc"]).min() if len(son) else None
        if sk is None or pd.isna(sk) or sk > BAS + pd.Timedelta(days=7):
            eksik.append(k)
        _ilerleme(f"{k} bitti · en eski {sk if sk is None or pd.isna(sk) else f'{sk:%Y-%m-%d}'}")
    if eksik:
        _ilerleme(f"eksik kanallar (dönem başına inilemedi): {eksik} — ölçüm eldeki veriyle yapılıyor, bir sonraki koşu kaldığı yerden devam eder")
    if not os.path.exists(MESAJ):
        raise SystemExit("⛔ Telegram'dan hiç mesaj alınamadı (sonuc/sosyal/telegram_mesaj.csv oluşmadı) — ayrıntı: sonuc/telegram_ilerleme.log")
    M = pd.read_csv(MESAJ); B = bazlar()
    A = aktiflik(M); aktif = list(A[A.aktif].index)
    _ilerleme("kanal aktifliği: " + " · ".join(f"{k} {int(r.ay)}/ay son {r.son:%Y-%m-%d}{'' if r.aktif else ' ✗'}" for k, r in A.iterrows()))
    _ilerleme(f"testte kullanılan aktif kanallar: {aktif}")
    for k in aktif: GRUP.setdefault(k, "HABER")
    M = M[M.kanal.isin(aktif)]
    R = olaylari_cikar(M, B); print("olaylar:", R.tur.value_counts().to_dict(), flush=True)
    X = olc_hepsi(R); X.to_csv(f"{SONUC}/telegram_olcum.csv", index=False)
    T = degerlendir(X, rejim_btc()); T.to_csv(f"{SONUC}/telegram_sonuc.csv", index=False)
    md = rapor(T, M); open(f"{SONUC}/telegram_rapor.md", "w").write(md); print(md)
    open("baslik.txt", "w").write("📣 Telegram olay testi: " + ", ".join(f"{t} {'✅' if g else '❌'}" for t, g in T[T.birincil][["tur", "GECTI"]].values))


def oztest():
    html = ('<div class="tgme_widget_message_wrap"><div data-post="lookonchainchannel/10">'
            '<div class="tgme_widget_message_text js-message_text">A smart trader bought 2M <b>$PEPE</b> and $WIF</div>'
            '<time datetime="2024-05-01T10:15:00+00:00">10:15</time></div>'
            '<div class="tgme_widget_message_wrap"><div data-post="whale_alert/11"><div class="tgme_widget_message_text">'
            '🚨 1,000,000 #SOL transferred from #Binance to unknown wallet</div><time datetime="2024-05-02T08:00:00+00:00">08:00</time></div>')
    s = []
    for blok in html.split('class="tgme_widget_message_wrap')[1:]:
        m = MSG.search(blok); tm = re.search(r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', blok, re.S)
        s.append({"kanal": "lookonchainchannel" if "lookon" in blok else "whale_alert", "id": int(m.group(1)),
                  "zaman_utc": pd.Timestamp(m.group(2)).tz_convert("UTC").tz_localize(None), "metin": unescape(re.sub(r"<[^>]+>", " ", tm.group(1)))})
    R = olaylari_cikar(pd.DataFrame(s), {"PEPE", "WIF", "SOL", "ABC"})
    print(R.to_string()); assert set(R.tur) == {"AKILLI_PARA_ALIM", "BALINA_BORSADAN_CEKIS"} and len(R) == 3
    rng = np.random.default_rng(1); gun = pd.date_range(BAS, BIT, freq="D"); dus = pd.Series(rng.random(len(gun)) < 0.4, index=gun)
    for etki in (0.0, 0.02):
        X = pd.DataFrame([{"tur": "HABER_ANMA", "coin": "X", "t": gun[rng.integers(len(gun))], **{f"r{h}_{d}": rng.normal(etki * h / 24, 0.03) for h in SP["ufuklar_saat"] for d in SP["giris_gecikme_dk"]},
                           **{f"b{h}_{d}": 0.0 for h in SP["ufuklar_saat"] for d in SP["giris_gecikme_dk"]}} for _ in range(400)])
        T = degerlendir(X, dus); print(f"etki {etki}: geçti={bool(T[T.birincil].GECTI.iloc[0])} t={T[T.birincil].t.iloc[0]:+.2f}")
    print("ÖZ TEST GEÇTİ ✓")


if __name__ == "__main__":
    if os.environ.get("KDL_SAHTE"): oztest()
    else: {"topla": topla, "gecmis": gecmis}[sys.argv[1] if len(sys.argv) > 1 else "topla"]()
