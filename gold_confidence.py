def compute_gold_confidence(signal, regime, bias_score, bias_label,
                            session, htf_weekly, htf_daily):
    score = 40
    setup_tag = signal.get("setup", "unknown")
    if setup_tag.startswith("confluence:"):
        n = setup_tag.count("+") + 1
        reasons = [f"+40 structure ({n} setups)"]
        score += 5
        reasons.append(f"+5 confluence bonus")
    else:
        reasons = [f"+40 structure ({setup_tag})"]

    bias_pts = round(abs(bias_score) * 40, 1)
    score += bias_pts
    reasons.append(f"+{bias_pts} bias ({bias_label} @ {bias_score:+.2f})")

    if session in ("London", "NewYork"):
        score += 10; reasons.append(f"+10 primary session ({session})")
    elif session == "Asian":
        score += 5; reasons.append("+5 Asian session")

    trend = "up" if signal["direction"] == "Long" else "down"
    htf_pts = 0
    if htf_weekly == trend: htf_pts += 5
    if htf_daily == trend:  htf_pts += 5
    if htf_pts > 0:
        score += htf_pts
        reasons.append(f"+{htf_pts} HTF confirms")

    return min(100, round(score, 1)), reasons
