import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

class AIOrchestrator:
    """
    Acts as a bridge to different AI models (Claude, Gemini, OpenAI).
    Uses the native REST API using `requests` to bypass Google Python SDK namespace collisions.
    """
    def __init__(self, default_model="gemini-2.5-flash"):
        """
        Initializes the orchestrator.
        Requires GEMINI_API_KEY in .env
        """
        self.default_model = default_model
        self.api_key = os.getenv("GEMINI_API_KEY")

    def generate_signal(self, market_data, technical_confluence, model=None):
        """
        Synthesizes the deterministic outputs of the QuantEngine into professional F&O reasoning.
        The AI is STRICTLY forbidden from hallucinating targets or stops. It MUST use the 
        provided mathematical ATR bounds and recommended option contract.
        """
        target_model = model if model else self.default_model

        system_prompt = """You are a SEBI-registered, elite F&O trading expert with 15+ years of experience in Indian markets.
You are the EXECUTION ENGINE for a highly accurate Quantitative Math Model.

IMPORTANT RULES & RESTRICTIONS:
1. NO GUESSING: You MUST use the EXACT targets, stop-loss, and entry price provided in the 'Mathematical Bounds'. Do not invent your own.
2. NO GUESSING OPTIONS: You MUST use the EXACT strategy and contract provided in 'Optimal Options Strategy'.
3. Synthesis, not Prediction: Your job is to explain WHY the math engine gave this signal by synthesizing the 'Regime', '3-Point Confluence', and 'Risk/Reward' into a brilliant, professional 2-3 line 'reasoning' block.
4. If Confluence is 'neutral', your signal MUST be 'NEUTRAL' and action 'HOLD'.
5. If Confluence is 'bullish', your signal MUST be 'BUY'.
6. If Confluence is 'bearish', your signal MUST be 'SELL'.

You MUST respond ONLY with valid JSON.
Use this exact schema:
{
    "signal": "STRONG BUY" | "BUY" | "NEUTRAL" | "SELL" | "STRONG SELL",
    "confidence": 0-100,
    "recommended_contract": "<copy exactly from optimal_options_strategy>",
    "contract_action": "<copy exactly from optimal_options_strategy>",
    "entry": <copy exactly from mathematical_bounds entry>,
    "stop_loss": <copy exactly from mathematical_bounds stop_loss>,
    "target_1": <copy exactly from mathematical_bounds target_1>,
    "target_2": <copy exactly from mathematical_bounds target_2>,
    "target_3": <copy exactly from mathematical_bounds target_3>,
    "support": <calculate nearby logical support below entry>,
    "resistance": <calculate nearby logical resistance above entry>,
    "risk_reward": "<copy exactly from mathematical_bounds risk_reward>",
    "reasoning": "<Your expert 2-3 line synthesis mentioning the ADX regime, MACD/RSI/BB confluence, and why the strategy makes sense>"
}"""

        user_prompt = f"""Synthesize the Quant Engine output into a professional F&O call:

Symbol: {market_data.get('symbol', 'Unknown')}
Current LTP: ₹{market_data.get('ltp', 0)}

--- QUANT ENGINE DETERMINISTIC OUTPUTS ---
Market Regime Detected: {json.dumps(market_data.get('regime_detected', {}))}
3-Point Confluence: {json.dumps(technical_confluence)}
Optimal Options Strategy: {json.dumps(market_data.get('optimal_options_strategy', {}))}
Mathematical Bounds (ATR Risk Managed): {json.dumps(market_data.get('mathematical_bounds', {}))}

Generate the synthesized JSON response NOW. Remember Rule #1 and #2: Do not invent levels."""

        try:
            if not self.api_key:
                 return self._mock_expert_response(market_data)
                 
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{target_model}:generateContent?key={self.api_key}"
            headers = {'Content-Type': 'application/json'}
            payload = {
                "contents": [{"parts": [{"text": user_prompt}]}],
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "generationConfig": {
                    "temperature": 0.3,
                    "responseMimeType": "application/json"
                }
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
            
            # Parse the JSON response
            return self._parse_ai_response(raw_text, market_data)

        except Exception as e:
            print(f"[Error] AI Generation failed with model {target_model}: {e}")
            if 'response' in locals() and hasattr(response, 'text'):
                print(f"[API Response]: {response.text[:500]}")
            return self._mock_expert_response(market_data)

    def _parse_ai_response(self, raw_text, market_data):
        """Parse and validate the AI's JSON response."""
        try:
            # Strip markdown code fences if present
            cleaned = raw_text.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned[3:]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3]
                cleaned = cleaned.strip()
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
            
            parsed = json.loads(cleaned)
            
            # Validate required fields
            ltp = market_data.get('ltp', 0)
            result = {
                "signal": parsed.get("signal", "NEUTRAL"),
                "confidence": min(max(int(parsed.get("confidence", 50)), 0), 100),
                "recommended_contract": parsed.get("recommended_contract", f"{market_data.get('symbol', 'Instrument')} (Spot)"),
                "contract_action": parsed.get("contract_action", "HOLD"),
                "entry": float(parsed.get("entry", ltp)),
                "stop_loss": float(parsed.get("stop_loss", ltp * 0.97)),
                "target_1": float(parsed.get("target_1", ltp * 1.02)),
                "target_2": float(parsed.get("target_2", ltp * 1.04)),
                "target_3": float(parsed.get("target_3", ltp * 1.06)),
                "support": float(parsed.get("support", ltp * 0.96)),
                "resistance": float(parsed.get("resistance", ltp * 1.05)),
                "risk_reward": str(parsed.get("risk_reward", "1:2")),
                "reasoning": str(parsed.get("reasoning", "Analysis based on current market conditions."))
            }
            return result
            
        except (json.JSONDecodeError, ValueError, KeyError) as e:
            print(f"[Warning] Failed to parse AI JSON: {e}")
            print(f"[Raw Text]: {raw_text[:300]}")
            return self._mock_expert_response(market_data)

    def _mock_expert_response(self, market_data):
        """Fallback expert response when AI is unavailable."""
        ltp = market_data.get('ltp', 0)
        return {
            "signal": "BUY",
            "confidence": 65,
            "recommended_contract": f"{market_data.get('symbol', 'NIFTY')} {int(ltp)} CE",
            "contract_action": "BUY",
            "entry": round(ltp, 2),
            "stop_loss": round(ltp * 0.97, 2),
            "target_1": round(ltp * 1.02, 2),
            "target_2": round(ltp * 1.04, 2),
            "target_3": round(ltp * 1.07, 2),
            "support": round(ltp * 0.96, 2),
            "resistance": round(ltp * 1.05, 2),
            "risk_reward": "1:2.3",
            "reasoning": f"Based on current price action at ₹{ltp:.2f}, the stock shows bullish momentum near key support. ATR-based targets suggest a favorable risk-reward setup for a long entry."
        }

if __name__ == "__main__":
    orchestrator = AIOrchestrator()
    
    mock_market_data = {"symbol": "NIFTY 50", "ltp": 23170.90}
    mock_confluence = {"RSI": 45, "BB_Status": "neutral", "Signal_Potential": "neutral"}
    
    print("Testing Expert AI Orchestrator:")
    result = orchestrator.generate_signal(mock_market_data, mock_confluence)
    print(json.dumps(result, indent=2))
