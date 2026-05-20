📈 Algorithmic Trading Bot System
An automated trading signal system built with Python, covering major financial assets including commodities, cryptocurrencies, and equity indices. Generates real-time alerts via Telegram to a premium channel.

🚀 Features
	•	Multi-asset coverage: XAUUSD (Gold), XTIUSD (Oil), BTC, ETH, NASDAQ, S&P500
	•	Technical analysis engine: RSI, MACD, EMA, Bollinger Bands, Stochastic Oscillator, ATR
	•	Macro context integration: Fear & Greed Index for sentiment-based filtering
	•	Prop firm compliance module: Risk management rules aligned with funded account requirements (SabioTrade)
	•	Real-time Telegram alerts: Signals delivered instantly to a private premium channel
	•	Modular architecture: 7 independent scripts for maintainability and scalability

  🛠️ Tech Stack
	•	Language: Python 3.12
	•	Framework: FastAPI
	•	Indicators: Custom-built technical analysis modules
	•	Notifications: Telegram Bot API
	•	Data: Real-time market feeds
	•	Risk module: sabio_risk.py — prop firm drawdown and daily loss limit compliance

  📁 Project Structure
  trading-bot/
│
├── main.py                 # Entry point, FastAPI app
├── signals.py              # Signal generation logic
├── indicators.py           # RSI, MACD, EMA, BB, Stochastic, ATR
├── macro_context.py        # Fear & Greed Index integration
├── sabio_risk.py           # Prop firm risk management
├── telegram_alerts.py      # Telegram Bot notification system
└── config.py               # Asset configuration and parameters

📊 Signal Logic
Each asset is analyzed across multiple timeframes using a combination of:
	•	Trend filters via EMA crossovers
	•	Momentum confirmation via RSI and Stochastic
	•	Volatility measurement via ATR and Bollinger Bands
	•	Trend strength via MACD histogram
	•	Market sentiment via Fear & Greed Index
Signals are only triggered when multiple indicators align, reducing false positives.

⚠️ Risk Management
The sabio_risk.py module enforces:
	•	Maximum daily loss limits
	•	Trailing drawdown controls
	•	Position sizing rules
Designed to comply with prop firm funded account rules (SabioTrade $35K Plan Llama).

📬 Telegram Integration
Alerts are sent in real-time to a private Telegram premium channel via @ElmeuTradingBot_bot, including:
	•	Asset and direction (LONG/SHORT)
	•	Entry, Take Profit and Stop Loss levels
	•	Signal confidence based on indicator confluence

  
