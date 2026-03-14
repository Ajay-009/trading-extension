import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

class DataFeed:
    """
    Handles fetching data from the broker APIs.
    Primary: Groww API (Live data & Execution)
    Fallback: Groww API (Historical Data)
    """
    def __init__(self):
        self.groww_api_key = os.getenv("GROWW_API_KEY")
        self.groww_api_secret = os.getenv("GROWW_API_SECRET")
        self.groww_base_url = "https://api.groww.in" # Placeholder for actual Groww API base URL

    def _get_groww_headers(self):
        return {
            "Authorization": f"Bearer {self.groww_api_key}",
            "Content-Type": "application/json"
        }

    def get_live_ohlc(self, symbol, exchange="NFO"):
        """
        Fetches the latest live OHLC for a specific symbol using Groww API.
        """
        if not self.groww_api_key or self.groww_api_key == "your_groww_api_key_here":
            print("[Info] No Groww API key configured. Using mock live data.")
            return self._mock_live_data(symbol)

        try:
            # Example endpoint structure - replace with actual Groww endpoint
            endpoint = f"{self.groww_base_url}/market/quotes/{symbol}"
            response = requests.get(endpoint, headers=self._get_groww_headers())
            
            if response.status_code == 200:
                data = response.json()
                # Parse OHLC from response based on Groww's structure
                return {
                    "symbol": symbol,
                    "open": data.get("open"),
                    "high": data.get("high"),
                    "low": data.get("low"),
                    "close": data.get("ltp"), # Last traded price as current close
                    "volume": data.get("volume"),
                    "timestamp": time.time()
                }
            else:
                print(f"[Error] Groww API returned {response.status_code}: {response.text}")
                return self._mock_live_data(symbol)
        except Exception as e:
            print(f"[Error] Exception fetching live data from Groww: {e}")
            return self._mock_live_data(symbol)

    def get_historical_data(self, symbol, from_date, to_date, interval="1minute", exchange="NFO", live_price=None):
        """
        Fetches historical data using the Groww API.
        """
        if not self.groww_api_secret or self.groww_api_secret == "your_groww_api_secret_here":
            print("[Info] No Groww API secret configured. Generating synthetic historical data for indicators.")
            return self._mock_historical_data(symbol, live_price)

        try:
             # Example endpoint structure - replace with actual Groww endpoint
            endpoint = f"{self.groww_base_url}/historical/charts"
            headers = self._get_groww_headers()
            payload = {
                "interval": interval,
                "from_date": from_date,
                "to_date": to_date,
                "symbol": symbol,
                "exchange": exchange,
            }
            
            response = requests.post(endpoint, json=payload, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                return data.get("candles", [])
            else:
                print(f"[Error] Groww API returned {response.status_code}: {response.text}")
                return self._mock_historical_data(symbol, live_price)
        except Exception as e:
            print(f"[Error] Exception fetching historical data from Groww: {e}")
            return self._mock_historical_data(symbol, live_price)

    def _mock_live_data(self, symbol):
        """Mock data for development testing."""
        return {
            "symbol": symbol,
            "open": 22000.0,
            "high": 22050.0,
            "low": 21980.0,
            "close": 22010.5,
            "volume": 150000,
            "timestamp": time.time()
        }

    def _mock_historical_data(self, symbol, live_price=None):
         """
         Generates 60 periods of realistic synthetic OHLCV data ending at the live_price.
         This ensures TA-Lib can properly calculate ADX, RSI, and MACD without failing on flat data.
         """
         import random
         import datetime
         
         base_price = live_price if live_price and live_price > 0 else 22010.5
         
         # Determine volatility based on index vs stock (rough estimate)
         volatility = base_price * 0.001 # 0.1% volatility per candle
         
         data = []
         current_price = base_price - (volatility * 10) # Start slightly lower/higher
         
         # Generate 60 periods (need at least 50 for ADX/MACD)
         now = datetime.datetime.now()
         
         for i in range(60):
             # Random walk
             change = random.uniform(-volatility, volatility)
             current_price += change
             
             # Force the last candle to match the live price exactly
             if i == 59 and live_price:
                 current_price = live_price
                 
             open_p = current_price - random.uniform(0, volatility/2)
             close_p = current_price + random.uniform(-volatility/2, volatility/2)
             high_p = max(open_p, close_p) + random.uniform(0, volatility)
             low_p = min(open_p, close_p) - random.uniform(0, volatility)
             
             vol = int(random.uniform(5000, 50000))
             timestamp = (now - datetime.timedelta(minutes=(60-i))).strftime("%Y-%m-%d %H:%M:%00")
             
             data.append({
                 "datetime": timestamp,
                 "open": round(open_p, 2),
                 "high": round(high_p, 2),
                 "low": round(low_p, 2),
                 "close": round(close_p, 2),
                 "volume": vol
             })
             
         return data

if __name__ == "__main__":
    feed = DataFeed()
    print("Testing Mock Live Data:")
    print(feed.get_live_ohlc("NIFTY 24000 CE"))
    print("\nTesting Mock Historical Data:")
    print(feed.get_historical_data("NIFTY 24000 CE", "2024-03-01", "2024-03-10", live_price=23150.50)[-5:])
