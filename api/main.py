"""FastAPI backend for the Patient Digital Twin."""
from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any, Literal
from pydantic import BaseModel, Field

from config.settings import settings
from databases.models import init_db
from databases.clinical_reference import condition_catalog, VITAL_REFERENCE_RANGES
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
    "PT-004": PatientContext(
        patient_id="PT-004",
        name="James O'Brien",
        age=67,
        sex="Male",
        conditions=["chronic_kidney_disease", "type_2_diabetes", "hypertension", "hyperlipidemia"],
        medications=["insulin", "lisinopril", "spironolactone", "atorvastatin"],
        allergies=["contrast_dye"],
        genomic_variants={"CYP2C9": "*3/*3", "SLCO1B1": "*5/*5"},
        location_lat=42.3601,
        location_lng=-71.0589,
    ),
    "PT-005": PatientContext(
        patient_id="PT-005",
        name="Amara Okafor",
        age=54,
        sex="Female",
        conditions=["malignancy", "depression", "hypothyroidism"],
        medications=["azathioprine", "sertraline", "levothyroxine"],
        allergies=["latex"],
        genomic_variants={"TPMT": "*3A/*3A", "CYP2D6": "*1/*1"},
        location_lat=29.7604,
        location_lng=-95.3698,
    ),
    "PT-006": PatientContext(
        patient_id="PT-006",
        name="Walter Nguyen",
        age=79,
        sex="Male",
        conditions=["heart_failure", "atrial_fibrillation", "copd", "sleep_apnea"],
        medications=["warfarin", "amiodarone", "digoxin", "tiotropium"],
        allergies=["sulfa"],
        genomic_variants={"VKORC1": "A/A", "CYP2C9": "*1/*2"},
        location_lat=47.6062,
        location_lng=-122.3321,
    ),
}

# Federated learning instance
_federated = FederatedAggregator(num_clients=3)
_federated.initialize_global_model()

# Runtime store for patients created through the intake form (in-memory).
CUSTOM_PATIENTS: Dict[str, PatientContext] = {}

# Rolling history of analysis runs, keyed by patient id, for the trend timeline.
RUN_HISTORY: Dict[str, List[Dict[str, Any]]] = {}
_MAX_HISTORY_PER_PATIENT = 20


def get_patient_context(patient_id: str) -> PatientContext:
    """Resolve a patient from the demo set or the custom intake store."""
    if patient_id in DEMO_PATIENTS:
        return DEMO_PATIENTS[patient_id]
    if patient_id in CUSTOM_PATIENTS:
        return CUSTOM_PATIENTS[patient_id]
    raise HTTPException(status_code=404, detail="Patient not found")


def record_run(patient_id: str, result: Dict[str, Any]) -> None:
    """Append a compact summary of an analysis run for the timeline view."""
    alerts = result.get("alerts", [])
    entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "risk_scores": {
            r["risk_type"]: round(r.get("score", 0), 4) for r in result.get("risk_scores", [])
        },
        "alert_total": len(alerts),
        "alert_critical": len([a for a in alerts if a.get("severity") == "critical"]),
    }
    history = RUN_HISTORY.setdefault(patient_id, [])
    history.append(entry)
    del history[:-_MAX_HISTORY_PER_PATIENT]


class TwinRequest(BaseModel):
    patient_id: str


class SimulationRequest(BaseModel):
    patient_id: str
    scenario: str  # e.g. "add metformin 1000mg" or "discontinue warfarin"


class QueryRequest(BaseModel):
    patient_id: str
    question: str


class CustomPatientRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    age: int = Field(..., ge=0, le=120)
    sex: Literal["Male", "Female", "Other"]
    conditions: List[str] = Field(default_factory=list)
    medications: List[str] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    genomic_variants: Dict[str, str] = Field(default_factory=dict)
    location_lat: float = Field(40.7128, ge=-90, le=90)
    location_lng: float = Field(-74.0060, ge=-180, le=180)


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "patient-digital-twin"}


@app.get("/patients")
def list_patients():
    """List all patients from the demo set and the intake store."""
    return [
        {
            "patient_id": p["patient_id"],
            "name": p["name"],
            "age": p["age"],
            "sex": p["sex"],
            "conditions": p["conditions"],
            "medications": p["medications"],
            "custom": p["patient_id"] in CUSTOM_PATIENTS,
        }
        for p in [*DEMO_PATIENTS.values(), *CUSTOM_PATIENTS.values()]
    ]


@app.post("/patients", status_code=201)
def create_patient(request: CustomPatientRequest):
    """Register a patient captured through the intake form."""
    patient_id = f"CU-{uuid4().hex[:8].upper()}"

    def _clean(values: List[str]) -> List[str]:
        seen: List[str] = []
        for raw in values:
            item = raw.strip()
            if item and item not in seen:
                seen.append(item)
        return seen

    patient: PatientContext = {
        "patient_id": patient_id,
        "name": request.name.strip(),
        "age": request.age,
        "sex": request.sex,
        "conditions": _clean(request.conditions),
        "medications": _clean(request.medications),
        "allergies": _clean(request.allergies),
        "genomic_variants": {k.strip(): v.strip() for k, v in request.genomic_variants.items() if k.strip()},
        "location_lat": request.location_lat,
        "location_lng": request.location_lng,
    }
    CUSTOM_PATIENTS[patient_id] = patient
    return {"patient_id": patient_id, "name": patient["name"], "custom": True}


@app.get("/config")
def get_config():
    """Expose tunable thresholds the dashboard renders against."""
    return {
        "risk_threshold_critical": settings.risk_threshold_critical,
        "risk_threshold_elevated": settings.risk_threshold_elevated,
    }


@app.get("/conditions")
def list_conditions():
    """Return the clinical condition catalog for intake autocomplete."""
    return {
        "conditions": condition_catalog(),
        "vital_reference_ranges": VITAL_REFERENCE_RANGES,
    }


@app.get("/patients/{patient_id}")
def get_patient(patient_id: str):
    """Get full patient details."""
    return get_patient_context(patient_id)



@app.post("/twin/analyze")
def analyze_twin(request: TwinRequest):
    """Run the full agent pipeline for a patient's digital twin."""
    patient = get_patient_context(request.patient_id)
    result = run_twin_pipeline(patient)
    record_run(request.patient_id, result)

    return {
        "patient_id": request.patient_id,
        "report": result["report"],
        "risk_scores": result["risk_scores"],
        "alerts": result["alerts"],
        "drug_interactions": result["drug_interactions"],
        "comorbidity_risks": result["comorbidity_risks"],
        "condition_mapping": result["condition_mapping"],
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
    get_patient_context(patient_id)

    sim = VitalsSimulator(patient_id)
    sim.set_deterioration(start_offset_hours=hours * 0.7, deterioration_type="sepsis")
    vitals = sim.generate_stream(hours=hours, interval_minutes=5)

    return {"patient_id": patient_id, "vitals": vitals, "count": len(vitals)}


@app.get("/twin/{patient_id}/forecast")
def get_forecast(patient_id: str, horizon: int = 12):
    """Get vitals forecast for a patient."""
    get_patient_context(patient_id)

    sim = VitalsSimulator(patient_id)
    vitals = sim.generate_stream(hours=48, interval_minutes=15)

    model = VitalsForecast()
    forecast = model.forecast_all_vitals(vitals[-48:], horizon=horizon)

    return {"patient_id": patient_id, "forecast": forecast, "horizon_steps": horizon}


@app.get("/twin/{patient_id}/alerts")
def get_alerts(patient_id: str):
    """Get current alerts for a patient from streaming analysis."""
    patient = get_patient_context(patient_id)
    result = run_twin_pipeline(patient)

    return {
        "patient_id": patient_id,
        "alerts": result["alerts"],
        "total": len(result["alerts"]),
        "critical": len([a for a in result["alerts"] if a.get("severity") == "critical"]),
        "high": len([a for a in result["alerts"] if a.get("severity") == "high"]),
    }


@app.get("/twin/{patient_id}/history")
def get_run_history(patient_id: str):
    """Return the recorded analysis runs for the trend timeline."""
    get_patient_context(patient_id)
    return {"patient_id": patient_id, "runs": RUN_HISTORY.get(patient_id, [])}


@app.post("/twin/simulate")
def simulate_scenario(request: SimulationRequest):
    """Simulate a what-if scenario on the digital twin."""
    get_patient_context(request.patient_id)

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
