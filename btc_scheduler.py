import time, json, urllib.request, logging
from datetime import datetime
from binance.client import Client
import pandas as pd
import pandas_ta as ta

from risk_manager import calcular_niveles, imprimir_niveles
from telegram_notifier import notificar_senal

BOT_URL       = "http://localhost:8000/webhook"
INTERVAL_SECS = 300

# Confirmacion de señal en 2 ciclos consecutivos
last_signal = {"recommendation": None, "count": 0}

client = Client()  # Sin API key para datos publicos

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)-8s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
logger = logging.getLogger("btc_scheduler")

def fetch_btc():
    try:
        klines = client.get_klines(symbol="BTCUSDT", interval=Client.KLINE_INTERVAL_15MINUTE, limit=200)
        df = pd.DataFrame(klines, columns=[
            "timestamp","open","high","low","close","volume",
            "close_time","quote_volume","trades","taker_buy_base",
            "taker_buy_quote","ignore"
        ])
        df["close"] = pd.to_numeric(df["close"])
        df["high"]  = pd.to_numeric(df["high"])
        df["low"]   = pd.to_numeric(df["low"])
        close = df["close"]
        high  = df["high"]
        low   = df["low"]

        rsi     = ta.rsi(close, length=14)
        macd_df = ta.macd(close, fast=12, slow=26, signal=9)
        ema20   = ta.ema(close, length=20)
        ema50   = ta.ema(close, length=50)
        atr     = ta.atr(high, low, close, length=14)
        bb      = ta.bbands(close, length=20)
        stoch   = ta.stoch(high, low, close)

        price    = round(float(close.iloc[-1]), 2)
        rsi_val  = round(float(rsi.iloc[-1]), 2)   if rsi is not None else None
        ema20_v  = round(float(ema20.iloc[-1]), 2) if ema20 is not None else None
        ema50_v  = round(float(ema50.iloc[-1]), 2) if ema50 is not None else None
        atr_val  = round(float(atr.iloc[-1]), 2)   if atr is not None else None

        macd_val = signal_val = None
        if macd_df is not None and not macd_df.empty:
            cols = macd_df.columns.tolist()
            mc = [c for c in cols if "MACD_" in c and "s" not in c.lower() and "h" not in c.lower()]
            sc = [c for c in cols if "MACDs_" in c]
            if mc and sc:
                macd_val   = round(float(macd_df[mc[0]].iloc[-1]), 4)
                signal_val = round(float(macd_df[sc[0]].iloc[-1]), 4)

        bb_upper = bb_lower = None
        if bb is not None and not bb.empty:
            ucol = [c for c in bb.columns if "BBU" in c]
            lcol = [c for c in bb.columns if "BBL" in c]
            if ucol and lcol:
                bb_upper = round(float(bb[ucol[0]].iloc[-1]), 2)
                bb_lower = round(float(bb[lcol[0]].iloc[-1]), 2)

        stoch_k = stoch_d = None
        if stoch is not None and not stoch.empty:
            kcol = [c for c in stoch.columns if "STOCHk" in c]
            dcol = [c for c in stoch.columns if "STOCHd" in c]
            if kcol and dcol:
                stoch_k = round(float(stoch[kcol[0]].iloc[-1]), 2)
                stoch_d = round(float(stoch[dcol[0]].iloc[-1]), 2)

        payload = {"symbol": "BTC-USD", "price": price}
        if rsi_val:    payload["rsi"]      = rsi_val
        if macd_val:   payload["macd"]     = macd_val
        if signal_val: payload["signal"]   = signal_val
        if ema20_v:    payload["ema_50"]   = ema20_v
        if ema50_v:    payload["ema_200"]  = ema50_v
        if bb_upper:   payload["bb_upper"] = bb_upper
        if bb_lower:   payload["bb_lower"] = bb_lower
        if stoch_k:    payload["stoch_k"]  = stoch_k
        if stoch_d:    payload["stoch_d"]  = stoch_d
        if atr_val:    payload["atr"]      = atr_val
        return payload
    except Exception as e:
        logger.error(f"Error BTC: {e}")
        return None

def send_to_bot(payload):
    try:
        data = json.dumps(payload).encode("utf-8")
        req  = urllib.request.Request(BOT_URL, data=data, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as resp:
            return json.loads(resp.read())
    except Exception as e:
        logger.error(f"Bot no disponible: {e}")
        return None

from macro_context import get_macro_context
from sentiment import get_sentiment_adjustment

def run_cycle():
    print(f"\n{'─'*55}")
    print(f"  BTC 🔄 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} [Binance - tiempo real]")
    print(f"{'─'*55}")
    macro = get_macro_context()
    sentiment = get_sentiment_adjustment()
    payload = fetch_btc()
    if not payload:
        return
    result = send_to_bot(payload)
    if not result:
        return
    rec   = result.get("recommendation", "HOLD")
    score = result.get("score", 0)
    emoji = {"BUY":"🟢","SELL":"🔴","HOLD":"🟡"}.get(rec,"⚪")
    print(f"  {emoji} BTC-USD  \${payload['price']}  Score:{score:+.1f}  BUY:{result['buy_probability']}%  SELL:{result['sell_probability']}%  [{rec} · {result.get('confidence','?')}]")
    print(f"  📝 {result.get('reason','')[:95]}")
    atr = payload.get("atr")
    niveles = None
    if atr:
        niveles = calcular_niveles(payload["price"], atr, rec if rec != "HOLD" else "BUY")
        imprimir_niveles("BTC-USD", rec, niveles)
    else:
        print()
    score_final = result.get("score", 0) + macro["ajuste"] + sentiment["ajuste"]
    score_final = max(-100, min(100, score_final))
    print(f"  🌍 Contexto: {macro['contexto']} (ajuste: {macro['ajuste']:+.0f})")
    for s in macro["señales"]:
        print(f"     → {s}")
    print(f"  😱 Sentimiento: {sentiment['sentimiento']} (ajuste: {sentiment['ajuste']:+.0f})")
    for r in sentiment["resumen"]:
        print(f"     → {r}")
    print(f"  📊 Score final: {score_final:+.1f}")
    result["score"] = score_final
    # Confirmar señal en 2 ciclos consecutivos
    rec = result.get("recommendation", "HOLD")
    if rec != "HOLD":
        if last_signal["recommendation"] == rec:
            last_signal["count"] += 1
        else:
            last_signal["recommendation"] = rec
            last_signal["count"] = 1
        if last_signal["count"] >= 2:
            print(f"  ✅ Señal confirmada en 2 ciclos → enviando a Telegram")
            notificar_senal(result, niveles)
            last_signal["count"] = 0
        else:
            print(f"  ⏳ Señal pendiente de confirmacion (ciclo {last_signal['count']}/2)")
    else:
        last_signal["recommendation"] = None
        last_signal["count"] = 0

if __name__ == "__main__":
    print("="*55)
    print("  Bitcoin Bot — Binance tiempo real")
    print("  Sin retraso — datos directos de Binance")
    print("  ⚠️  Solo educativo")
    print("="*55)
    run_cycle()
    while True:
        print(f"\n  ⏳ Próximo análisis en 5 minutos...")
        time.sleep(INTERVAL_SECS)
        run_cycle()
