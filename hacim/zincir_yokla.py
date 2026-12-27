# Zincir üstü veri erişim yoklaması (halka açık RPC uçları)
import json, time, requests
import hacim.test as HT
L = ["# Zincir verisi erişim yoklaması", ""]
W = "0x" + "28c6c06298d514db089934071355e5743bf21d60".rjust(64, "0"); T0 = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"; LINK = "0x514910771af9ca656af840dff83e8264ecf986ca"
def rpc(u, m, p):
    try:
        r = requests.post(u, json=dict(jsonrpc="2.0", id=1, method=m, params=p), timeout=30); j = r.json(); return j.get("result"), str(j.get("error", ""))[:140] or r.status_code
    except Exception as e: return None, type(e).__name__
for u in ("https://ethereum-rpc.publicnode.com", "https://eth.drpc.org", "https://eth.llamarpc.com", "https://1rpc.io/eth", "https://rpc.mevblocker.io", "https://eth.merkle.io", "https://rpc.flashbots.net", "https://eth-mainnet.public.blastapi.io", "https://ethereum.public.blockpi.network/v1/rpc/public"):
    b, e = rpc(u, "eth_blockNumber", []); L.append(f"- {u}: blok {int(b,16) if b else e}")
    if not b: continue
    n = int(b, 16)
    for geri in (100000, 1500000):
        for g in (50000, 10000, 1000):
            t = time.time(); r, e = rpc(u, "eth_getLogs", [dict(fromBlock=hex(n - geri), toBlock=hex(n - geri + g - 1), address=LINK, topics=[T0, None, W])]); L.append(f"  - {geri} blok geri, aralık {g}: {len(r) if r is not None else e} ({time.time()-t:.1f} sn)")
            if r is not None: break
for u in ("https://bsc-rpc.publicnode.com", "https://bsc-dataseed.bnbchain.org", "https://bsc.drpc.org"):
    b, e = rpc(u, "eth_blockNumber", []); L.append(f"- {u}: blok {int(b,16) if b else e}")
    if b:
        n = int(b, 16)
        for geri in (5000, 200000, 20000000):
            r, e = rpc(u, "eth_getLogs", [dict(fromBlock=hex(n - geri), toBlock=hex(n - geri + 999), address="0x55d398326f99059ff775485246999027b3197955", topics=[T0, None, "0x" + "f977814e90da44bfa03b6295a0616a897441acec".rjust(64, "0")])]); L.append(f"  - {geri} geri: {len(r) if r is not None else e}")
for u in ("https://tokens.uniswap.org", "https://ipfs.io/ipns/tokens.uniswap.org"):
    try: j = requests.get(u, timeout=30).json(); L.append(f"- {u}: {len(j['tokens'])} token"); break
    except Exception as e: L.append(f"- {u}: {type(e).__name__}")
print("\n".join(L)); open(f"{HT.OUT}/hacim_zincir_yokla.md", "w").write("\n".join(L))
