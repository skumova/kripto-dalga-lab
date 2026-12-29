# Mum dökümü: tetik/dok.txt ilk satır: coinler → sonuc/dok/<COIN>_<iv>.csv. python -m hacim.dok
import os, pandas as pd, hacim.test as HT, hacim.canli_iz as C
os.makedirs(f"{HT.OUT}/dok", exist_ok=True)
for k in open(f"{HT.KOK}/tetik/dok.txt").read().split("\n")[0].split():
    for iv in ("1d", "4h", "1w"):
        d = C.kl(k + "USDT", iv, 1000)
        if d is not None: d.to_csv(f"{HT.OUT}/dok/{k}_{iv}.csv"); print(k, iv, len(d))
