import json
import os
import httpx
import time
from datetime import datetime, timezone

CLOB_BASE = "https://clob.polymarket.com"
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "resolved_markets_raw.json")
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "price_histories.json")

# Load markets
with open(DATA_PATH, "r") as f:
    raw = json.load(f)
markets = raw if isinstance(raw, list) else raw.get("markets", raw)

# Filter to usable resolved markets (non-trivial lastTradePrice)
usable = []
for m in markets:
    try:
        ltp = float(m.get("lastTradePrice", 0))
        closed = m.get("closed", False)
        token_ids_str = m.get("clobTokenIds", "[]")
        token_ids = json.loads(token_ids_str) if isinstance(token_ids_str, str) else token_ids_str
        
        if closed and 0.01 < ltp < 0.99 and len(token_ids) >= 1:
            usable.append({
                "id": m["id"],
                "question": m.get("question", ""),
                "token_id_yes": token_ids[0],
                "lastTradePrice": ltp,
                "endDate": m.get("endDate"),
                "closedTime": m.get("closedTime"),
                "outcomePrices": m.get("outcomePrices"),
                "volume": m.get("volume"),
            })
    except:
        continue

print(f"Usable markets with token IDs: {len(usable)}")

# Fetch price history for each market
# Endpoint: GET /prices-history?market={token_id}&interval={interval}&fidelity={fidelity}
# interval options: 1m, 5m, 1h, 6h, 1d, 1w, max
# fidelity: number of data points (default varies)

histories = {}
errors = 0

for i, m in enumerate(usable):
    token_id = m["token_id_yes"]
    market_id = m["id"]
    
    try:
        resp = httpx.get(
            f"{CLOB_BASE}/prices-history",
            params={
                "market": token_id,
                "interval": "max",
                "fidelity": 100,
            },
            timeout=15,
        )
        
        if resp.status_code == 200:
            data = resp.json()
            
            # data should be {"history": [{"t": timestamp, "p": price}, ...]}
            history = data.get("history", data)
            
            if history and len(history) > 0:
                histories[market_id] = {
                    "question": m["question"],
                    "token_id": token_id,
                    "lastTradePrice": m["lastTradePrice"],
                    "endDate": m["endDate"],
                    "closedTime": m["closedTime"],
                    "outcomePrices": m["outcomePrices"],
                    "volume": m["volume"],
                    "price_history": history,
                    "n_points": len(history),
                }
                print(f"  [{i+1}/{len(usable)}] {m['question'][:50]}... → {len(history)} points")
            else:
                print(f"  [{i+1}/{len(usable)}] {m['question'][:50]}... → empty history")
        else:
            print(f"  [{i+1}/{len(usable)}] HTTP {resp.status_code}: {resp.text[:100]}")
            errors += 1
            
    except Exception as e:
        print(f"  [{i+1}/{len(usable)}] ERROR: {e}")
        errors += 1
    
    time.sleep(0.2)  # Be respectful with rate limits

print(f"\n{'='*50}")
print(f"Markets with price history: {len(histories)}")
print(f"Errors: {errors}")

# Show a sample
if histories:
    sample_id = list(histories.keys())[0]
    sample = histories[sample_id]
    print(f"\nSample: {sample['question']}")
    print(f"  Points: {sample['n_points']}")
    print(f"  First 3 entries: {sample['price_history'][:3]}")
    print(f"  Last 3 entries: {sample['price_history'][-3:]}")

# Save
with open(OUTPUT_PATH, "w") as f:
    json.dump(histories, f)
print(f"\nSaved to {OUTPUT_PATH}")