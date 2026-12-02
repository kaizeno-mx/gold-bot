import numpy as np
from config import SWING_WINDOW, SWEEP_LOOKBACK, FVG_MIN_GAP_PCT

def detect_swings(high, low):
    n = len(high)
    sh = np.zeros(n, dtype=bool)
    sl = np.zeros(n, dtype=bool)
    w = SWING_WINDOW
    for i in range(w, n - w):
        if high[i] == max(high[i-w:i+w+1]):
            sh[i] = True
        if low[i] == min(low[i-w:i+w+1]):
            sl[i] = True
    return sh, sl

def detect_liquidity_sweep(high, low, close, sh, sl):
    idx = len(high) - 2
    if idx < SWEEP_LOOKBACK:
        return None
    for i in range(idx - 1, max(0, idx - SWEEP_LOOKBACK), -1):
        if sl[i]:
            level = low[i]
            if low[idx] < level and close[idx] > level:
                return "bullish"
    for i in range(idx - 1, max(0, idx - SWEEP_LOOKBACK), -1):
        if sh[i]:
            level = high[i]
            if high[idx] > level and close[idx] < level:
                return "bearish"
    return None

def detect_fvg(high, low, close):
    if len(high) < 3:
        return None
    i = len(high) - 2
    c = close[i] if close[i] != 0 else 1e-9
    gap_bull = (low[i] - high[i-2]) / c
    gap_bear = (low[i-2] - high[i]) / c
    if gap_bull > FVG_MIN_GAP_PCT:
        return "bullish"
    if gap_bear > FVG_MIN_GAP_PCT:
        return "bearish"
    return None

def compute_trade_plan(signal: dict, high, low, sh, sl, direction: str):
    entry = signal["price"]
    idx = len(high) - 2
    if direction == "Long":
        levels = [low[i] for i in range(max(0, idx - SWEEP_LOOKBACK), idx) if sl[i] and low[i] < entry]
        if not levels:
            return None
        stop = min(levels)
        risk = entry - stop
        if risk <= 0:
            return None
        return {
            "entry": round(entry, 2), "stop": round(stop, 2),
            "tp1": round(entry + 3.0 * risk, 2),
            "tp2": round(entry + 4.5 * risk, 2),
            "tp3": round(entry + 5.0 * risk, 2),
            "risk_points": round(risk, 2),
        }
    else:
        levels = [high[i] for i in range(max(0, idx - SWEEP_LOOKBACK), idx) if sh[i] and high[i] > entry]
        if not levels:
            return None
        stop = max(levels)
        risk = stop - entry
        if risk <= 0:
            return None
        return {
            "entry": round(entry, 2), "stop": round(stop, 2),
            "tp1": round(entry - 3.0 * risk, 2),
            "tp2": round(entry - 4.5 * risk, 2),
            "tp3": round(entry - 5.0 * risk, 2),
            "risk_points": round(risk, 2),
        }
