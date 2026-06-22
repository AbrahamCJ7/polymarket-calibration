import json
import os
import httpx
import time

GAMMA_BASE = "https://gamma-api.polymarket.com"
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "resolved_markets_raw.json")

all_markets = []
cursor = None
target = 5000

print("Fetching resolved markets from Polymarket...")

while len(all_markets) < target:
    params = {
        "limit": 100,
        "closed": "true",
        "order": "volume",
        "ascending": "false",
    }
    if cursor:
        params["after_cursor"] = cursor

    resp = httpx.get(f"{GAMMA_BASE}/markets/keyset", params=params, timeout=30)
    data = resp.json()

    if isinstance(data, dict):
        markets = data.get("markets", [])
        cursor = data.get("next_cursor")
    elif isinstance(data, list):
        markets = data
        cursor = None
    else:
        break

    if not markets:
        print("No more markets returned.")
        break

    all_markets.extend(markets)
    print(f"  Fetched {len(all_markets)} total (this batch: {len(markets)})")

    if not cursor:
        print("No next_cursor — reached the end.")
        break

    time.sleep(0.15)

print(f"\nTotal resolved markets: {len(all_markets)}")

trivial = 0
usable = 0
for m in all_markets:
    try:
        ltp = float(m.get("lastTradePrice", 0))
        if 0.01 < ltp < 0.99:
            usable += 1
        else:
            trivial += 1
    except:
        trivial += 1

print(f"  Trivial prices (>0.99 or <0.01): {trivial}")
print(f"  Usable prices (0.01 - 0.99): {usable}")

with open(DATA_PATH, "w") as f:
    json.dump(all_markets, f)
print(f"\nSaved to {DATA_PATH}")