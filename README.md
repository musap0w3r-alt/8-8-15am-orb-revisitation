# 8AM ORB Midpoint Alert Bot 🚨

Monitors your tickers live via Alpaca's free data feed and sends a Telegram message the moment price crosses the 8am ORB midpoint.

---

## Setup (10 min)

### 1. Get your Alpaca keys
- Sign up free at [alpaca.markets](https://alpaca.markets)
- Go to **Paper Trading** → API Keys → Generate
- Copy your **API Key** and **Secret Key**

### 2. Create your Telegram bot
- Open Telegram → search `@BotFather` → send `/newbot`
- Follow the steps → copy your **bot token**
- Message your bot once, then visit:
  `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`
- Copy the `"id"` number inside `"chat"` — that's your **chat ID**

### 3. Deploy to Railway (free)
1. Push this folder to a GitHub repo
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Add these **environment variables** in Railway settings:

| Variable | Value |
|---|---|
| `ALPACA_API_KEY` | your Alpaca key |
| `ALPACA_API_SECRET` | your Alpaca secret |
| `TELEGRAM_TOKEN` | your bot token |
| `TELEGRAM_CHAT_ID` | your chat ID |
| `TICKERS` | `SPY,QQQ` (or whatever you want) |

4. Railway auto-detects Python and runs `main.py` — that's it!

---

## What you'll receive on Telegram

**At 8:15am ET (after ORB locks):**
```
📊 SPY ORB Locked (2026-03-27)
High: $542.30  |  Low: $539.80
🎯 Midpoint: $541.05
Watching for cross...
```

**When price crosses the mid:**
```
🟢 SPY crossed ORB Mid UP
Price: $541.10  |  Mid: $541.05
🕐 10:23:45 AM ET — hop on! 🚀
```

---

## Customization

- **Change tickers**: Update the `TICKERS` env variable, e.g. `SPY,QQQ,AAPL,TSLA`
- **Change ORB window**: Edit `ORB_START` and `ORB_END` in `main.py`
- The bot resets automatically each new trading day
- Alerts reset after each cross so you get notified every time it crosses back
