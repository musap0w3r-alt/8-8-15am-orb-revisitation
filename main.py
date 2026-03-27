import asyncio
import os
import requests
from datetime import datetime, time as dtime
import pytz
from alpaca.data.live import StockDataStream
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame

# ── Config (set these in your Railway/Render environment variables) ──
API_KEY       = os.environ["ALPACA_API_KEY"]
API_SECRET    = os.environ["ALPACA_API_SECRET"]
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
TELEGRAM_CHAT  = os.environ["TELEGRAM_CHAT_ID"]
TICKERS        = os.environ.get("TICKERS", "SPY,QQQ").split(",")  # comma-separated

ET = pytz.timezone("America/New_York")
ORB_START = dtime(8, 0)   # 8:00am ET
ORB_END   = dtime(8, 15)  # 8:15am ET  (15-min ORB)

# ── State per ticker ───────────────────────────────────────────────────
state = {
    ticker: {
        "orb_high": None,
        "orb_low": None,
        "orb_mid": None,
        "orb_set": False,
        "alerted_above": False,
        "alerted_below": False,
        "last_price": None,
        "last_date": None,
    }
    for ticker in TICKERS
}


def send_telegram(msg: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    try:
        requests.post(url, json={"chat_id": TELEGRAM_CHAT, "text": msg, "parse_mode": "HTML"}, timeout=5)
    except Exception as e:
        print(f"Telegram error: {e}")


def reset_state(ticker: str, today):
    s = state[ticker]
    s["orb_high"] = None
    s["orb_low"]  = None
    s["orb_mid"]  = None
    s["orb_set"]  = False
    s["alerted_above"] = False
    s["alerted_below"] = False
    s["last_date"] = today
    print(f"[{ticker}] State reset for {today}")


def process_price(ticker: str, price: float, ts: datetime):
    s = state[ticker]
    now_et = ts.astimezone(ET)
    today  = now_et.date()
    now_t  = now_et.time()

    # Reset each new day
    if s["last_date"] != today:
        reset_state(ticker, today)

    # ── Inside ORB window: track high/low ──────────────────────────
    if ORB_START <= now_t < ORB_END:
        if s["orb_high"] is None:
            s["orb_high"] = price
            s["orb_low"]  = price
        else:
            s["orb_high"] = max(s["orb_high"], price)
            s["orb_low"]  = min(s["orb_low"],  price)
        s["last_price"] = price
        return

    # ── After ORB window: lock in midpoint once ────────────────────
    if not s["orb_set"] and s["orb_high"] is not None:
        s["orb_mid"] = (s["orb_high"] + s["orb_low"]) / 2
        s["orb_set"] = True
        mid = s["orb_mid"]
        print(f"[{ticker}] ORB locked → High={s['orb_high']:.2f}  Low={s['orb_low']:.2f}  Mid={mid:.2f}")
        send_telegram(
            f"📊 <b>{ticker}</b> ORB Locked ({today})\n"
            f"High: <b>${s['orb_high']:.2f}</b>  |  Low: <b>${s['orb_low']:.2f}</b>\n"
            f"🎯 Midpoint: <b>${mid:.2f}</b>\n"
            f"Watching for cross..."
        )

    if not s["orb_set"]:
        return

    mid  = s["orb_mid"]
    prev = s["last_price"]
    s["last_price"] = price

    if prev is None:
        return

    # ── Cross detection ────────────────────────────────────────────
    crossed_up   = prev < mid <= price
    crossed_down = prev > mid >= price

    if crossed_up and not s["alerted_above"]:
        s["alerted_above"] = True
        s["alerted_below"] = False   # reset so it can alert again if crosses back
        send_telegram(
            f"🟢 <b>{ticker}</b> crossed ORB Mid <b>UP</b>\n"
            f"Price: <b>${price:.2f}</b>  |  Mid: <b>${mid:.2f}</b>\n"
            f"🕐 {now_et.strftime('%I:%M:%S %p')} ET — hop on! 🚀"
        )
        print(f"[{ticker}] ✅ Crossed MID UP @ {price:.2f}")

    elif crossed_down and not s["alerted_below"]:
        s["alerted_below"] = True
        s["alerted_above"] = False
        send_telegram(
            f"🔴 <b>{ticker}</b> crossed ORB Mid <b>DOWN</b>\n"
            f"Price: <b>${price:.2f}</b>  |  Mid: <b>${mid:.2f}</b>\n"
            f"🕐 {now_et.strftime('%I:%M:%S %p')} ET — hop on! 👀"
        )
        print(f"[{ticker}] ✅ Crossed MID DOWN @ {price:.2f}")


async def main():
    print(f"Starting ORB Alert | Tickers: {TICKERS}")
    send_telegram(f"✅ ORB Alert bot started!\nWatching: <b>{', '.join(TICKERS)}</b>\nORB window: 8:00–8:15am ET")

    stream = StockDataStream(API_KEY, API_SECRET)

    async def on_bar(bar):
        process_price(bar.symbol, float(bar.close), bar.timestamp)

    async def on_trade(trade):
        process_price(trade.symbol, float(trade.price), trade.timestamp)

    # Subscribe to live trades for real-time tick data
    stream.subscribe_trades(on_trade, *TICKERS)

    print("Websocket connected. Listening for trades...")
    await stream.run()


if __name__ == "__main__":
    asyncio.run(main())
