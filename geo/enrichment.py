"""Geospatial enrichment module for the Patient Digital Twin.

Enriches patient risk profiles with location-based environmental factors:
- Air quality (AQI / PM2.5)
- Weather (heat index, humidity)
- Disease prevalence in area
- Nearest hospital capacity
- Pollen/allergen levels
"""
from __future__ import annotations

import math
import random
from typing import Dict, Any, Optional, Tuple


class GeoContextEnricher:
    """Enrich patient risk with geospatial and environmental context."""

    def __init__(self):
        # Demo environmental data keyed by approximate region
        self._demo_env_data = {
            "urban_northeast": {"aqi": 85, "pm25": 22.5, "heat_index": 88, "pollen": "high",
                                "nearest_er_miles": 1.2, "er_capacity_pct": 78},
            "suburban_midwest": {"aqi": 45, "pm25": 8.2, "heat_index": 75, "pollen": "medium",
                                 "nearest_er_miles": 4.5, "er_capacity_pct": 55},
            "rural_south": {"aqi": 55, "pm25": 12.0, "heat_index": 95, "pollen": "very_high",
                            "nearest_er_miles": 18.0, "er_capacity_pct": 92},
        }
        # Disease prevalence by region (per 100k)
        self._prevalence = {
            "urban_northeast": {"covid": 45, "flu": 120, "rsv": 30},
            "suburban_midwest": {"covid": 22, "flu": 85, "rsv": 18},
            "rural_south": {"covid": 35, "flu": 95, "rsv": 25},
        }

    def enrich(self, lat: float, lng: float, patient_conditions: list) -> Dict[str, Any]:
        """Get full geospatial context for a patient location."""
        region = self._classify_region(lat, lng)
        env = self._demo_env_data.get(region, self._demo_env_data["suburban_midwest"])
        prevalence = self._prevalence.get(region, {})

        risk_modifiers = self._calculate_risk_modifiers(env, patient_conditions)

        return {
            "region": region,
            "coordinates": {"lat": lat, "lng": lng},
            "environment": {
                "aqi": env["aqi"],
                "aqi_category": self._aqi_category(env["aqi"]),
                "pm25_ugm3": env["pm25"],
                "heat_index_f": env["heat_index"],
                "pollen_level": env["pollen"],
            },
            "healthcare_access": {
                "nearest_er_miles": env["nearest_er_miles"],
                "er_capacity_pct": env["er_capacity_pct"],
                "er_status": "crowded" if env["er_capacity_pct"] > 80 else "available",
            },
            "disease_prevalence": prevalence,
            "risk_modifiers": risk_modifiers,
        }

    def _classify_region(self, lat: float, lng: float) -> str:
        """Classify coordinates into a demo region."""
        if lat > 40:
            return "urban_northeast"
        elif lat > 35:
            return "suburban_midwest"
        else:
            return "rural_south"

    def _aqi_category(self, aqi: int) -> str:
        if aqi <= 50:
            return "good"
        elif aqi <= 100:
            return "moderate"
        elif aqi <= 150:
            return "unhealthy_sensitive"
        elif aqi <= 200:
            return "unhealthy"
        else:
            return "hazardous"

    def _calculate_risk_modifiers(self, env: Dict[str, Any], conditions: list) -> Dict[str, float]:
        """Calculate how environmental factors modify patient risk."""
        modifiers = {}

        # Air quality impact on respiratory patients
        respiratory_conditions = {"copd", "asthma", "pulmonary_fibrosis"}
        if any(c.lower() in respiratory_conditions for c in conditions):
            if env["aqi"] > 100:
                modifiers["respiratory_exacerbation"] = 1.0 + (env["aqi"] - 100) / 100
            elif env["pollen"] in ("high", "very_high"):
                modifiers["allergen_trigger"] = 1.3

        # Heat impact on cardiac patients
        cardiac_conditions = {"heart_failure", "coronary_artery_disease", "hypertension"}
        if any(c.lower() in cardiac_conditions for c in conditions):
            if env["heat_index"] > 90:
                modifiers["heat_cardiac_stress"] = 1.0 + (env["heat_index"] - 90) / 20

        # ER access modifier
        if env["nearest_er_miles"] > 10:
            modifiers["delayed_care_risk"] = 1.2
        if env["er_capacity_pct"] > 85:
            modifiers["er_wait_time_risk"] = 1.15

        return modifiers
