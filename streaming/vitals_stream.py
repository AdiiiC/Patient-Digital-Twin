"""Simulated real-time vital signs streaming pipeline.

In production, this would be Kafka → Flink. For demo, we simulate
the streaming with synthetic patient vitals data.
"""
from __future__ import annotations

import random
import math
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional


class VitalsSimulator:
    """Generate realistic patient vital signs with optional deterioration patterns."""

    def __init__(self, patient_id: str, baseline: Optional[Dict[str, float]] = None):
        self.patient_id = patient_id
        self.baseline = baseline or {
            "heart_rate": 72.0,
            "systolic_bp": 120.0,
            "diastolic_bp": 80.0,
            "spo2": 98.0,
            "temperature": 36.8,
            "respiratory_rate": 16.0,
            "glucose": 95.0,
        }
        self._time = datetime.utcnow() - timedelta(days=30)
        self._deterioration_start: Optional[datetime] = None
        self._deterioration_type: Optional[str] = None

    def set_deterioration(self, start_offset_hours: float, deterioration_type: str = "sepsis"):
        """Schedule a deterioration event at the given offset from current time."""
        self._deterioration_start = self._time + timedelta(hours=start_offset_hours)
        self._deterioration_type = deterioration_type

    def generate_stream(self, hours: int = 72, interval_minutes: int = 5) -> List[Dict[str, Any]]:
        """Generate a stream of vital signs readings."""
        readings = []
        num_points = (hours * 60) // interval_minutes

        for i in range(num_points):
            timestamp = self._time + timedelta(minutes=i * interval_minutes)
            reading = self._generate_reading(timestamp, i, num_points)
            readings.append(reading)

        return readings

    def _generate_reading(self, timestamp: datetime, step: int, total_steps: int) -> Dict[str, Any]:
        """Generate a single vital signs reading with circadian rhythm and optional deterioration."""
        hour = timestamp.hour
        # Circadian rhythm factor
        circadian = math.sin((hour - 6) * math.pi / 12) * 0.05

        # Deterioration factor
        det_factor = 0.0
        if self._deterioration_start and timestamp > self._deterioration_start:
            hours_into = (timestamp - self._deterioration_start).total_seconds() / 3600
            det_factor = min(hours_into / 12.0, 1.0)  # ramp over 12 hours

        reading = {
            "patient_id": self.patient_id,
            "timestamp": timestamp.isoformat(),
            "heart_rate": self._vital_with_noise(
                self.baseline["heart_rate"] * (1 + circadian + det_factor * 0.4), 3.0
            ),
            "systolic_bp": self._vital_with_noise(
                self.baseline["systolic_bp"] * (1 - det_factor * 0.2), 5.0
            ),
            "diastolic_bp": self._vital_with_noise(
                self.baseline["diastolic_bp"] * (1 - det_factor * 0.15), 3.0
            ),
            "spo2": min(100.0, self._vital_with_noise(
                self.baseline["spo2"] - det_factor * 8.0, 0.5
            )),
            "temperature": self._vital_with_noise(
                self.baseline["temperature"] + det_factor * 2.2, 0.2
            ),
            "respiratory_rate": self._vital_with_noise(
                self.baseline["respiratory_rate"] * (1 + det_factor * 0.6), 1.5
            ),
            "glucose": self._vital_with_noise(
                self.baseline["glucose"] * (1 + det_factor * 0.5), 8.0
            ),
        }
        return reading

    @staticmethod
    def _vital_with_noise(value: float, noise_std: float) -> float:
        """Add Gaussian noise to a vital sign value."""
        return round(value + random.gauss(0, noise_std), 1)


class StreamProcessor:
    """Process streaming vitals and detect anomalies in real-time."""

    def __init__(self):
        self.window_size = 12  # 1 hour at 5-min intervals
        self._buffers: Dict[str, List[Dict[str, Any]]] = {}

    def process(self, reading: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Process a single reading and return an alert if anomalous."""
        pid = reading["patient_id"]
        if pid not in self._buffers:
            self._buffers[pid] = []

        self._buffers[pid].append(reading)
        if len(self._buffers[pid]) > self.window_size:
            self._buffers[pid] = self._buffers[pid][-self.window_size:]

        return self._check_anomalies(pid)

    def _check_anomalies(self, patient_id: str) -> Optional[Dict[str, Any]]:
        """Check for anomalous patterns in the sliding window."""
        buffer = self._buffers[patient_id]
        if len(buffer) < self.window_size:
            return None

        latest = buffer[-1]
        alerts = []

        # Tachycardia
        if latest["heart_rate"] > 100:
            alerts.append(("heart_rate", "tachycardia", latest["heart_rate"]))

        # Hypotension
        if latest["systolic_bp"] < 90:
            alerts.append(("systolic_bp", "hypotension", latest["systolic_bp"]))

        # Hypoxemia
        if latest["spo2"] < 92:
            alerts.append(("spo2", "hypoxemia", latest["spo2"]))

        # Fever
        if latest["temperature"] > 38.3:
            alerts.append(("temperature", "fever", latest["temperature"]))

        # Tachypnea
        if latest["respiratory_rate"] > 22:
            alerts.append(("respiratory_rate", "tachypnea", latest["respiratory_rate"]))

        # Trend detection: sustained HR increase
        hr_values = [r["heart_rate"] for r in buffer]
        if all(hr_values[i] < hr_values[i + 1] for i in range(len(hr_values) - 4, len(hr_values) - 1)):
            alerts.append(("heart_rate", "rising_trend", hr_values[-1]))

        if not alerts:
            return None

        severity = "critical" if any(a[1] in ("hypoxemia", "hypotension") for a in alerts) else "high"

        return {
            "patient_id": patient_id,
            "timestamp": latest["timestamp"],
            "severity": severity,
            "alerts": [{"vital": a[0], "condition": a[1], "value": a[2]} for a in alerts],
        }
