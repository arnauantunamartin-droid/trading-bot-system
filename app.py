"""
Trading Bot - Análisis probabilístico de señales de TradingView
SOLO EDUCATIVO - No ejecuta trades reales
"""

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
import uvicorn
import logging
from datetime import datetime

from models import WebhookPayload, TradingSignal
from analyzer import TradingAnalyzer
from storage import SignalStorage
from logger_config import setup_logger

# ── Setup ──────────────────────────────────────────────────────────────────────
logger = setup_logger("trading_bot")
app = FastAPI(
    title="Trading Bot - Análisis Probabilístico",
    description="Bot educativo para XAUUSD y XTIUSD",
    version="1.0.0"
)

analyzer = TradingAnalyzer()
storage = SignalStorage()

# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {
        "status": "online",
        "bot": "Trading Analyzer v1.0",
        "disclaimer": "Solo análisis educativo - No ejecuta trades reales",
        "endpoints": ["/webhook", "/history", "/history/{symbol}", "/stats"]
    }


@app.post("/webhook")
async def receive_webhook(payload: WebhookPayload):
    """
    Recibe alertas de TradingView y devuelve probabilidades de trading.
    
    Ejemplo de payload desde TradingView:
    {
        "symbol": "XAUUSD",
        "price": 2035.5,
        "rsi": 68,
        "macd": 1.2,
        "signal": 0.8,
        "ema_50": 2020,
        "ema_200": 1980
    }
    """
    logger.info(f"📨 Webhook recibido → {payload.symbol} @ ${payload.price}")

    try:
        # Analizar señal
        result: TradingSignal = analyzer.analyze(payload)

        # Guardar en CSV
        storage.save(result)

        logger.info(
            f"✅ {result.symbol} | "
            f"BUY:{result.buy_probability}% "
            f"SELL:{result.sell_probability}% "
            f"HOLD:{result.hold_probability}% | "
            f"Score: {result.score}"
        )

        return result.to_dict()

    except Exception as e:
        logger.error(f"❌ Error procesando webhook: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error interno: {str(e)}")


@app.get("/history")
async def get_history(limit: int = 50):
    """Devuelve el historial completo de señales."""
    records = storage.get_all(limit=limit)
    return {"count": len(records), "signals": records}


@app.get("/history/{symbol}")
async def get_history_by_symbol(symbol: str, limit: int = 20):
    """Devuelve el historial filtrado por símbolo."""
    symbol = symbol.upper()
    if symbol not in ["XAUUSD", "XTIUSD"]:
        raise HTTPException(status_code=400, detail="Símbolo no soportado. Usa XAUUSD o XTIUSD")
    records = storage.get_by_symbol(symbol, limit=limit)
    return {"symbol": symbol, "count": len(records), "signals": records}


@app.get("/stats")
async def get_stats():
    """Estadísticas globales del bot."""
    return storage.get_stats()


# ── Run ────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  🤖 Trading Bot - Análisis Probabilístico")
    print("  ⚠️  SOLO EDUCATIVO - No ejecuta trades reales")
    print("=" * 60)
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
