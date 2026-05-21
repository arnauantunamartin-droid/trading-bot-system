"""
Almacenamiento de señales en CSV con estadísticas básicas.
"""

import csv
import os
import logging
from datetime import datetime
from pathlib import Path
from models import TradingSignal

logger = logging.getLogger("trading_bot.storage")

CSV_PATH = Path("signals_history.csv")

HEADERS = [
    "timestamp", "symbol", "price", "score",
    "buy_probability", "sell_probability", "hold_probability",
    "recommendation", "confidence", "reason", "indicators_used"
]


class SignalStorage:
    """Persiste señales en CSV y calcula estadísticas."""

    def __init__(self, path: Path = CSV_PATH):
        self.path = path
        self._ensure_file()

    def _ensure_file(self):
        """Crea el CSV con headers si no existe."""
        if not self.path.exists():
            with open(self.path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=HEADERS)
                writer.writeheader()
            logger.info(f"📁 CSV creado: {self.path}")

    def save(self, signal: TradingSignal):
        """Añade una señal al CSV."""
        try:
            row = {
                "timestamp":        signal.timestamp,
                "symbol":           signal.symbol,
                "price":            signal.price,
                "score":            round(signal.score, 2),
                "buy_probability":  round(signal.buy_probability, 2),
                "sell_probability": round(signal.sell_probability, 2),
                "hold_probability": round(signal.hold_probability, 2),
                "recommendation":   signal.recommendation,
                "confidence":       signal.confidence,
                "reason":           signal.reason,
                "indicators_used":  "|".join(signal.indicators_used),
            }
            with open(self.path, "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=HEADERS)
                writer.writerow(row)
            logger.debug(f"💾 Señal guardada: {signal.symbol} @ {signal.timestamp}")
        except Exception as e:
            logger.error(f"❌ Error guardando señal: {e}")

    def get_all(self, limit: int = 50) -> list[dict]:
        """Devuelve las últimas N señales."""
        return self._read_csv()[-limit:]

    def get_by_symbol(self, symbol: str, limit: int = 20) -> list[dict]:
        """Filtra por símbolo."""
        all_records = self._read_csv()
        filtered = [r for r in all_records if r["symbol"] == symbol]
        return filtered[-limit:]

    def get_stats(self) -> dict:
        """Estadísticas globales del historial."""
        records = self._read_csv()
        if not records:
            return {"total_signals": 0, "message": "Sin señales registradas aún"}

        total = len(records)
        by_symbol: dict = {}
        by_recommendation: dict = {"BUY": 0, "SELL": 0, "HOLD": 0}

        for r in records:
            sym = r["symbol"]
            rec = r.get("recommendation", "HOLD")
            by_symbol[sym] = by_symbol.get(sym, 0) + 1
            by_recommendation[rec] = by_recommendation.get(rec, 0) + 1

        scores = []
        for r in records:
            try:
                scores.append(float(r["score"]))
            except (ValueError, KeyError):
                pass

        return {
            "total_signals": total,
            "by_symbol": by_symbol,
            "by_recommendation": by_recommendation,
            "avg_score": round(sum(scores) / len(scores), 2) if scores else 0,
            "max_score": round(max(scores), 2) if scores else 0,
            "min_score": round(min(scores), 2) if scores else 0,
            "last_signal": records[-1] if records else None,
        }

    def _read_csv(self) -> list[dict]:
        """Lee el CSV completo."""
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                return list(reader)
        except Exception as e:
            logger.error(f"❌ Error leyendo CSV: {e}")
            return []
