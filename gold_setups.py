from smc import detect_liquidity_sweep, detect_fvg
from config import SWEEP_LOOKBACK

def _avg_body(open_, close, idx, n=10):
    start = max(0, idx - n)
    bodies = [abs(close[j] - open_[j]) for j in range(start, idx)]
    return sum(bodies) / len(bodies) if bodies else 0.0

def detect_sweep_fvg(open_, high, low, close, sh, sl):
    sweep = detect_liquidity_sweep(high, low, close, sh, sl)
    if sweep is None:
        return None
    fvg = detect_fvg(high, low, close)
    if fvg is not None and fvg != sweep:
        return None
    direction = "Long" if sweep == "bullish" else "Short"
    return {"setup": "sweep_fvg", "direction": direction,
            "detail": f"sweep={sweep} fvg={fvg}"}

def detect_unicorn(open_, high, low, close, sh, sl):
    idx = len(high) - 2
    if idx < 12:
        return None
    for i in range(idx - 1, max(0, idx - 6), -1):
        if i < 2:
            continue
        body = abs(close[i] - open_[i])
        avg = _avg_body(open_, close, i)
        if avg == 0 or body < 1.5 * avg:
            continue
        disp_bull = close[i] > open_[i]
        breaker = None
        for j in range(i - 1, max(0, i - 10), -1):
            if disp_bull and close[j] < open_[j]:
                breaker = j; break
            if not disp_bull and close[j] > open_[j]:
                breaker = j; break
        if breaker is None:
            continue
        b_top = max(open_[breaker], close[breaker])
        b_bot = min(open_[breaker], close[breaker])
        if disp_bull and low[i] > high[i-2]:
            f_bot, f_top = high[i-2], low[i]
        elif not disp_bull and high[i] < low[i-2]:
            f_bot, f_top = high[i], low[i-2]
        else:
            continue
        ov_bot = max(b_bot, f_bot)
        ov_top = min(b_top, f_top)
        if ov_bot >= ov_top:
            continue
        if ov_bot <= close[idx] <= ov_top:
            direction = "Long" if disp_bull else "Short"
            return {"setup": "unicorn", "direction": direction,
                    "detail": f"breaker+FVG {ov_bot:.2f}-{ov_top:.2f}"}
    return None

def detect_breakout_retest(open_, high, low, close, sh, sl):
    idx = len(high) - 2
    if idx < 25:
        return None
    range_high = max(high[idx-20:idx-5])
    range_low = min(low[idx-20:idx-5])
    range_size = range_high - range_low
    avg = _avg_body(open_, close, idx, 20)
    if avg == 0 or range_size < avg * 2:
        return None
    for i in range(idx - 4, idx + 1):
        if high[i] > range_high:
            if abs(low[idx] - range_high) < range_size * 0.3 and close[idx] > range_high:
                return {"setup": "breakout_retest", "direction": "Long",
                        "detail": f"bull break {range_high:.2f} retest"}
        if low[i] < range_low:
            if abs(high[idx] - range_low) < range_size * 0.3 and close[idx] < range_low:
                return {"setup": "breakout_retest", "direction": "Short",
                        "detail": f"bear break {range_low:.2f} retest"}
    return None

def detect_hh_hl(open_, high, low, close, sh, sl):
    idx = len(high) - 2
    sh_idx = [i for i in range(idx) if sh[i]][-4:]
    sl_idx = [i for i in range(idx) if sl[i]][-4:]
    if len(sh_idx) < 3 or len(sl_idx) < 3:
        return None
    highs = [high[i] for i in sh_idx]
    lows = [low[i] for i in sl_idx]
    hh = all(highs[k] > highs[k-1] for k in range(1, len(highs)))
    hl = all(lows[k] > lows[k-1] for k in range(1, len(lows)))
    lh = all(highs[k] < highs[k-1] for k in range(1, len(highs)))
    ll = all(lows[k] < lows[k-1] for k in range(1, len(lows)))
    last_hl = lows[-1]
    last_lh = highs[-1]
    if hh and hl and low[idx] <= last_hl * 1.002 and close[idx] > last_hl:
        return {"setup": "hh_hl", "direction": "Long",
                "detail": f"HH+HL pullback {last_hl:.2f}"}
    if lh and ll and high[idx] >= last_lh * 0.998 and close[idx] < last_lh:
        return {"setup": "hh_hl", "direction": "Short",
                "detail": f"LH+LL pullback {last_lh:.2f}"}
    return None

def detect_order_block(open_, high, low, close, sh, sl):
    idx = len(high) - 2
    if idx < 12:
        return None
    for i in range(idx - 1, max(0, idx - 6), -1):
        if i < 1:
            continue
        body = abs(close[i] - open_[i])
        avg = _avg_body(open_, close, i)
        if avg == 0 or body < 1.5 * avg:
            continue
        disp_bull = close[i] > open_[i]
        ob = None
        for j in range(i - 1, max(0, i - 10), -1):
            if disp_bull and close[j] < open_[j]:
                ob = j; break
            if not disp_bull and close[j] > open_[j]:
                ob = j; break
        if ob is None:
            continue
        ob_top = max(open_[ob], close[ob])
        ob_bot = min(open_[ob], close[ob])
        if ob_bot <= close[idx] <= ob_top:
            direction = "Long" if disp_bull else "Short"
            return {"setup": "order_block", "direction": direction,
                    "detail": f"OB {ob_bot:.2f}-{ob_top:.2f}"}
    return None

def detect_mss(open_, high, low, close, sh, sl):
    idx = len(high) - 2
    if idx < SWEEP_LOOKBACK:
        return None
    sweep = detect_liquidity_sweep(high, low, close, sh, sl)
    if sweep is None:
        return None
    if sweep == "bullish":
        prior_highs = [high[i] for i in range(idx - SWEEP_LOOKBACK, idx) if sh[i]]
        if prior_highs and close[idx] > max(prior_highs):
            return {"setup": "mss", "direction": "Long",
                    "detail": "bull sweep + MSS above prior high"}
    else:
        prior_lows = [low[i] for i in range(idx - SWEEP_LOOKBACK, idx) if sl[i]]
        if prior_lows and close[idx] < min(prior_lows):
            return {"setup": "mss", "direction": "Short",
                    "detail": "bear sweep + MSS below prior low"}
    return None

ALL_DETECTORS = [
    detect_sweep_fvg, detect_unicorn, detect_breakout_retest,
    detect_hh_hl, detect_order_block, detect_mss,
]
