"""Time-series forecasting for patient vitals using trend analysis."""
from __future__ import annotations

import numpy as np
from typing import List, Dict, Any


class VitalsForecast:
    """Forecast future vital signs using exponential smoothing + trend detection."""

    def __init__(self, alpha: float = 0.3, beta: float = 0.1):
        self.alpha = alpha
        self.beta = beta

    def forecast(self, history: List[float], horizon: int = 12) -> Dict[str, Any]:
        """Double exponential smoothing forecast.

        Args:
            history: Historical values (at least 10 points)
            horizon: Number of steps to forecast
        """
        if len(history) < 5:
            return {"forecast": [], "trend": "insufficient_data"}

        # Initialize
        level = history[0]
        trend = (history[1] - history[0]) if len(history) > 1 else 0

        levels = [level]
        trends = [trend]

        # Fit
        for i in range(1, len(history)):
            new_level = self.alpha * history[i] + (1 - self.alpha) * (level + trend)
            new_trend = self.beta * (new_level - level) + (1 - self.beta) * trend
            level = new_level
            trend = new_trend
            levels.append(level)
            trends.append(trend)

        # Forecast
        forecasted = []
        ci_lower = []
        ci_upper = []
        residuals = [abs(history[i] - levels[i]) for i in range(len(history))]
        std_err = float(np.std(residuals)) if residuals else 1.0

        for h in range(1, horizon + 1):
            point = level + trend * h
            margin = 1.96 * std_err * np.sqrt(h)
            forecasted.append(round(point, 2))
            ci_lower.append(round(point - margin, 2))
            ci_upper.append(round(point + margin, 2))

        # Trend classification
        if trend > 0.5:
            trend_dir = "rising"
        elif trend < -0.5:
            trend_dir = "falling"
        else:
            trend_dir = "stable"

        return {
            "forecast": forecasted,
            "ci_lower": ci_lower,
            "ci_upper": ci_upper,
            "trend": trend_dir,
            "trend_magnitude": round(float(trend), 4),
            "std_error": round(std_err, 4),
        }

    def forecast_all_vitals(self, vitals_history: List[Dict[str, float]], horizon: int = 12) -> Dict[str, Any]:
        """Forecast all vital signs from a history of readings."""
        vital_keys = ["heart_rate", "systolic_bp", "diastolic_bp", "spo2", "temperature", "respiratory_rate"]
        results = {}

        for key in vital_keys:
            values = [v.get(key, 0) for v in vitals_history if key in v]
            if values:
                results[key] = self.forecast(values, horizon)

        return results
