from api_client import PolymarketClient
import json

c = PolymarketClient()
markets = c.fetch_all_resolved_markets(max_markets=500)
print(f"Total resolved markets: {len(markets)}")

# Guarda el raw data
with open("data/resolved_markets_raw.json", "w") as f:
    json.dump(markets, f)

# Peek at first resolved market
m = markets[0]
print(f"\nQuestion: {m.get('question')}")
print(f"Outcome: {m.get('outcome')}")
print(f"Prices: {m.get('outcomePrices')}")
print(f"Volume: ${float(m.get('volume', 0)):,.0f}")