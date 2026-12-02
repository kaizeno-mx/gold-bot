import sys, json, os
from datetime import datetime
from config import (
    GOLD_CONFIDENCE_THRESHOLD, DEDUP_MINUTES, TRADEABLE,
    GOLD_TICKER, SESSIONS,
)
from gold_data import fetch_gold_intraday
from gold_htf import get_htf_trends
from gold_bias import compute_gold_bias
from gold_setups import ALL_DETECTORS
from gold_confidence import compute_gold_confidence
from telegram_utils import send, format_gold_signal
from macro import fetch_macro_regime
from smc import detect_swings, compute_trade_plan

DEDUP_PATH = "gold_dedup.json"

def load_dedup():
    if os.path.exists(DEDUP_PATH):
        try:
            with open(DEDUP_PATH) as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_dedup(d):
    with open(DEDUP_PATH, "w") as f:
        json.dump(d, f, indent=2)

def should_send(key, dedup):
    last = dedup.get(key)
    if last is None:
        return True
    try:
        last_dt = datetime.strptime(last, "%Y-%m-%d %H:%M")
    except Exception:
        return True
    return (datetime.now() - last_dt).total_seconds() / 60 > DEDUP_MINUTES

def main(session):
    print(f"[{datetime.now()}] === GOLD {session} scan ===")

    regime = fetch_macro_regime()
    print(f"Regime: {regime}")

    weekly, daily = get_htf_trends(GOLD_TICKER)
    print(f"Gold HTF: W={weekly} D={daily}")

    bias_score, bias_reasons, bias_label = compute_gold_bias(regime, weekly, daily)
    print(f"Gold Bias: {bias_score:+.3f} ({bias_label})")
    for r in bias_reasons:
        print(f"  {r}")

    if bias_label == "NEUTRAL":
        send(f"Info: *Gold Bias NEUTRAL* ({bias_score:+.2f})\n{session} — no directional trade.")
        print("[DONE] bias neutral")
        return

    df = fetch_gold_intraday(GOLD_TICKER)
    if df is None:
        send(f"Info: *Gold Bias {bias_label}* ({bias_score:+.2f})\nGold data fetch failed.")
        return

    open_ = df["Open"].values
    high = df["High"].values
    low = df["Low"].values
    close = df["Close"].values
    sh, sl = detect_swings(high, low)

    bias_direction = "Long" if bias_label == "LONG" else "Short"
    fired = []
    for detector in ALL_DETECTORS:
        result = detector(open_, high, low, close, sh, sl)
        if result and result["direction"] == bias_direction:
            fired.append(result)
            print(f"  + {result['setup']}: {result['detail']}")

    if not fired:
        send(f"Info: *Gold Bias {bias_label}* ({bias_score:+.2f})\n{session} — no setups aligned.")
        print("[DONE] no setups")
        return

    if len(fired) == 1:
        setup_tag = fired[0]["setup"]
        setup_details = [fired[0]["detail"]]
    else:
        names = "+".join(f["setup"] for f in fired)
        setup_tag = f"confluence:{names}"
        setup_details = [f["detail"] for f in fired]

    print(f"  {len(fired)} setup(s) -> {setup_tag}")

    signal = {
        "symbol": TRADEABLE, "direction": bias_direction, "ticker": GOLD_TICKER,
        "price": round(float(close[-2]), 2),
        "setup": setup_tag, "setup_details": setup_details,
        "regime": regime["regime"], "dxy_trend": regime["dxy_trend"],
        "vix": round(regime["vix_level"], 1), "vix_trend": regime["vix_trend"],
        "session": session, "time": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "timeframe": "1h",
        "bias_score": bias_score, "bias_label": bias_label,
        "bias_reasons": bias_reasons,
    }

    conf, conf_reasons = compute_gold_confidence(
        signal, regime, bias_score, bias_label, session, weekly, daily)
    signal["confidence"] = conf
    signal["reasons"] = conf_reasons
    print(f"  confidence={conf}%")

    if conf < GOLD_CONFIDENCE_THRESHOLD:
        send(f"Info: *Gold {bias_direction}* — {setup_tag}\n"
             f"Confidence {conf}% < {GOLD_CONFIDENCE_THRESHOLD}%. Waiting.")
        print(f"  below threshold")
        return

    key = f"{setup_tag}_{bias_direction}"
    dedup = load_dedup()
    if not should_send(key, dedup):
        print("  dedup skip")
        return

    plan = compute_trade_plan(signal, high, low, sh, sl, bias_direction)
    if plan:
        signal["plan"] = plan

    if send(format_gold_signal(signal)):
        dedup[key] = signal["time"]
        save_dedup(dedup)
        print("[DONE] signal sent")
    else:
        print("[ERROR] Telegram send failed")

if __name__ == "__main__":
    session = sys.argv[1] if len(sys.argv) > 1 else "NewYork"
    if session not in SESSIONS:
        print(f"Unknown session '{session}'. Valid: {SESSIONS}")
        sys.exit(1)
    main(session)
