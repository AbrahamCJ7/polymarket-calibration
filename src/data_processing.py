"""
Data Processing
================
Clean raw Polymarket API responses into analysis-ready DataFrames.
"""

import pandas as pd
import numpy as np
from typing import List, Optional


def markets_to_dataframe(raw_markets: List[dict]) -> pd.DataFrame:
    """
    Convert raw API market responses to a clean DataFrame.
    
    Key fields we extract:
    - question: The market question
    - slug: URL identifier  
    - outcome: Resolution result ("Yes" / "No")
    - outcomePrices: Final implied probabilities (JSON string "[p_yes, p_no]")
    - volume: Total volume traded (USD)
    - liquidity: Current liquidity
    - startDate / endDate / closedTime
    - category / tags
    """
    if not raw_markets:
        return pd.DataFrame()
    
