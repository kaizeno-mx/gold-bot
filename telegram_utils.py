import requests
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHANNEL_ID

def send(text: str) -> bool:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHANNEL_ID:
        print("[ERROR] Telegram credentials missing")
        return False
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHANNEL_ID,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }
    try:
        r = requests.post(url, json=payload, timeout=10)
        if r.status_code != 200:
            print(f"[ERROR] Telegram: {r.text}")
            return False
        return True
    except Exception as e:
        print(f"[ERROR] Telegram request: {e}")
        return False

def format_gold_signal(s: dict) -> str:
    emoji = "🟢" if s["direction"] == "Long" else "🔴"
    conf_bar = "█" * (int(s["confidence"]) // 10) + "░" * (10 - int(s["confidence"]) // 10)
    bias_abs = abs(s["bias_score"])
    bias_bar = "█" * int(bias_abs * 10) + "░" * (10 - int(bias_abs * 10))
    bias_emoji = "📈" if s["bias_score"] > 0 else "📉" if s["bias_score"] < 0 else "➖"

    setup_tag = s.get("setup", "unknown")
    setup_line = f"🎯 *Setup:* `{setup_tag}`\n"
    if s.get("setup_details"):
        setup_line += "\n".join(f"  • {d}" for d in s["setup_details"]) + "\n"

    reasons = "\n".join(f"  • {r}" for r in s["reasons"] if not r.startswith("+0"))
    bias_reasons = "\n".join(f"  • {r}" for r in s.get("bias_reasons", [])[:6])

    plan_text = ""
    if "plan" in s and s["plan"]:
        p = s["plan"]
        plan_text = (
            f"\n━━━━━━━━━━━━━━━━━━\n"
            f"📋 *Gold Trade Plan*\n"
            f"  Entry: `{p['entry']}`\n"
            f"  Stop: `{p['stop']}`\n"
            f"  TP1 (+3R): `{p['tp1']}`\n"
            f"  TP2 (+4.5R): `{p['tp2']}`\n"
            f"  TP3 (+5R): `{p['tp3']}`\n"
            f"  Risk: `{p['risk_points']}` pts\n"
        )

    return (
        f"🥇 {emoji} *GOLD* {s['direction']}  —  *{s['confidence']}%*\n"
        f"`{conf_bar}`\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"{bias_emoji} *Bias: {s['bias_label']} @ {s['bias_score']:+.2f}*\n"
        f"`{bias_bar}`\n"
        f"{setup_line}"
        f"🕐 {s['session']} | 💰 `{s['price']}`\n"
        f"📊 {s['regime']} | VIX {s['vix']} ({s['vix_trend']})\n"
        f"💵 DXY: {s['dxy_trend']}\n"
        f"{plan_text}"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"*Signal:*\n{reasons}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"*Bias drivers:*\n{bias_reasons}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"_Gold Specialist — human filter required._"
    )
