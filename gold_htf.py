import yfinance as yf
import pandas as pd
from datetime import datetime, timedelta

def _fetch_htf_trend(ticker: str, interval: str, sma_period: int):
    try:
        end = datetime.now()
        start = end - timedelta(days=365 if interval == "1wk" else 120)
        df = yf.download(ticker, start=start.strftime("%Y-%m-%d"),
                         end=end.strftime("%Y-%m-%d"),
                         interval=interval, progress=False, auto_adjust=False)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.droplevel(1)
        close = df["Close"].dropna()
        if len(close) < sma_period:
            return None
        sma = close.rolling(sma_period).mean().iloc[-1]
        return "up" if float(close.iloc[-1]) > float(sma) else "down"
    except Exception as e:
        print(f"[WARN] HTF fetch {ticker} {interval} failed: {e}")
        return None

def get_htf_trends(ticker: str) -> tuple:
    weekly = _fetch_htf_trend(ticker, "1wk", 20)
    daily = _fetch_htf_trend(ticker, "1d", 50)
    return weekly, daily
