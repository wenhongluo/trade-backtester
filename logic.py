import os
import requests
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("ALPHAVANTAGE_API_KEY")
BASE_URL = "https://www.alphavantage.co/query"

class TradeResult:
    def __init__(self, success: bool, exit_date: str, exit_price: float, pnl_percent: float, days_held: int, reason: str):
        self.success = success
        self.exit_date = exit_date
        self.exit_price = exit_price
        self.pnl_percent = pnl_percent
        self.days_held = days_held
        self.reason = reason

def fetch_stock_data(symbol: str) -> pd.DataFrame:
    """Fetches Daily Adjusted data from AlphaVantage."""
    params = {
        "function": "TIME_SERIES_DAILY_ADJUSTED",
        "symbol": symbol,
        "apikey": API_KEY,
        "outputsize": "full",
        "datatype": "json"
    }
    response = requests.get(BASE_URL, params=params)
    data = response.json()
    
    if "Time Series (Daily)" not in data:
        raise ValueError(f"Error fetching data: {data.get('Note') or data.get('Error Message') or 'Unknown error'}")

    ts_data = data["Time Series (Daily)"]
    df = pd.DataFrame.from_dict(ts_data, orient='index')
    
    # Rename columns to standard names
    df = df.rename(columns={
        "1. open": "open",
        "2. high": "high",
        "3. low": "low",
        "4. close": "close",
        "5. adjusted close": "adj_close",
        "6. volume": "volume",
        "7. dividend amount": "dividend",
        "8. split coefficient": "split_coeff"
    })
    
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()
    # Convert to numeric
    for col in df.columns:
        df[col] = pd.to_numeric(df[col])
        
    return df

def run_backtest(symbol: str, entry_date_str: str, target_percent: float, max_hold_days: int) -> dict:
    """
    Executes the backtest logic.
    Buys at Close of entry_date.
    Checks subsequent days for High >= Target Price.
    Exits at Target Price or Close of max_hold_days.
    """
    df = fetch_stock_data(symbol)
    entry_date = pd.to_datetime(entry_date_str)
    
    if entry_date not in df.index:
        # Find nearest previous trading day or error? 
        # For simplicity, if entry date is weekend, take next valid trading day?
        # Let's simple search for valid entry
        valid_dates = df.index[df.index >= entry_date]
        if valid_dates.empty:
             return {"error": "Entry date is too recent or not found."}
        entry_date = valid_dates[0]

    entry_price = df.loc[entry_date, "close"] # Buy at Close
    target_price = entry_price * (1 + target_percent / 100)
    
    # Slice data from day after entry
    start_idx = df.index.get_loc(entry_date)
    # We look at the days AFTER entry to sell
    test_period = df.iloc[start_idx + 1:] 
    
    # Limit to max hold period
    if len(test_period) > max_hold_days:
        test_period = test_period.iloc[:max_hold_days]
        
    exit_price = None
    exit_date = None
    reason = None
    success = False
    
    # Iterate through days
    for date, row in test_period.iterrows():
        # Check if High hit the target
        if row['high'] >= target_price:
            exit_price = target_price
            exit_date = date
            reason = "Target Hit"
            success = True
            break
            
    # If loop finishes without success, exit at close of last day
    if not success:
        if not test_period.empty:
            last_row = test_period.iloc[-1]
            exit_price = last_row['close']
            exit_date = test_period.index[-1]
            reason = "Time Limit"
        else:
             # Case where max_hold_days is 0 or data ends immediately
             return {"error": "Not enough data after entry date."}

    pnl_percent = ((exit_price - entry_price) / entry_price) * 100
    days_held = (exit_date - entry_date).days
    
    return {
        "symbol": symbol,
        "entry_date": entry_date.strftime("%Y-%m-%d"),
        "entry_price": entry_price,
        "exit_date": exit_date.strftime("%Y-%m-%d"),
        "exit_price": exit_price,
        "target_price": target_price,
        "pnl_percent": round(pnl_percent, 2),
        "days_held": days_held,
        "reason": reason,
        "success": success,
        "plot_data": {
            "dates": [d.strftime("%Y-%m-%d") for d in df.loc[entry_date:exit_date].index],
            "closes": df.loc[entry_date:exit_date]['close'].tolist()
        }
    }
