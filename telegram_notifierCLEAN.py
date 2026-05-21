import urllib.request
import urllib.parse
import ssl
import os
import certifi

TOKEN   = os.environ.get("TELEGRAM_TOKEN", "YOUR_TOKEN_HERE")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "YOUR_CHAT_ID_HERE")

NOMBRES = {
    "XAUUSD": "Oro",
    "XTIUSD": "Oil",
    "BTC-USD": "Bitcoin",
    "ETH-USD": "Ethereum",
    "NQ100": "NASDAQ",
    "SP500": "SP500",
}

def enviar_mensaje(texto):
    try:
        url  = "https://api.telegram.org/bot" + TOKEN + "/sendMessage"
        data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": texto}).encode("utf-8")
        req  = urllib.request.Request(url, data=data)
        ctx  = ssl.create_default_context(cafile=certifi.where())
        urllib.request.urlopen(req, context=ctx, timeout=5)
        print("Telegram enviado OK")
    except Exception as e:
        print("Error: " + str(e))

def mercado_abierto(symbol):
    from datetime import datetime
    hora = datetime.now().hour
    minuto = datetime.now().minute
    dia = datetime.now().weekday()
    if dia >= 5:
        return symbol in ("BTC-USD", "ETH-USD")
    if symbol in ("SP500", "NQ100"):
        if hora < 15 or (hora == 15 and minuto < 30) or hora >= 22:
            return False
    if symbol in ("XAUUSD", "XTIUSD"):
        if hora < 9 or hora >= 22:
            return False
    return True

def notificar_senal_sabio(result, niveles):
    from sabio_risk import can_trade, load_state
    state = load_state()
    allowed, msg = can_trade(state)
    if not allowed:
        print(f"  SABIO BLOCK: {msg}")
        return
    notificar_senal(result, niveles)

def notificar_senal(result, niveles):
    rec  = result.get("recommendation", "HOLD")
    conf = result.get("confidence", "LOW")
    if rec == "HOLD" or conf == "LOW":
        return
    if not mercado_abierto(result.get("symbol", "")):
        return
    symbol = result["symbol"]
    nombre = NOMBRES.get(symbol, symbol)
    accion = "COMPRA" if rec == "BUY" else "VENDE"
    lines = [
        accion + " " + nombre,
        "Precio: " + str(result["price"]),
        "Score: " + str(result["score"]),
        "Confianza: " + conf,
        "BUY: " + str(result["buy_probability"]) + "% SELL: " + str(result["sell_probability"]) + "%",
    ]
    if niveles and "stop_loss" in niveles:
        lines.append("Stop Loss: " + str(niveles["stop_loss"]))
        lines.append("Take Profit: " + str(niveles["take_profit"]))
    lines.append("Solo educativo")
    enviar_mensaje("\n".join(lines))
