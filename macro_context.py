import yfinance as yf
import pandas as pd
import logging

logger = logging.getLogger("macro")

def get_macro_context():
    """
    Descarga datos macro y devuelve un contexto del mercado.
    Retorna dict con señales y ajuste de score.
    """
    try:
        tickers = {
            "DXY":   "DX-Y.NYB",
            "SP500": "^GSPC",
            "GOLD":  "GC=F",
            "ETH":   "ETH-USD",
            "BTC":   "BTC-USD",
        }

        data = {}
        for name, ticker in tickers.items():
            try:
                df = yf.download(ticker, period="5d", interval="1h", progress=False, auto_adjust=True)
                if df.empty:
                    continue
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.droplevel(1)
                close = df["Close"].dropna()
                if len(close) < 2:
                    continue
                precio_actual  = float(close.iloc[-1])
                precio_anterior = float(close.iloc[-24]) if len(close) >= 24 else float(close.iloc[0])
                cambio_24h = ((precio_actual - precio_anterior) / precio_anterior) * 100
                data[name] = {"price": round(precio_actual, 4), "change_24h": round(cambio_24h, 2)}
            except:
                pass

        señales = []
        ajuste  = 0

        # DXY — Dólar
        if "DXY" in data:
            dxy = data["DXY"]["change_24h"]
            if dxy > 0.5:
                ajuste -= 15
                señales.append(f"DXY sube {dxy:+.1f}% → presión bajista en crypto")
            elif dxy < -0.5:
                ajuste += 15
                señales.append(f"DXY baja {dxy:+.1f}% → favorable para crypto")
            else:
                señales.append(f"DXY neutral ({dxy:+.1f}%)")

        # SP500 — Risk on/off
        if "SP500" in data:
            sp = data["SP500"]["change_24h"]
            if sp > 0.5:
                ajuste += 10
                señales.append(f"SP500 sube {sp:+.1f}% → risk-on")
            elif sp < -0.5:
                ajuste -= 10
                señales.append(f"SP500 baja {sp:+.1f}% → risk-off")
            else:
                señales.append(f"SP500 neutral ({sp:+.1f}%)")

        # GOLD — Miedo/avaricia
        if "GOLD" in data:
            gold = data["GOLD"]["change_24h"]
            if gold > 0.5:
                ajuste -= 8
                señales.append(f"Oro sube {gold:+.1f}% → aversión al riesgo")
            elif gold < -0.5:
                ajuste += 8
                señales.append(f"Oro baja {gold:+.1f}% → apetito por riesgo")

        # ETH/BTC ratio
        if "ETH" in data and "BTC" in data:
            eth_change = data["ETH"]["change_24h"]
            btc_change = data["BTC"]["change_24h"]
            diff = eth_change - btc_change
            if diff > 1:
                señales.append(f"ETH supera BTC ({diff:+.1f}%) → altseason posible")
            elif diff < -1:
                señales.append(f"BTC supera ETH ({diff:+.1f}%) → dominancia BTC")

        ajuste = max(-30, min(+30, ajuste))

        return {
            "data":    data,
            "señales": señales,
            "ajuste":  ajuste,
            "contexto": "RISK-ON" if ajuste > 5 else ("RISK-OFF" if ajuste < -5 else "NEUTRAL")
        }

    except Exception as e:
        logger.error(f"Error macro: {e}")
        return {"data": {}, "señales": [], "ajuste": 0, "contexto": "NEUTRAL"}
