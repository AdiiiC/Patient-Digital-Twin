"""LangGraph-based multi-agent supervisor for the Patient Digital Twin.

Agent Graph:
  data_fusion → risk_prediction → geo_enrichment → forecasting → clinical_reasoning → report_generation
                     ↓ (if critical)
                  alert_agent
"""
from __future__ import annotations

from typing import Dict, Any
from agents.state import TwinState, PatientContext
from databases.knowledge_graph import KnowledgeGraph
from databases.clinical_reference import summarize_conditions, COMORBIDITY_EDGES
from ml.models.risk_models import CardiacRiskModel, SepsisWarningModel, ReadmissionPredictor, ComorbidityRiskPropagation
from ml.models.forecast import VitalsForecast
from geo.enrichment import GeoContextEnricher
from streaming.vitals_stream import VitalsSimulator, StreamProcessor
from federated.aggregator import FederatedAggregator

from config.settings import settings


FACTOR_LABELS = {
    "spo2_low": "SpO\u2082 low",
    "systolic_bp_low": "Systolic BP low",
    "heart_rate_elevated": "Heart rate elevated",
    "heart_rate_high": "Heart rate high",
    "respiratory_rate_high": "Respiratory rate high",
    "temperature_high": "Temperature high",
    "age_over_65": "Age over 65",
    "diabetes": "Diabetes",
    "hypertension": "Hypertension",
}


def prettify_factor(factor: str) -> str:
    """Convert a raw risk-factor key into a readable label."""
    if not factor:
        return "N/A"
    if factor in FACTOR_LABELS:
        return FACTOR_LABELS[factor]
    text = factor.replace("_", " ")
    return text[:1].upper() + text[1:]


def _maybe_llm_reasoning(patient: PatientContext, deterministic: str) -> str:
    """Enhance the assessment with an LLM when configured; otherwise return the
    deterministic narrative unchanged. Never raises on missing keys or packages."""
    if not settings.openai_api_key:
        return deterministic
    try:
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key, temperature=0.2)
        prompt = (
            "Rewrite the following clinical assessment for a physician audience. "
            "Keep it factual, concise, and preserve every clinical detail. "
            "Do not add emojis.\n\n" + deterministic
        )
        response = llm.invoke([
            SystemMessage(content="You are a clinical decision-support assistant."),
            HumanMessage(content=prompt),
        ])
        text = getattr(response, "content", "").strip()
        return text or deterministic
    except Exception:
        return deterministic


# Singleton instances
_kg = KnowledgeGraph()
_cardiac_model = CardiacRiskModel()
_sepsis_model = SepsisWarningModel()
_readmission_model = ReadmissionPredictor()
_comorbidity_model = ComorbidityRiskPropagation()
_forecast_model = VitalsForecast()
_geo_enricher = GeoContextEnricher()
_federated = FederatedAggregator(num_clients=3)
_federated.initialize_global_model()


def data_fusion_agent(state: TwinState) -> Dict[str, Any]:
    """Fuse multi-modal patient data: vitals stream, labs, EHR."""
    patient = state["patient"]

    # Simulate vitals stream
    sim = VitalsSimulator(patient["patient_id"])
    sim.set_deterioration(start_offset_hours=48, deterioration_type="sepsis")
    vitals = sim.generate_stream(hours=72, interval_minutes=15)

    # Process through stream processor for real-time alerts
    processor = StreamProcessor()
    stream_alerts = []
    for reading in vitals[-24:]:  # Last 6 hours
        alert = processor.process(reading)
        if alert:
            stream_alerts.append(alert)

    latest = vitals[-1] if vitals else {}

    return {
        "vitals_history": vitals,
        "latest_vitals": latest,
        "alerts": stream_alerts,
        "messages": [f"[DataFusion] Processed {len(vitals)} vitals readings, {len(stream_alerts)} stream alerts detected"],
    }


def risk_prediction_agent(state: TwinState) -> Dict[str, Any]:
    """Run all risk models on current patient state."""
    patient = state["patient"]
    latest = state.get("latest_vitals", {})

    # Resolve free-text conditions against the clinical registry (Charlson/Deyo grounded).
    condition_summary = summarize_conditions(patient["conditions"])
    resolved = condition_summary["resolved"]

    # Cardiac risk (vitals features + registry-driven condition contributions)
    cardiac_features = {
        "age_over_65": 1.0 if patient["age"] > 65 else 0.0,
        "heart_rate_elevated": 1.0 if latest.get("heart_rate", 72) > 90 else 0.0,
        "systolic_bp_low": 1.0 if latest.get("systolic_bp", 120) < 100 else 0.0,
        "spo2_low": 1.0 if latest.get("spo2", 98) < 94 else 0.0,
    }
    cardiac_extra = [
        {"factor": r["display"], "contribution": r["cardiac"]}
        for r in resolved if r["cardiac"] > 0
    ]
    cardiac_risk = _cardiac_model.predict(cardiac_features, extra_factors=cardiac_extra)

    # Sepsis risk (vitals + comorbid susceptibility baseline)
    sepsis_risk = _sepsis_model.predict(latest, baseline=min(1.5, condition_summary["sepsis_total"]))

    # Readmission risk (condition count + Charlson comorbidity burden)
    readmission_risk = _readmission_model.predict({
        "conditions": patient["conditions"],
        "medications": patient["medications"],
        "age": patient["age"],
        "charlson_score": condition_summary["charlson_total"],
    })

    # Drug interactions from knowledge graph
    interactions = _kg.check_drug_interactions(patient["medications"])

    # Pharmacogenomic alerts
    pgx_alerts = _kg.get_pharmacogenomic_alerts(patient["genomic_variants"], patient["medications"])

    # Comorbidity risk propagation (canonical conditions through the disease graph)
    comorbidity_risks = _comorbidity_model.propagate(condition_summary["canonical"], COMORBIDITY_EDGES)

    # Generate alerts for high risks
    alerts = []
    for risk in [cardiac_risk, sepsis_risk]:
        if risk["score"] > 0.6:
            alerts.append({
                "patient_id": patient["patient_id"],
                "severity": "critical" if risk["score"] > 0.8 else "high",
                "alert_type": f"{risk['risk_type']}_risk",
                "message": f"{risk['risk_type'].title()} risk score: {risk['score']:.2f}",
            })

    for interaction in interactions:
        alerts.append({
            "patient_id": patient["patient_id"],
            "severity": interaction["severity"],
            "alert_type": "drug_interaction",
            "message": f"{interaction['drug_a']} + {interaction['drug_b']}: {interaction['effect']}",
        })

    return {
        "risk_scores": [cardiac_risk, sepsis_risk, readmission_risk],
        "drug_interactions": interactions + pgx_alerts,
        "comorbidity_risks": comorbidity_risks,
        "condition_mapping": [
            {
                "input": r["input"],
                "display": r["display"],
                "system": r["system"],
                "icd10": r["icd10"],
                "charlson": r["charlson"],
                "recognized": r["recognized"],
                "method": r["method"],
            }
            for r in resolved
        ],
        "alerts": alerts,
        "messages": [f"[RiskPrediction] Cardiac: {cardiac_risk['score']:.2f}, Sepsis: {sepsis_risk['score']:.2f}, Readmission: {readmission_risk['score']:.2f}"],
    }


def geo_enrichment_agent(state: TwinState) -> Dict[str, Any]:
    """Enrich patient twin with geospatial/environmental context."""
    patient = state["patient"]
    geo = _geo_enricher.enrich(
        patient["location_lat"],
        patient["location_lng"],
        patient["conditions"],
    )

    alerts = []
    for modifier_name, modifier_value in geo.get("risk_modifiers", {}).items():
        if modifier_value > 1.2:
            alerts.append({
                "patient_id": patient["patient_id"],
                "severity": "medium",
                "alert_type": "environmental_risk",
                "message": f"Environmental factor '{modifier_name}' increases risk by {(modifier_value-1)*100:.0f}%",
            })

    return {
        "geo_context": geo,
        "alerts": alerts,
        "messages": [f"[GeoEnrichment] Region: {geo['region']}, AQI: {geo['environment']['aqi']}, Modifiers: {len(geo['risk_modifiers'])}"],
    }


def forecasting_agent(state: TwinState) -> Dict[str, Any]:
    """Forecast vital sign trajectories."""
    vitals_history = state.get("vitals_history", [])
    if not vitals_history:
        return {"vitals_forecast": None, "messages": ["[Forecast] No vitals history available"]}

    forecast = _forecast_model.forecast_all_vitals(vitals_history[-48:], horizon=12)

    # Alert if forecasted deterioration
    alerts = []
    for vital, result in forecast.items():
        if result["trend"] == "rising" and vital in ("heart_rate", "temperature", "respiratory_rate"):
            alerts.append({
                "patient_id": state["patient"]["patient_id"],
                "severity": "high",
                "alert_type": "forecasted_deterioration",
                "message": f"Forecasting {vital} will continue rising (trend: +{result['trend_magnitude']:.2f}/step)",
            })
        elif result["trend"] == "falling" and vital in ("spo2", "systolic_bp"):
            alerts.append({
                "patient_id": state["patient"]["patient_id"],
                "severity": "high",
                "alert_type": "forecasted_deterioration",
                "message": f"Forecasting {vital} will continue declining (trend: {result['trend_magnitude']:.2f}/step)",
            })

    return {
        "vitals_forecast": forecast,
        "alerts": alerts,
        "messages": [f"[Forecast] Generated {len(forecast)} vital sign forecasts"],
    }


def clinical_reasoning_agent(state: TwinState) -> Dict[str, Any]:
    """Generate clinical reasoning and evidence-backed explanation (RAG simulation)."""
    patient = state["patient"]
    risks = state.get("risk_scores", [])
    interactions = state.get("drug_interactions", [])
    geo = state.get("geo_context", {})
    forecast = state.get("vitals_forecast", {})

    # Build reasoning narrative (simulates RAG over medical literature)
    reasoning_parts = []

    # Risk summary
    high_risks = [r for r in risks if r.get("score", 0) > 0.5]
    if high_risks:
        reasoning_parts.append("**Elevated Risk Assessment:**")
        for risk in high_risks:
            reasoning_parts.append(
                f"- {risk['risk_type'].replace('_', ' ').title()}: {risk['score']:.0%} probability "
                f"(top factor: {prettify_factor(risk['contributing_factors'][0]['factor']) if risk['contributing_factors'] else 'N/A'})"
            )

    # Drug safety
    if interactions:
        reasoning_parts.append("\n**Medication Safety Concerns:**")
        for ix in interactions[:3]:
            if "drug_a" in ix:
                reasoning_parts.append(f"- **Interaction** — {ix['drug_a']} + {ix['drug_b']}: {ix['effect']}")
            elif "gene" in ix:
                reasoning_parts.append(f"- **Pharmacogenomic** — {ix['gene']} {ix['variant']}: {ix['effect']}")

    # Environmental context
    if geo and geo.get("risk_modifiers"):
        reasoning_parts.append("\n**Environmental Factors:**")
        for mod, val in geo["risk_modifiers"].items():
            reasoning_parts.append(f"- {mod.replace('_', ' ').title()}: +{(val-1)*100:.0f}% risk modifier")

    # Forecast concern
    if forecast:
        deteriorating = [k for k, v in forecast.items() if isinstance(v, dict) and v.get("trend") in ("rising", "falling")]
        if deteriorating:
            reasoning_parts.append(f"\n**Trajectory Concern:** {', '.join(deteriorating)} showing deteriorating trend")

    # Recommendations
    reasoning_parts.append("\n**Recommended Actions:**")
    reasoning_parts.append("1. Review medication regimen for identified interactions")
    reasoning_parts.append("2. Increase monitoring frequency for deteriorating vitals")
    if high_risks:
        reasoning_parts.append("3. Consider specialist consultation for elevated risk scores")
    reasoning_parts.append("4. Update care plan based on environmental risk modifiers")

    reasoning = _maybe_llm_reasoning(patient, "\n".join(reasoning_parts))

    evidence = [
        "UpToDate: Sepsis Early Recognition (2024)",
        "NEJM: Pharmacogenomics in Clinical Practice",
        "AHA: Cardiac Risk Stratification Guidelines",
        "EPA AirNow: Real-time Air Quality Data",
        "CDC: Disease Prevalence by Region",
    ]

    return {
        "clinical_reasoning": reasoning,
        "evidence_sources": evidence,
        "messages": ["[ClinicalReasoning] Generated evidence-backed assessment"],
    }


def report_generation_agent(state: TwinState) -> Dict[str, Any]:
    """Generate the final digital twin status report."""
    patient = state["patient"]
    risks = state.get("risk_scores", [])
    alerts = state.get("alerts", [])
    reasoning = state.get("clinical_reasoning", "")
    condition_mapping = state.get("condition_mapping", [])

    critical_alerts = [a for a in alerts if a.get("severity") == "critical"]
    high_alerts = [a for a in alerts if a.get("severity") == "high"]

    report = f"""# Patient Digital Twin Report
## Patient: {patient['name']} ({patient['patient_id']})
**Age:** {patient['age']} | **Sex:** {patient['sex']} | **Conditions:** {', '.join(patient['conditions'])}

---

## Alert Summary
- Critical: {len(critical_alerts)}
- High: {len(high_alerts)}
- Medium: {len([a for a in alerts if a.get('severity') == 'medium'])}
- Total Alerts: {len(alerts)}

## Risk Dashboard
"""
    for risk in risks:
        level = (
            "Critical" if risk.get("score", 0) > settings.risk_threshold_critical
            else "Elevated" if risk.get("score", 0) > settings.risk_threshold_elevated
            else "Nominal"
        )
        report += f"- {risk['risk_type'].replace('_', ' ').title()}: **{risk.get('score', 0):.0%}** ({level})\n"

    if condition_mapping:
        charlson_total = sum(c.get("charlson", 0) for c in condition_mapping)
        report += f"\n## Condition Mapping (Charlson index: {charlson_total})\n"
        for c in condition_mapping:
            tag = f"{c['system'].title()} · ICD-10 {c['icd10']}" if c.get("recognized") else "unrecognized term"
            note = "" if c.get("recognized") else " _(kept, low-weight default)_"
            report += f"- {c['input']} -> **{c['display']}** ({tag}){note}\n"

    report += f"\n## Clinical Assessment\n{reasoning}\n"
    report += f"\n## Evidence Sources\n"
    for src in state.get("evidence_sources", []):
        report += f"- {src}\n"

    return {
        "report": report,
        "messages": ["[ReportGen] Final twin report generated"],
    }


def run_twin_pipeline(patient_data: PatientContext) -> TwinState:
    """Execute the full agent pipeline sequentially (demo mode without LangGraph runtime)."""
    state: TwinState = {
        "patient": patient_data,
        "query": None,
        "vitals_history": [],
        "latest_vitals": None,
        "lab_results": [],
        "risk_scores": [],
        "drug_interactions": [],
        "comorbidity_risks": [],
        "condition_mapping": [],
        "geo_context": None,
        "vitals_forecast": None,
        "simulation_result": None,
        "alerts": [],
        "clinical_reasoning": None,
        "evidence_sources": [],
        "federated_status": None,
        "report": None,
        "messages": [],
    }

    # Execute agent pipeline
    for agent_fn in [
        data_fusion_agent,
        risk_prediction_agent,
        geo_enrichment_agent,
        forecasting_agent,
        clinical_reasoning_agent,
        report_generation_agent,
    ]:
        result = agent_fn(state)
        for key, value in result.items():
            if key in state:
                if isinstance(state[key], list) and isinstance(value, list):
                    state[key] = state[key] + value
                else:
                    state[key] = value

    # Add federated status
    _federated.simulate_training_round(1)
    state["federated_status"] = _federated.get_training_summary()

    return state
