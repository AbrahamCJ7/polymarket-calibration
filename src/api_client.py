"""
Polymarket API Client
=====================
Wrapper around the Gamma API (market metadata & prices) and CLOB API (orderbook).
All public endpoints — no authentication required for read-only access.

Gamma API base: https://gamma-api.polymarket.com
CLOB API base:  https://clob.polymarket.com
Data API base:  https://data-api.polymarket.com
"""

import httpx
import time
import logging
from typing import Optional

logger = logging.getLogger(__name__)

GAMMA_BASE = "https://gamma-api.polymarket.com"
CLOB_BASE = "https://clob.polymarket.com"
DATA_BASE = "https://data-api.polymarket.com"


class PolymarketClient:
    """
    Public read-only client for Polymarket APIs.
    
    Rate limits (Cloudflare, per 10-second window):
    - Gamma: ~4,000 req/10s
    - CLOB:  ~9,000 req/10s
    - Data:  ~1,000 req/10s
    
    We add a small delay between requests to be respectful.
    """
    
    def __init__(self, delay: float = 0.1):
        self.delay = delay
        self.client = httpx.Client(timeout=30.0)
        self._last_request_time = 0.0
    
    def _throttle(self):
        """Simple rate limiter."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self._last_request_time = time.time()
    
    def _get(self, url: str, params: Optional[dict] = None) -> dict:
        """Make a GET request with throttling and error handling."""
        self._throttle()
        try:
            resp = self.client.get(url, params=params)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP {e.response.status_code} for {url}: {e.response.text[:200]}")
            raise
        except httpx.RequestError as e:
            logger.error(f"Request error for {url}: {e}")
            raise

    # ── Gamma API: Market Discovery & Metadata ──────────────────────
    
    def get_markets(
        self,
        limit: int = 100,
        cursor: Optional[str] = None,
        closed: Optional[bool] = None,
        active: Optional[bool] = None,
        order: str = "volume",
        ascending: bool = False,
    ) -> dict:
        """
        Fetch markets from the Gamma API.
        
        Parameters
        ----------
        limit : int
            Max markets per page (max 100).
        cursor : str, optional
            Pagination cursor from previous response's 'next_cursor'.
        closed : bool, optional
            Filter for closed (resolved) markets.
        active : bool, optional
            Filter for active markets.
        order : str
            Sort field: 'volume', 'created_at', 'end_date', etc.
        ascending : bool
            Sort direction.
            
        Returns
        -------
        dict with 'data' (list of markets) and 'next_cursor' (str or None).
        """
        params = {"limit": limit, "order": order, "ascending": ascending}
        if cursor:
            params["after_cursor"] = cursor
        if closed is not None:
            params["closed"] = str(closed).lower()
        if active is not None:
            params["active"] = str(active).lower()
        
        return self._get(f"{GAMMA_BASE}/markets/keyset", params=params)
    
    def get_market_by_slug(self, slug: str) -> dict:
        """Fetch a single market by its URL slug."""
        return self._get(f"{GAMMA_BASE}/markets/{slug}")
    
    def get_events(
        self,
        limit: int = 100,
        cursor: Optional[str] = None,
        closed: Optional[bool] = None,
    ) -> dict:
        """
        Fetch events (groups of related markets).
        An event like 'US Election 2024' contains multiple markets
        (e.g., 'Will Biden win?', 'Will Trump win?', etc.)
        """
        params = {"limit": limit}
        if cursor:
            params["after_cursor"] = cursor
        if closed is not None:
            params["closed"] = str(closed).lower()
        return self._get(f"{GAMMA_BASE}/events/keyset", params=params)
    
    # ── CLOB API: Prices & Orderbook (public endpoints) ─────────────
    
    def get_price(self, token_id: str, side: str = "BUY") -> dict:
        """Get current price for a token."""
        return self._get(f"{CLOB_BASE}/price", params={"token_id": token_id, "side": side})
    
    def get_midpoint(self, token_id: str) -> dict:
        """Get midpoint price for a token."""
        return self._get(f"{CLOB_BASE}/midpoint", params={"token_id": token_id})
    
    def get_orderbook(self, token_id: str) -> dict:
        """Get full orderbook for a token."""
        return self._get(f"{CLOB_BASE}/book", params={"token_id": token_id})
    
    # ── Data API: Historical & Aggregate Data ───────────────────────
    
    def get_market_trades(
        self,
        condition_id: str,
        limit: int = 100,
        cursor: Optional[str] = None,
    ) -> dict:
        """Fetch trade history for a market."""
        params = {"condition_id": condition_id, "limit": limit}
        if cursor:
            params["cursor"] = cursor
        return self._get(f"{DATA_BASE}/trades", params=params)
    
    # ── Convenience: Paginated Fetchers ─────────────────────────────
    
    def fetch_all_resolved_markets(self, max_markets: int = 5000) -> list:
        """
        Paginate through all resolved (closed) markets.
        
        Parameters
        ----------
        max_markets : int
            Safety cap to prevent runaway pagination.
            
        Returns
        -------
        list of market dicts
        """
        all_markets = []
        cursor = None
        
        while len(all_markets) < max_markets:
            data = self.get_markets(
                limit=100,
                cursor=cursor,
                closed=True,
                order="volume",
                ascending=False,
            )
            
            markets = data.get("markets", data.get("data", data)) if isinstance(data, dict) else data
            
            if isinstance(markets, list):
                all_markets.extend(markets)
                logger.info(f"Fetched {len(all_markets)} resolved markets so far...")
            else:
                # API returned unexpected format
                logger.warning(f"Unexpected response format: {type(markets)}")
                break
            
            # Check for next page
            next_cursor = data.get("next_cursor") if isinstance(data, dict) else None
            if not next_cursor or len(markets) == 0:
                break
            cursor = next_cursor
        
        logger.info(f"Total resolved markets fetched: {len(all_markets)}")
        return all_markets[:max_markets]
    
    def close(self):
        """Close the HTTP client."""
        self.client.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, *args):
        self.close()
