from flask import Flask, request, jsonify
from flask_cors import CORS
import os
import time

# Import our backend modules
from data_feed import DataFeed
from quant_engine import QuantEngine
from ai_orchestrator import AIOrchestrator
from execution_bridge import ExecutionBridge, PaperTrader

app = Flask(__name__)
CORS(app) # Enable CORS so the Chrome Extension can call this API

# Initialize core components
data_feed = DataFeed()
quant_engine = QuantEngine()
ai_orchestrator = AIOrchestrator()
execution_bridge = ExecutionBridge()
paper_trader = PaperTrader()

@app.route('/api/analyze', methods=['POST'])
def analyze():
    """
    Receives current market data from the Chrome Extension, 
    processes it through the quant engine and AI, and returns a signal.
    """
    try:
        req_data = request.json
        if not req_data or 'symbol' not in req_data:
            return jsonify({"error": "No symbol provided"}), 400
            
        symbol = req_data['symbol']
        ltp = req_data.get('ltp') or req_data.get('spot_price', 0.0)
        
        # Smart Money Flow data (if available from Option Chain scraper)
        pcr = req_data.get('pcr')
        max_ce_oi = req_data.get('max_ce_oi_strike')
        max_pe_oi = req_data.get('max_pe_oi_strike')
        
        print(f"\n--- [Backend] Analyzing {symbol} at ₹{ltp} ---")
        if pcr:
             print(f"[Smart Money] PCR: {pcr} | Resistance: {max_ce_oi} | Support: {max_pe_oi}")
        
        # 1. Fetch live and historical data (using mock or real API based on .env)
        live_data = data_feed.get_live_ohlc(symbol)
        
        # Request synthetic history seeded with the real live spot price
        historical_raw = data_feed.get_historical_data(symbol, "2024-03-14", "2024-03-14", live_price=ltp)
        
        # 2. Build a DataFrame from historical data for the quant engine
        import pandas as pd
        df = pd.DataFrame(historical_raw) if historical_raw else pd.DataFrame()
            
        if not df.empty and 'close' in df.columns:
            df['close'] = df['close'].astype(float)
            df['high'] = df['high'].astype(float)
            df['low'] = df['low'].astype(float)
        
        # 3. Deterministic Quant Engine - The Source of Truth
        regime_data = quant_engine.detect_market_regime(df)
        confluence = quant_engine.calculate_confluence(df)
        
        # Determine strict direction from confluence
        direction = "long" if confluence.get("signal") == "bullish" else "short" if confluence.get("signal") == "bearish" else "neutral"
        
        # Calculate Strict ATR Bounds (No AI hallucination allowed)
        quant_bounds = quant_engine.calculate_atr_levels(
            df, 
            entry_price=ltp, 
            direction=direction,
            multiplier_sl=1.5,
            multiplier_tp=3.0 # Institutional 1:2 R:R
        )
        
        if not quant_bounds: # Fallback if history is too short
             quant_bounds = {
                 "entry": ltp,
                 "atr": ltp * 0.02,
                 "stop_loss": ltp * 0.98 if direction == "long" else ltp * 1.02,
                 "target_1": ltp * 1.02 if direction == "long" else ltp * 0.98,
                 "target_2": ltp * 1.03 if direction == "long" else ltp * 0.97,
                 "target_3": ltp * 1.04 if direction == "long" else ltp * 0.96,
                 "direction": direction
             }
             
        # Get optimal options strategy
        options_strategy = quant_engine.select_optimal_options_strategy(
            regime_data.get("regime", "ranging"), 
            confluence.get("signal", "neutral"), 
            ltp, 
            symbol,
            pcr=pcr,
            max_ce_oi=max_ce_oi,
            max_pe_oi=max_pe_oi
        )

        # 4. Generate AI Synthesis (AI now merely synthesizes the hard math)
        market_context = {
            "symbol": symbol,
            "ltp": ltp,
            "regime_detected": regime_data,
            "confluence_state": confluence,
            "mathematical_bounds": quant_bounds,
            "optimal_options_strategy": options_strategy,
            "smart_money_flow": {
                 "pcr": pcr,
                 "resistance": max_ce_oi,
                 "support": max_pe_oi
            } if pcr else None
        }
        
        ai_result = ai_orchestrator.generate_signal(market_context, confluence)
        
        # ai_result is now a structured dict from the new orchestrator
        if isinstance(ai_result, dict):
            signal = ai_result.get("signal", "NEUTRAL")
            print(f"Signal Generated: {signal} (Confidence: {ai_result.get('confidence', 0)}%)")
            
            return jsonify({
                "signal": signal,
                "confidence": ai_result.get("confidence", 50),
                "recommended_contract": ai_result.get("recommended_contract", ""),
                "contract_action": ai_result.get("contract_action", "WAIT"),
                "entry": ai_result.get("entry", ltp),
                "stop_loss": ai_result.get("stop_loss", ltp * 0.97),
                "target_1": ai_result.get("target_1", ltp * 1.02),
                "target_2": ai_result.get("target_2", ltp * 1.04),
                "target_3": ai_result.get("target_3", ltp * 1.07),
                "support": ai_result.get("support", ltp * 0.96),
                "resistance": ai_result.get("resistance", ltp * 1.05),
                "risk_reward": ai_result.get("risk_reward", "1:2"),
                "reasoning": ai_result.get("reasoning", "Analysis based on market conditions."),
                # Legacy fields for backward compatibility
                "ai_signal": signal,
                "quant_bounds": {
                    "target": ai_result.get("target_1", ltp * 1.02),
                    "stop_loss": ai_result.get("stop_loss", ltp * 0.97),
                    "direction": "long" if "BUY" in signal.upper() else "short" if "SELL" in signal.upper() else "neutral"
                }
            })
        else:
            # Fallback for string responses
            print(f"Signal Generated: Hold (fallback)")
            return jsonify({
                "signal": "NEUTRAL",
                "confidence": 30,
                "entry": ltp,
                "stop_loss": round(ltp * 0.97, 2),
                "target_1": round(ltp * 1.02, 2),
                "target_2": round(ltp * 1.04, 2),
                "target_3": round(ltp * 1.07, 2),
                "support": round(ltp * 0.96, 2),
                "resistance": round(ltp * 1.05, 2),
                "risk_reward": "1:2",
                "reasoning": str(ai_result) if ai_result else "Unable to generate analysis.",
                "ai_signal": "Hold",
                "quant_bounds": {
                    "target": round(ltp * 1.04, 2),
                    "stop_loss": round(ltp * 0.97, 2),
                    "direction": "neutral"
                }
            })

    except Exception as e:
        print(f"[Error in /api/analyze]: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "healthy", "components": "loaded"})

if __name__ == '__main__':
    # Start the local server
    print("Starting F&O Prediction Backend on port 8000...")
    app.run(host='0.0.0.0', port=8000, debug=True)
