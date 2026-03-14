import pandas as pd
import numpy as np
import talib
import QuantLib as ql
import datetime

class QuantEngine:
    """
    Deterministic mathematical engine for institutional-grade F&O analysis.
    Eliminates guesswork by relying on 3-Point Technical Confluence, ADX Regime Detection,
    and Strict ATR-based Risk Management.
    """
    def __init__(self):
        pass

    def detect_market_regime(self, df):
        """
        Classifies the market regime using ADX (trend strength) and Bollinger Band Width (volatility).
        Returns: 'trending_bullish', 'trending_bearish', 'ranging', or 'volatile_breakout'
        Requires at least 30 periods of history.
        """
        if len(df) < 30:
            return {"regime": "unknown", "adx": 0}

        high = df['high'].values.astype(float)
        low = df['low'].values.astype(float)
        close = df['close'].values.astype(float)

        # ADX for trend strength (14 period)
        adx = talib.ADX(high, low, close, timeperiod=14)
        plus_di = talib.PLUS_DI(high, low, close, timeperiod=14)
        minus_di = talib.MINUS_DI(high, low, close, timeperiod=14)
        
        current_adx = adx[-1]
        current_pdi = plus_di[-1]
        current_mdi = minus_di[-1]

        # Bollinger Band Width for volatility
        upper, middle, lower = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
        bb_width = (upper[-1] - lower[-1]) / middle[-1]

        regime = "ranging"
        if current_adx > 25:
            # Trending market
            if current_pdi > current_mdi:
                regime = "trending_bullish"
            else:
                regime = "trending_bearish"
        
        # High volatility expansion check
        if bb_width > 0.05 and current_adx > 30: # 5% band width is quite volatile for index
            regime = "volatile_breakout"

        return {
            "regime": regime,
            "adx": round(current_adx, 2),
            "trend_strength": "strong" if current_adx > 25 else "weak",
            "bb_width_pct": round(bb_width * 100, 2)
        }

    def calculate_confluence(self, df):
        """
        Calculates Strict 3-Point Technical Confluence: RSI, Bollinger Bands, and MACD.
        A signal is only generated if all indicators align.
        Needs at least 35 periods of history for accurate MACD.
        """
        if len(df) < 35:
             return {"status": "insufficient_data", "signal": "neutral"}

        close = df['close'].values.astype(float)
        current_price = close[-1]
        
        # 1. RSI (Momentum)
        rsi = talib.RSI(close, timeperiod=14)
        current_rsi = rsi[-1]

        # 2. Bollinger Bands (Mean Reversion / Breakout location)
        upper, middle, lower = talib.BBANDS(close, timeperiod=20, nbdevup=2, nbdevdn=2, matype=0)
        current_lower = lower[-1]
        current_upper = upper[-1]

        # 3. MACD (Trend Momentum)
        macd, macdsignal, macdhist = talib.MACD(close, fastperiod=12, slowperiod=26, signalperiod=9)
        current_macd = macd[-1]
        current_signal = macdsignal[-1]
        current_hist = macdhist[-1]
        prev_hist = macdhist[-2]

        signal = "neutral"
        reasons = []

        # Bullish Confluence Rule:
        # 1. RSI recovering from oversold OR holding steady above 40
        # 2. Price bouncing off lower BB OR breaking above middle mean
        # 3. MACD Histogram expanding positively (momentum increasing)
        is_bullish = (
            (current_rsi > 40) and 
            (current_price > current_lower) and
            (current_hist > 0 and current_hist > prev_hist)
        )

        # Bearish Confluence Rule:
        # 1. RSI dropping from overbought OR holding below 60
        # 2. Price rejected at upper BB OR breaking below middle mean
        # 3. MACD Histogram expanding negatively
        is_bearish = (
            (current_rsi < 60) and
            (current_price < current_upper) and
            (current_hist < 0 and current_hist < prev_hist)
        )

        if is_bullish:
            signal = "bullish"
            reasons.append("MACD Histogram expanding positively")
            if current_rsi < 40: reasons.append("RSI recovering from oversold")
        elif is_bearish:
            signal = "bearish"
            reasons.append("MACD Histogram expanding negatively")
            if current_rsi > 60: reasons.append("RSI dropping from overbought")

        return {
            "signal": signal,
            "RSI": round(current_rsi, 2),
            "MACD_Hist": round(current_hist, 2),
            "Price_vs_BB": "middle" if current_lower < current_price < current_upper else "outside",
            "confluence_reasons": reasons
        }

    def calculate_atr_levels(self, df, entry_price, direction="long", multiplier_sl=1.5, multiplier_tp=3.0):
        """
        Calculates ATR (14 day) and sets mathematically strict Stop Loss and Target levels.
        Default is a 1:2 risk-reward ratio (1.5x ATR SL, 3.0x ATR TP).
        """
        if len(df) < 14:
            return None

        high = df['high'].values.astype(float)
        low = df['low'].values.astype(float)
        close = df['close'].values.astype(float)

        atr = talib.ATR(high, low, close, timeperiod=14)
        current_atr = atr[-1]

        if direction == "long":
            stop_loss = entry_price - (current_atr * multiplier_sl)
            target_1 = entry_price + (current_atr * (multiplier_tp * 0.5))
            target_2 = entry_price + (current_atr * (multiplier_tp * 0.75))
            target_3 = entry_price + (current_atr * multiplier_tp)
        else: # short
            stop_loss = entry_price + (current_atr * multiplier_sl)
            target_1 = entry_price - (current_atr * (multiplier_tp * 0.5))
            target_2 = entry_price - (current_atr * (multiplier_tp * 0.75))
            target_3 = entry_price - (current_atr * multiplier_tp)

        return {
             "entry": entry_price,
             "atr": current_atr,
             "stop_loss": stop_loss,
             "target_1": target_1,
             "target_2": target_2,
             "target_3": target_3,
             "risk_reward": f"1:{multiplier_tp/multiplier_sl:.1f}",
             "direction": direction
        }

    def select_optimal_options_strategy(self, regime, confluence_signal, spot_price, symbol, pcr=None, max_ce_oi=None, max_pe_oi=None):
        """
        Determines the mathematically optimal Options Contract based on the detected Regime 
        and Smart Money Flow (Open Interest).
        """
        symbol_prefix = symbol.split()[0] if "NIFTY" in symbol or "SENSEX" in symbol else symbol
        
        # Round spot to nearest 50 for NIFTY, 100 for BANKNIFTY
        step = 100 if "BANK" in symbol_prefix else 50 if "NIFTY" in symbol_prefix else 10
        atm_strike = round(spot_price / step) * step

        # Determine target strikes incorporating OI Walls if available
        call_strike = max_ce_oi if (max_ce_oi and max_ce_oi > spot_price) else atm_strike
        put_strike = max_pe_oi if (max_pe_oi and max_pe_oi < spot_price) else atm_strike

        strat = "WAIT"
        contract = "None"
        reason = "Market condition unclear."

        # Smart Money Override
        smart_money_bias = "neutral"
        sm_reason = ""
        if pcr:
            if pcr > 1.2:
                smart_money_bias = "bullish"
                sm_reason = f" PCR ({pcr}) indicates massive Put writing (Bullish Support)."
            elif pcr < 0.8:
                smart_money_bias = "bearish"
                sm_reason = f" PCR ({pcr}) indicates massive Call writing (Bearish Resistance)."

        # Base Strategy Logic
        if regime == "trending_bullish" or (confluence_signal == "bullish" and smart_money_bias == "bullish"):
            strat = "BUY"
            contract = f"{symbol_prefix} {int(atm_strike)} CE"
            reason = "High ADX uptrend." + sm_reason + " Buying ATM Call maximizes directional gains."
            
        elif regime == "trending_bearish" or (confluence_signal == "bearish" and smart_money_bias == "bearish"):
            strat = "BUY"
            contract = f"{symbol_prefix} {int(atm_strike)} PE"
            reason = "High ADX downtrend." + sm_reason + " Buying ATM Put maximizes downside capture."
            
        elif regime == "ranging":
            strat = "SELL"
            # Sell outside the OI walls
            upper_strike = max_ce_oi if max_ce_oi else atm_strike + (step * 3)
            lower_strike = max_pe_oi if max_pe_oi else atm_strike - (step * 3)
            contract = f"Iron Condor: Sell {int(upper_strike)} CE & Sell {int(lower_strike)} PE"
            reason = "Low ADX ranging market. Selling OTM options outside OI Walls farms Theta efficiently."
            
        elif regime == "volatile_breakout":
            strat = "BUY SPREAD"
            contract = f"{symbol_prefix} Bull/Bear Spread at {int(atm_strike)}"
            reason = "High volatility detected. Using spreads to offset expansive IV premiums."
            
        else:
            # Fallback if regime and confluence mismatch
            if confluence_signal == "bullish":
                strat = "BUY"
                contract = f"{symbol_prefix} {int(atm_strike)} CE"
                reason = "Momentum is bullish but trend is weak." + sm_reason
            elif confluence_signal == "bearish":
                strat = "BUY"
                contract = f"{symbol_prefix} {int(atm_strike)} PE"
                reason = "Momentum is bearish but trend is weak." + sm_reason

        return {
            "strategy": strat,
            "recommended_contract": contract,
            "options_reasoning": reason.strip()
        }

if __name__ == "__main__":
    engine = QuantEngine()
    
    # Mock data to test calculations
    np.random.seed(42)
    # Generate 50 periods of random walk data trending upwards
    prices = [22000]
    for _ in range(49):
        prices.append(prices[-1] + np.random.normal(10, 20))
        
    df = pd.DataFrame({
         "close": prices,
         "high": [p + 30 for p in prices],
         "low": [p - 30 for p in prices]
    })
    
    print("--- Testing Quant Engine ---\n")
    
    regime_data = engine.detect_market_regime(df)
    print("1. Market Regime:", regime_data)
    
    confluence = engine.calculate_confluence(df)
    print("\n2. Confluence:", confluence)
    
    last_price = prices[-1]
    strats = engine.select_optimal_options_strategy(regime_data["regime"], confluence["signal"], last_price, "NIFTY 50")
    print("\n3. Options Strategy:", strats)
    
    atr_levels = engine.calculate_atr_levels(df, last_price, direction="long" if confluence["signal"] == "bullish" else "short")
    print(f"\n4. ATR Levels (Spot: {last_price:.2f}):")
    for k, v in atr_levels.items():
        print(f"   {k}: {round(v, 2) if isinstance(v, float) else v}")
