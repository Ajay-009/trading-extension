import requests
import json
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ExecutionBridge:
    """
    Connects the AI quantified signals to the OpenAlgo execution server.
    Handles order placement for the configured broker (e.g., Groww API).
    """
    def __init__(self, target_host="http://localhost:5000"):
        self.target_host = target_host

    def place_order(self, symbol, action, quantity, order_type="MARKET", target=None, stop_loss=None):
        """
        Sends an order command to the OpenAlgo instance.
        """
        endpoint = f"{self.target_host}/api/v1/place_order"
        
        payload = {
            "symbol": symbol,
            "action": action.upper(), # BUY or SELL
            "quantity": quantity,
            "order_type": order_type.upper(),
            "target": target,
            "stop_loss": stop_loss,
            "broker": "groww" # Specific to user request to use Groww
        }
        
        try:
            # Uncomment for actual network call when OpenAlgo is running
            # response = requests.post(endpoint, json=payload, headers={'Content-Type': 'application/json'})
            # if response.status_code == 200:
            #     logging.info(f"Order placed successfully: {response.json()}")
            #     return response.json()
            # else:
            #     logging.error(f"Failed to place order: {response.status_code} - {response.text}")
            #     return None
            
            # Virtual mock response for now
            logging.info(f"Mocked Execution Request: {json.dumps(payload, indent=2)}")
            return {"status": "success", "order_id": "MOCK_ORD_12345", "message": "Order forwarded to OpenAlgo"}
            
        except Exception as e:
            logging.error(f"Error connecting to OpenAlgo bridge: {e}")
            return None


class PaperTrader:
    """
    Simulated validation mode mimicking OpenAlgo's API Analyzer Mode.
    Provides ₹1 Crore virtual capital to test entries and exits based on the quantitative bounds.
    """
    def __init__(self, initial_capital=10000000): # 1 Crore virtual
        self.capital = initial_capital
        self.positions = []
        logging.info(f"Paper Trader initialized with ₹{self.capital:,.2f} virtual capital.")

    def record_trade(self, signal, execution_details):
        """
        Registers a simulated trade based on AI and Quant Engine output.
        """
        trade = {
            "symbol": signal.get('symbol'),
            "entry_price": execution_details.get('entry'),
            "direction": execution_details.get('direction'),
            "target": execution_details.get('take_profit'),
            "stop_loss": execution_details.get('stop_loss'),
            "status": "OPEN",
            "pnl": 0.0
        }
        self.positions.append(trade)
        logging.info(f"[PAPER TRADE ENTRY] {trade['direction'].upper()} {trade['symbol']} @ {trade['entry_price']} | SL: {trade['stop_loss']} | TP: {trade['target']}")
        return trade

if __name__ == "__main__":
    bridge = ExecutionBridge()
    paper = PaperTrader()
    
    # Simulate a generated signal package
    mock_signal = {"symbol": "NIFTY 24000 CE", "recommendation": "Strong Buy"}
    mock_quant_bounds = {
         "entry": 21050,
         "direction": "long",
         "take_profit": 21150,
         "stop_loss": 20950
    }
    
    # Route through Paper Trading first
    paper.record_trade(mock_signal, mock_quant_bounds)
    
    # Then route through the physical bridge
    bridge.place_order(
        symbol=mock_signal['symbol'],
        action="BUY",
        quantity=50, # 1 Nifty Lot
        target=mock_quant_bounds['take_profit'],
        stop_loss=mock_quant_bounds['stop_loss']
    )
