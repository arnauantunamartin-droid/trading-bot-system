SL_MULT = 0.7
TP_MULT = 1.2
TRAIL_MULT = 0.5  # Trailing stop: se mueve cuando el precio avanza 0.5x ATR

def calcular_niveles(price: float, atr: float, recommendation: str) -> dict:
    sl_dist    = round(atr * SL_MULT, 2)
    tp_dist    = round(atr * TP_MULT, 2)
    trail_dist = round(atr * TRAIL_MULT, 2)

    if recommendation == "BUY":
        sl       = round(price - sl_dist, 2)
        tp       = round(price + tp_dist, 2)
        trail_sl = round(price - trail_dist, 2)
    elif recommendation == "SELL":
        sl       = round(price + sl_dist, 2)
        tp       = round(price - tp_dist, 2)
        trail_sl = round(price + trail_dist, 2)
    else:
        return None

    return {
        "entrada":     round(price, 2),
        "stop_loss":   sl,
        "take_profit": tp,
        "trailing_sl": trail_sl,
        "sl_dist":     sl_dist,
        "tp_dist":     tp_dist,
        "trail_dist":  trail_dist,
    }

def imprimir_niveles(symbol: str, rec: str, n: dict):
    if not n:
        print(f"  ⚪ {symbol}: HOLD — sin niveles\n")
        return
    emoji = "🟢" if rec == "BUY" else "🔴"
    sl_tag = f"−${n['sl_dist']}" if rec == "BUY" else f"+${n['sl_dist']}"
    tp_tag = f"+${n['tp_dist']}" if rec == "BUY" else f"−${n['tp_dist']}"
    print(f"  {emoji} {symbol}")
    print(f"     📍 Entrada:     ${n['entrada']}")
    print(f"     🛑 Stop Loss:   ${n['stop_loss']}  ({sl_tag})")
    print(f"     🎯 Take Profit: ${n['take_profit']}  ({tp_tag})")
    print(f"     📌 Trailing SL: ${n['trailing_sl']}  (se mueve con el precio)")
    print()
