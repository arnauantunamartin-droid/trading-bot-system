"""
Motor de análisis técnico — optimizado para intradía (15min)
"""

import logging
from datetime import datetime, timezone
from models import WebhookPayload, TradingSignal

logger = logging.getLogger("trading_bot.analyzer")


class TradingAnalyzer:

    def analyze(self, data: WebhookPayload) -> TradingSignal:
        score = 0.0
        reasons = []
        indicators_used = []

        if data.rsi is not None:
            indicators_used.append("RSI")
            s, r = self._score_rsi(data.rsi)
            score += s
            if r: reasons.append(r)

        if data.macd is not None and data.signal is not None:
            indicators_used.append("MACD")
            s, r = self._score_macd(data.macd, data.signal)
            score += s
            if r: reasons.append(r)

        if data.ema_50 is not None and data.ema_200 is not None:
            indicators_used.append("EMA20/50")
            s, r = self._score_ema_cross(data.ema_50, data.ema_200)
            score += s
            if r: reasons.append(r)

        if data.ema_50 is not None or data.ema_200 is not None:
            indicators_used.append("Precio/EMA")
            s, r = self._score_price_vs_ema(data.price, data.ema_50, data.ema_200)
            score += s
            if r: reasons.append(r)

        if data.bb_upper is not None and data.bb_lower is not None:
            indicators_used.append("Bollinger")
            s, r = self._score_bollinger(data.price, data.bb_upper, data.bb_lower)
            score += s
            if r: reasons.append(r)

        if data.volume is not None and data.atr is not None:
            indicators_used.append("Volumen")
            avg_vol = data.atr * 1000  # aproximacion de volumen medio
            s, r = self._score_volume(data.volume, avg_vol)
            score += s
            if r: reasons.append(r)

        if data.stoch_k is not None and data.stoch_d is not None:
            indicators_used.append("Stochastic")
            s, r = self._score_stochastic(data.stoch_k, data.stoch_d)
            score += s
            if r: reasons.append(r)

        score = max(-100.0, min(100.0, score))
        buy_p, sell_p, hold_p = self._score_to_probabilities(score)
        recommendation = self._get_recommendation(score, data)
        confidence = self._get_confidence(score, len(indicators_used))

        return TradingSignal(
            timestamp=datetime.now(timezone.utc).isoformat(),
            symbol=data.symbol,
            price=data.price,
            score=score,
            buy_probability=buy_p,
            sell_probability=sell_p,
            hold_probability=hold_p,
            recommendation=recommendation,
            confidence=confidence,
            reason="; ".join(reasons) if reasons else "Sin señales claras",
            indicators_used=indicators_used,
        )

    def _score_divergence(self, prices, rsi_values):
        """
        Divergencia RSI:
        - Precio sube pero RSI baja → divergencia bajista (SELL)
        - Precio baja pero RSI sube → divergencia alcista (BUY)
        Peso: ±20 puntos
        """
        try:
            if prices is None or rsi_values is None:
                return 0, ""
            if len(prices) < 5 or len(rsi_values) < 5:
                return 0, ""

            # Comparar ultimas 5 velas
            price_trend = float(prices.iloc[-1]) - float(prices.iloc[-5])
            rsi_trend   = float(rsi_values.iloc[-1]) - float(rsi_values.iloc[-5])

            # Divergencia bajista: precio sube, RSI baja
            if price_trend > 0 and rsi_trend < -3:
                return -20, f"Divergencia bajista RSI (precio+{price_trend:.1f}, RSI{rsi_trend:.1f})"

            # Divergencia alcista: precio baja, RSI sube
            if price_trend < 0 and rsi_trend > 3:
                return +20, f"Divergencia alcista RSI (precio{price_trend:.1f}, RSI+{rsi_trend:.1f})"

            return 0, ""
        except:
            return 0, ""

    def _score_volume(self, volume, avg_volume):
        """Volumen: confirma o debilita la señal. Peso ±15 puntos."""
        if not volume or not avg_volume or avg_volume == 0:
            return 0, ""
        ratio = volume / avg_volume
        if ratio >= 2.0:
            return 15, f"Volumen muy alto ({ratio:.1f}x media) → señal fuerte"
        elif ratio >= 1.5:
            return 8, f"Volumen alto ({ratio:.1f}x media)"
        elif ratio <= 0.5:
            return -10, f"Volumen bajo ({ratio:.1f}x media) → señal débil"
        return 0, f"Volumen normal ({ratio:.1f}x media)"

    def _score_rsi(self, rsi):
        if rsi >= 75:   return -30, f"RSI={rsi:.0f} → sobrecompra fuerte"
        if rsi >= 65:   return -15, f"RSI={rsi:.0f} → sobrecompra"
        if rsi >= 55:   return -5,  f"RSI={rsi:.0f} → zona alta"
        if rsi <= 25:   return +30, f"RSI={rsi:.0f} → sobreventa fuerte"
        if rsi <= 35:   return +15, f"RSI={rsi:.0f} → sobreventa"
        if rsi <= 45:   return +5,  f"RSI={rsi:.0f} → zona baja"
        return 0, f"RSI={rsi:.0f} → neutral"

    def _score_macd(self, macd, signal):
        diff = macd - signal
        # Normalizar diff por magnitud para evitar que domine
        if abs(diff) > 0:
            norm = min(abs(diff) / max(abs(macd), abs(signal), 0.01), 1.0)
        else:
            norm = 0
        pts = norm * 20
        if diff > 0:   return +pts, f"MACD alcista (diff={diff:.2f})"
        elif diff < 0: return -pts, f"MACD bajista (diff={diff:.2f})"
        return 0, "MACD neutral"

    def _score_ema_cross(self, ema_fast, ema_slow):
        diff_pct = ((ema_fast - ema_slow) / ema_slow) * 100
        if diff_pct > 1:    return +20, f"EMA rápida > EMA lenta ({diff_pct:.2f}%) alcista"
        if diff_pct > 0:    return +8,  f"EMA rápida ligeramente > EMA lenta"
        if diff_pct < -1:   return -20, f"EMA rápida < EMA lenta ({abs(diff_pct):.2f}%) bajista"
        return -8, f"EMA rápida ligeramente < EMA lenta"

    def _score_price_vs_ema(self, price, ema_fast, ema_slow):
        score = 0
        msgs = []
        if ema_fast:
            d = ((price - ema_fast) / ema_fast) * 100
            pts = max(-10, min(+10, d * 3))
            score += pts
            msgs.append(f"Precio {'sobre' if d>0 else 'bajo'} EMA rápida {abs(d):.1f}%")
        if ema_slow:
            d = ((price - ema_slow) / ema_slow) * 100
            pts = max(-8, min(+8, d * 2))
            score += pts
        return score, "; ".join(msgs)

    def _score_bollinger(self, price, bb_upper, bb_lower):
        rng = bb_upper - bb_lower
        if rng == 0: return 0, ""
        pos = (price - bb_lower) / rng
        if pos >= 1.0:  return -15, "Precio sobre Banda Superior"
        if pos >= 0.85: return -8,  "Precio cerca Banda Superior"
        if pos <= 0.0:  return +15, "Precio bajo Banda Inferior"
        if pos <= 0.15: return +8,  "Precio cerca Banda Inferior"
        return 0, ""

    def _score_stochastic(self, k, d):
        avg = (k + d) / 2
        cross = k - d
        base = -10 if avg >= 80 else (+10 if avg <= 20 else 0)
        cross_pts = +3 if cross > 2 else (-3 if cross < -2 else 0)
        label = "Stoch sobrecompra" if avg >= 80 else ("Stoch sobreventa" if avg <= 20 else "")
        return base + cross_pts, label

    def _score_to_probabilities(self, score):
        norm = score / 100.0
        intensity = abs(norm)
        min_hold = 0.08
        if norm > 0:
            buy  = 0.45 + intensity * 0.50
            hold = max(min_hold, 1 - buy - 0.05)
            sell = max(0.02, 1 - buy - hold)
        elif norm < 0:
            sell = 0.45 + intensity * 0.50
            hold = max(min_hold, 1 - sell - 0.05)
            buy  = max(0.02, 1 - sell - hold)
        else:
            buy = 0.33; sell = 0.33; hold = 0.34
        t = buy + sell + hold
        return round(buy/t*100,2), round(sell/t*100,2), round(hold/t*100,2)

    def _get_recommendation(self, score, data=None):
        if data is not None:
            ema_fast = getattr(data, "ema_50", None)
            ema_slow = getattr(data, "ema_200", None)
            if ema_fast and ema_slow:
                if score >= 20 and ema_fast < ema_slow:
                    return "HOLD"
                if score <= -20 and ema_fast > ema_slow:
                    return "HOLD"
        if score >= 20:  return "BUY"
        if score <= -20: return "SELL"
        return "HOLD"

    def _get_confidence(self, score, n):
        a = abs(score)
        if n >= 3 and a >= 45: return "HIGH"
        if n >= 2 and a >= 20: return "MEDIUM"
        return "LOW"
