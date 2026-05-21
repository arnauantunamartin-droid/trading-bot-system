"""
Scheduler autónomo — obtiene datos reales de Yahoo Finance,
calcula indicadores técnicos y los envía al bot cada 5 minutos.

Activos: XAUUSD (Oro), XTIUSD (Petróleo), BTC-USD (Bitcoin)
Sin TradingView, sin coste.
"""

import time
import json
import urllib.request
import urllib.error
import logging
from datetime import datetime

# Importaciones con manejo de errores
try:
    import yfinance as yf
except ImportError:
    print("❌ Instala yfinance: pip install yfinance pandas-ta")
    exit(1)

try:
    import pandas as pd
    import pandas_ta as ta
except ImportError:
    print("❌ Instala pandas-ta: pip install pandas-ta")
    exit(1)

# ── Configuración ──────────────────────────────────────────────────────────────

BOT_URL       = "http://localhost:8000/webhook"
INTERVAL_SECS = 300   # 5 minutos

# Mapa: nombre legible → ticker de Yahoo Finance
ASSETS = {
    "XAUUSD": "GC=F",      # Oro (Gold Futures)
    "XTIUSD": "CL=F",      # Petróleo WTI (Crude Oil Futures)
    "BTC-USD": "BTC-USD",  # Bitcoin
}

# ── Logger ─────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)-8s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("scheduler")


# ── Funciones ──────────────────────────────────────────────────────────────────

def fetch_indicators(symbol: str, ticker: str) -> dict | None:
    """
    Descarga velas de 1h (últimas 60) desde Yahoo Finance
    y calcula RSI, MACD, EMA50, EMA200.
    """
    try:
        df = yf.download(ticker, period="60d", interval="1h", progress=False, auto_adjust=True)

        if df.empty or len(df) < 50:
            logger.warning(f"⚠️  {symbol}: datos insuficientes ({len(df)} velas)")
            return None

        # Aplanar columnas multi-index si existen
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.droplevel(1)

        close = df["Close"].dropna()

        # ── Calcular indicadores ───────────────────────────────────────────────
        rsi    = ta.rsi(close, length=14)
        macd_df = ta.macd(close, fast=12, slow=26, signal=9)
        ema50  = ta.ema(close, length=50)
        ema200 = ta.ema(close, length=200)

        # Último valor de cada indicador
        price    = round(float(close.iloc[-1]), 4)
        rsi_val  = round(float(rsi.iloc[-1]), 2)         if rsi is not None  else None
        ema50_v  = round(float(ema50.iloc[-1]), 4)       if ema50 is not None else None
        ema200_v = round(float(ema200.iloc[-1]), 4)      if ema200 is not None else None

        macd_val = signal_val = None
        if macd_df is not None and not macd_df.empty:
            cols = macd_df.columns.tolist()
            macd_col   = [c for c in cols if "MACD_" in c and "s" not in c.lower() and "h" not in c.lower()]
            signal_col = [c for c in cols if "MACDs_" in c]
            if macd_col and signal_col:
                macd_val   = round(float(macd_df[macd_col[0]].iloc[-1]), 4)
                signal_val = round(float(macd_df[signal_col[0]].iloc[-1]), 4)

        payload = {
            "symbol": symbol,
            "price":  price,
        }
        if rsi_val   is not None: payload["rsi"]     = rsi_val
        if macd_val  is not None: payload["macd"]    = macd_val
        if signal_val is not None: payload["signal"] = signal_val
        if ema50_v   is not None: payload["ema_50"]  = ema50_v
        if ema200_v  is not None: payload["ema_200"] = ema200_v

        return payload

    except Exception as e:
        logger.error(f"❌ Error obteniendo datos de {symbol}: {e}")
        return None


def send_to_bot(payload: dict) -> dict | None:
    """Envía el payload al bot y devuelve la respuesta."""
    try:
        data = json.dumps(payload).encode("utf-8")
        req  = urllib.request.Request(
            BOT_URL,
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except urllib.error.URLError as e:
        logger.error(f"❌ Bot no disponible: {e}. ¿Está corriendo app.py?")
        return None
    except Exception as e:
        logger.error(f"❌ Error enviando al bot: {e}")
        return None


def print_signal(result: dict):
    """Muestra la señal en consola de forma clara."""
    rec  = result.get("recommendation", "?")
    emoji = {"BUY": "🟢", "SELL": "🔴", "HOLD": "🟡"}.get(rec, "⚪")
    conf = result.get("confidence", "?")
    print(
        f"  {emoji} {result['symbol']:<10} "
        f"${result['price']:<12.2f} "
        f"Score: {result['score']:>+7.1f}  "
        f"BUY:{result['buy_probability']:>5.1f}%  "
        f"SELL:{result['sell_probability']:>5.1f}%  "
        f"HOLD:{result['hold_probability']:>5.1f}%  "
        f"[{rec} · {conf}]"
    )
    print(f"  📝 {result.get('reason','')[:100]}")
    print()


def run_cycle():
    """Ejecuta un ciclo completo: fetch → calcular → enviar → mostrar."""
    print(f"\n{'─'*70}")
    print(f"  🔄 Ciclo {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'─'*70}")

    for symbol, ticker in ASSETS.items():
        logger.info(f"📡 Obteniendo datos: {symbol} ({ticker})")
        payload = fetch_indicators(symbol, ticker)

        if payload is None:
            continue

        result = send_to_bot(payload)
        if result:
            print_signal(result)
        else:
            logger.warning(f"⚠️  Sin respuesta del bot para {symbol}")

        time.sleep(1)  # Pequeña pausa entre activos


# ── Main loop ──────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 70)
    print("  📈 Scheduler Autónomo — Trading Bot")
    print(f"  Activos: {', '.join(ASSETS.keys())}")
    print(f"  Intervalo: cada {INTERVAL_SECS // 60} minutos")
    print("  ⚠️  Solo educativo — No ejecuta trades reales")
    print("=" * 70)
    print("\n  Asegúrate de que app.py está corriendo en otra terminal.\n")

    # Primer ciclo inmediato
    run_cycle()

    # Bucle cada 5 minutos
    while True:
        print(f"\n  ⏳ Próximo análisis en {INTERVAL_SECS // 60} minutos... (Ctrl+C para parar)")
        time.sleep(INTERVAL_SECS)
        run_cycle()
