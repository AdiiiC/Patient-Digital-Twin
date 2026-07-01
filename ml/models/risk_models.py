"""Risk prediction models for the Patient Digital Twin.

Includes:
- Cardiac risk (based on vitals trends + labs)
- Sepsis early warning (SOFA-inspired)
- Readmission prediction
- Drug interaction risk scoring via GNN-like propagation
"""
from __future__ import annotations

import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime


class CardiacRiskModel:
    """Predict cardiac event risk from vitals history and lab values."""

    # Feature weights (simplified logistic regression coefficients)
    WEIGHTS = {
        "age_over_65": 1.2,
        "heart_rate_elevated": 0.8,
        "systolic_bp_low": 1.1,
        "spo2_low": 1.5,
        "troponin_elevated": 2.0,
        "bnp_elevated": 1.8,
        "diabetes": 0.9,
        "hypertension": 0.7,
        "smoking": 0.6,
        "cholesterol_high": 0.8,
    }

    def predict(self, patient_features: Dict[str, float],
                extra_factors: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Return cardiac risk score (0-1) with contributing factors.

        ``extra_factors`` carries pre-labeled contributions derived from the
        condition registry (e.g. {"factor": "Atrial fibrillation", "contribution": 0.9}).
        """
        score = 0.0
        factors = []

        for feature, weight in self.WEIGHTS.items():
            value = patient_features.get(feature, 0.0)
            contribution = value * weight
            score += contribution
            if contribution > 0.3:
                factors.append({"factor": feature, "contribution": round(contribution, 3)})

        for extra in extra_factors or []:
            contribution = float(extra.get("contribution", 0.0))
            score += contribution
            if contribution > 0.3:
                factors.append({"factor": extra["factor"], "contribution": round(contribution, 3)})

        # Sigmoid normalization
        risk = 1 / (1 + np.exp(-score + 3))

        return {
            "risk_type": "cardiac",
            "score": round(float(risk), 4),
            "confidence": 0.85,
            "contributing_factors": sorted(factors, key=lambda x: x["contribution"], reverse=True),
            "model_version": "cardiac_v2.1",
            "timestamp": datetime.utcnow().isoformat(),
        }


class SepsisWarningModel:
    """Early warning model for sepsis onset (SOFA-inspired scoring)."""

    THRESHOLDS = {
        "temperature_high": (38.3, 1.5),
        "temperature_low": (36.0, 1.0),
        "heart_rate_high": (90, 1.0),
        "respiratory_rate_high": (20, 1.5),
        "systolic_bp_low": (100, 2.0),
        "spo2_low": (94, 2.0),
        "wbc_high": (12000, 1.5),
        "wbc_low": (4000, 1.5),
        "lactate_high": (2.0, 2.5),
    }

    def predict(self, vitals: Dict[str, float], labs: Optional[Dict[str, float]] = None,
                baseline: float = 0.0) -> Dict[str, Any]:
        """Calculate sepsis risk from current vitals and recent labs.

        ``baseline`` adds condition-driven susceptibility (immunosuppression,
        diabetes, CKD, malignancy) sourced from the condition registry.
        """
        score = 0.0
        factors = []
        labs = labs or {}

        if baseline > 0:
            score += baseline
            factors.append({"factor": "comorbid_susceptibility", "contribution": round(baseline, 3)})

        checks = [
            ("temperature_high", vitals.get("temperature", 37.0) > 38.3),
            ("temperature_low", vitals.get("temperature", 37.0) < 36.0),
            ("heart_rate_high", vitals.get("heart_rate", 72) > 90),
            ("respiratory_rate_high", vitals.get("respiratory_rate", 16) > 20),
            ("systolic_bp_low", vitals.get("systolic_bp", 120) < 100),
            ("spo2_low", vitals.get("spo2", 98) < 94),
            ("wbc_high", labs.get("wbc", 7000) > 12000),
            ("wbc_low", labs.get("wbc", 7000) < 4000),
            ("lactate_high", labs.get("lactate", 1.0) > 2.0),
        ]

        for name, triggered in checks:
            if triggered:
                weight = self.THRESHOLDS[name][1]
                score += weight
                factors.append({"factor": name, "contribution": weight})

        risk = min(1.0, score / 10.0)

        return {
            "risk_type": "sepsis",
            "score": round(risk, 4),
            "confidence": 0.78,
            "contributing_factors": sorted(factors, key=lambda x: x["contribution"], reverse=True),
            "model_version": "sepsis_ews_v1.3",
            "hours_to_onset_estimate": max(1, int((1 - risk) * 12)) if risk > 0.3 else None,
            "timestamp": datetime.utcnow().isoformat(),
        }


class ReadmissionPredictor:
    """30-day hospital readmission risk model."""

    def predict(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """Predict readmission risk based on patient history and social determinants."""
        score = 0.0
        factors = []

        # Clinical factors
        num_conditions = len(patient_data.get("conditions", []))
        if num_conditions > 3:
            score += 0.3
            factors.append({"factor": "multiple_comorbidities", "contribution": 0.3})

        # Charlson comorbidity burden (Charlson/Deyo weighted sum)
        charlson = patient_data.get("charlson_score", 0)
        if charlson > 0:
            charlson_contribution = min(0.4, charlson * 0.06)
            score += charlson_contribution
            factors.append({"factor": "charlson_comorbidity_index", "contribution": round(charlson_contribution, 3)})

        num_meds = len(patient_data.get("medications", []))
        if num_meds > 5:
            score += 0.2
            factors.append({"factor": "polypharmacy", "contribution": 0.2})

        age = patient_data.get("age", 50)
        if age > 75:
            score += 0.25
            factors.append({"factor": "advanced_age", "contribution": 0.25})

        # Prior admissions
        prior = patient_data.get("prior_admissions_6mo", 0)
        if prior > 1:
            score += 0.35
            factors.append({"factor": "recent_admissions", "contribution": 0.35})

        # Social determinants
        if patient_data.get("lives_alone", False):
            score += 0.15
            factors.append({"factor": "lives_alone", "contribution": 0.15})

        risk = min(1.0, score)

        return {
            "risk_type": "readmission_30day",
            "score": round(risk, 4),
            "confidence": 0.72,
            "contributing_factors": sorted(factors, key=lambda x: x["contribution"], reverse=True),
            "model_version": "readmit_v3.0",
            "timestamp": datetime.utcnow().isoformat(),
        }


class ComorbidityRiskPropagation:
    """GNN-inspired risk propagation through the comorbidity graph."""

    def propagate(self, current_conditions: List[str], graph_edges: List[Dict[str, Any]],
                  num_hops: int = 2) -> List[Dict[str, Any]]:
        """Propagate risk through the disease graph for N hops."""
        risks: Dict[str, float] = {}
        active = set(c.lower().replace(" ", "_") for c in current_conditions)

        frontier = active.copy()
        for hop in range(num_hops):
            next_frontier = set()
            decay = 1.0 / (hop + 1)

            for edge in graph_edges:
                a, b, strength = edge["condition_a"], edge["condition_b"], edge["strength"]
                if a in frontier and b not in active:
                    propagated = strength * decay
                    risks[b] = max(risks.get(b, 0), propagated)
                    next_frontier.add(b)
                elif b in frontier and a not in active:
                    propagated = strength * decay
                    risks[a] = max(risks.get(a, 0), propagated)
                    next_frontier.add(a)

            frontier = next_frontier

        return [
            {"condition": k, "risk_score": round(v, 3), "hops_from_current": 1}
            for k, v in sorted(risks.items(), key=lambda x: x[1], reverse=True)
        ]
