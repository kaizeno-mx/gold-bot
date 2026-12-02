def compute_gold_bias(regime: dict, htf_weekly, htf_daily) -> tuple:
    score = 0.0
    reasons = []

    yt = regime.get("yield_trend", "flat")
    if yt == "falling":
        score += 0.30; reasons.append("+0.30 yields falling (bullish gold)")
    elif yt == "rising":
        score -= 0.30; reasons.append("-0.30 yields rising (bearish gold)")

    dxy = regime.get("dxy_trend", "flat")
    if dxy == "down":
        score += 0.25; reasons.append("+0.25 DXY down (bullish gold)")
    elif dxy == "up":
        score -= 0.25; reasons.append("-0.25 DXY up (bearish gold)")

    r = regime.get("regime", "Neutral")
    vt = regime.get("vix_trend", "flat")
    if r == "Risk-Off" and vt == "rising":
        score += 0.20; reasons.append("+0.20 Risk-Off + VIX rising")
    elif r == "Risk-Off":
        score += 0.10; reasons.append("+0.10 Risk-Off mild")
    elif r == "Risk-On" and vt == "falling":
        score -= 0.20; reasons.append("-0.20 Risk-On + VIX falling")
    elif r == "Risk-On":
        score -= 0.10; reasons.append("-0.10 Risk-On mild")

    cop = regime.get("copper_trend", "flat")
    if cop == "down":
        score += 0.10; reasons.append("+0.10 copper down (defensive)")
    elif cop == "up":
        score -= 0.05; reasons.append("-0.05 copper up (reflation)")

    br = regime.get("brent_trend", "flat")
    if br == "up" and yt == "falling":
        score += 0.05; reasons.append("+0.05 Brent up + yields falling")
    elif br == "down":
        score -= 0.05; reasons.append("-0.05 Brent down")

    ct = regime.get("curve_trend", "flat")
    if ct == "inverted":
        score += 0.05; reasons.append("+0.05 curve inverted")
    elif ct == "steep":
        score -= 0.05; reasons.append("-0.05 curve steep")

    htf = 0.0
    if htf_weekly == "up":     htf += 0.025
    elif htf_weekly == "down": htf -= 0.025
    if htf_daily == "up":      htf += 0.025
    elif htf_daily == "down":  htf -= 0.025
    if htf != 0:
        score += htf; reasons.append(f"{htf:+.3f} HTF (W:{htf_weekly} D:{htf_daily})")

    score = max(-1.0, min(1.0, round(score, 3)))
    if score >= 0.30:
        label = "LONG"
    elif score <= -0.30:
        label = "SHORT"
    else:
        label = "NEUTRAL"
    return score, reasons, label
