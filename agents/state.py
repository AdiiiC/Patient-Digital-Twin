"""Agent state definitions for the Patient Digital Twin multi-agent system."""
from __future__ import annotations

from typing import TypedDict, List, Dict, Any, Optional, Annotated
import operator


class PatientContext(TypedDict):
    """Patient data loaded into agent context."""
    patient_id: str
    name: str
    age: int
    sex: str
    conditions: List[str]
    medications: List[str]
    allergies: List[str]
    genomic_variants: Dict[str, str]
    location_lat: float
    location_lng: float


class TwinState(TypedDict):
    """Full state flowing through the agent graph."""
    # Input
    patient: PatientContext
    query: Optional[str]

    # Data fusion outputs
    vitals_history: List[Dict[str, Any]]
    latest_vitals: Optional[Dict[str, float]]
    lab_results: List[Dict[str, Any]]

    # Risk outputs
    risk_scores: Annotated[List[Dict[str, Any]], operator.add]
    drug_interactions: List[Dict[str, Any]]
    comorbidity_risks: List[Dict[str, Any]]

    # Geo context
    geo_context: Optional[Dict[str, Any]]

    # Forecasts
    vitals_forecast: Optional[Dict[str, Any]]

    # Simulation
    simulation_result: Optional[Dict[str, Any]]

    # Alerts
    alerts: Annotated[List[Dict[str, Any]], operator.add]

    # RAG / Reasoning
    clinical_reasoning: Optional[str]
    evidence_sources: List[str]

    # Federated
    federated_status: Optional[Dict[str, Any]]

    # Final report
    report: Optional[str]
    messages: Annotated[List[str], operator.add]
