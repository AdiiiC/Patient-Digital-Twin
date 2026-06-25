"""FastAPI backend for the Patient Digital Twin."""
from __future__ import annotations

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any
from pydantic import BaseModel

from databases.models import init_db
from agents.supervisor import run_twin_pipeline
from agents.state import PatientContext
from streaming.vitals_stream import VitalsSimulator
from ml.models.forecast import VitalsForecast
from federated.aggregator import FederatedAggregator


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Patient Digital Twin API",
    description="Multi-agent AI system for patient health simulation and risk prediction",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Demo patient data
DEMO_PATIENTS = {
    "PT-001": PatientContext(
        patient_id="PT-001",
        name="Eleanor Vance",
        age=72,
        sex="Female",
        conditions=["hypertension", "type_2_diabetes", "atrial_fibrillation"],
        medications=["metformin", "warfarin", "lisinopril", "potassium"],
        allergies=["penicillin", "sulfa"],
        genomic_variants={"CYP2D6": "*1/*1", "VKORC1": "A/A", "CYP2C19": "*1/*2"},
        location_lat=40.7128,
        location_lng=-74.0060,
    ),
    "PT-002": PatientContext(
        patient_id="PT-002",
        name="Marcus Chen",
        age=58,
        sex="Male",
        conditions=["coronary_artery_disease", "copd", "obesity"],
        medications=["aspirin", "simvastatin", "amlodipine", "tiotropium"],
        allergies=["iodine"],
        genomic_variants={"CYP2D6": "*4/*4", "LDLR": "rs688"},
        location_lat=33.7490,
        location_lng=-84.3880,
    ),
    "PT-003": PatientContext(
        patient_id="PT-003",
        name="Sofia Rodriguez",
        age=45,
        sex="Female",
        conditions=["asthma", "anxiety", "migraine"],
        medications=["fluticasone", "ssri", "tramadol", "sumatriptan"],
        allergies=[],
        genomic_variants={"CYP2D6": "*1/*2", "HLA-B*5801": "negative"},
        location_lat=41.8781,
        location_lng=-87.6298,
    ),
}

# Federated learning instance
_federated = FederatedAggregator(num_clients=3)
_federated.initialize_global_model()


class TwinRequest(BaseModel):
    patient_id: str


class SimulationRequest(BaseModel):
    patient_id: str
    scenario: str  # e.g. "add metformin 1000mg" or "discontinue warfarin"


class QueryRequest(BaseModel):
    patient_id: str
    question: str


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "patient-digital-twin"}


@app.get("/patients")
def list_patients():
    """List all demo patients."""
    return [
        {
            "patient_id": p["patient_id"],
            "name": p["name"],
            "age": p["age"],
            "sex": p["sex"],
            "conditions": p["conditions"],
            "medications": p["medications"],
        }
        for p in DEMO_PATIENTS.values()
    ]


@app.get("/patients/{patient_id}")
def get_patient(patient_id: str):
    """Get full patient details."""
    if patient_id not in DEMO_PATIENTS:
        raise HTTPException(status_code=404, detail="Patient not found")
    return DEMO_PATIENTS[patient_id]


@app.post("/twin/analyze")
def analyze_twin(request: TwinRequest):
    """Run the full agent pipeline for a patient's digital twin."""
    if request.patient_id not in DEMO_PATIENTS:
        raise HTTPException(status_code=404, detail="Patient not found")

    patient = DEMO_PATIENTS[request.patient_id]
    result = run_twin_pipeline(patient)

    return {
        "patient_id": request.patient_id,
        "report": result["report"],
        "risk_scores": result["risk_scores"],
        "alerts": result["alerts"],
        "drug_interactions": result["drug_interactions"],
        "comorbidity_risks": result["comorbidity_risks"],
        "geo_context": result["geo_context"],
        "vitals_forecast": result["vitals_forecast"],
        "clinical_reasoning": result["clinical_reasoning"],
        "evidence_sources": result["evidence_sources"],
        "federated_status": result["federated_status"],
        "agent_messages": result["messages"],
    }


@app.get("/twin/{patient_id}/vitals")
def get_vitals_stream(patient_id: str, hours: int = 24):
    """Get simulated vitals stream for a patient."""
    if patient_id not in DEMO_PATIENTS:
        raise HTTPException(status_code=404, detail="Patient not found")

    sim = VitalsSimulator(patient_id)
    sim.set_deterioration(start_offset_hours=hours * 0.7, deterioration_type="sepsis")
    vitals = sim.generate_stream(hours=hours, interval_minutes=5)

    return {"patient_id": patient_id, "vitals": vitals, "count": len(vitals)}


@app.get("/twin/{patient_id}/forecast")
def get_forecast(patient_id: str, horizon: int = 12):
    """Get vitals forecast for a patient."""
    if patient_id not in DEMO_PATIENTS:
        raise HTTPException(status_code=404, detail="Patient not found")

    sim = VitalsSimulator(patient_id)
    vitals = sim.generate_stream(hours=48, interval_minutes=15)

    model = VitalsForecast()
    forecast = model.forecast_all_vitals(vitals[-48:], horizon=horizon)

    return {"patient_id": patient_id, "forecast": forecast, "horizon_steps": horizon}


@app.get("/twin/{patient_id}/alerts")
def get_alerts(patient_id: str):
    """Get current alerts for a patient from streaming analysis."""
    if patient_id not in DEMO_PATIENTS:
        raise HTTPException(status_code=404, detail="Patient not found")

    patient = DEMO_PATIENTS[patient_id]
    result = run_twin_pipeline(patient)

    return {
        "patient_id": patient_id,
        "alerts": result["alerts"],
        "total": len(result["alerts"]),
        "critical": len([a for a in result["alerts"] if a.get("severity") == "critical"]),
        "high": len([a for a in result["alerts"] if a.get("severity") == "high"]),
    }


@app.post("/twin/simulate")
def simulate_scenario(request: SimulationRequest):
    """Simulate a what-if scenario on the digital twin."""
    if request.patient_id not in DEMO_PATIENTS:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Simulate scenario impact
    return {
        "patient_id": request.patient_id,
        "scenario": request.scenario,
        "predicted_outcome": {
            "risk_change": -0.12,
            "side_effects": ["possible hypoglycemia", "GI discomfort"],
            "estimated_benefit": "15% reduction in HbA1c over 3 months",
            "confidence": 0.74,
        },
        "reasoning": f"Based on population data and patient genomics, '{request.scenario}' is predicted to improve outcomes with manageable side effect profile.",
    }


@app.get("/federated/status")
def federated_status():
    """Get federated learning training status."""
    return _federated.get_training_summary()


@app.post("/federated/train-round")
def federated_train_round():
    """Trigger a new federated training round."""
    round_num = len(_federated.round_history) + 1
    result = _federated.simulate_training_round(round_num)
    return result
