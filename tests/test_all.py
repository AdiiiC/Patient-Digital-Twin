"""Tests for the Patient Digital Twin."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


class TestHealthEndpoint:
    def test_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


class TestPatientsEndpoint:
    def test_list_patients(self):
        response = client.get("/patients")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 3
        assert data[0]["patient_id"] == "PT-001"

    def test_get_patient(self):
        response = client.get("/patients/PT-001")
        assert response.status_code == 200
        assert response.json()["name"] == "Eleanor Vance"

    def test_patient_not_found(self):
        response = client.get("/patients/INVALID")
        assert response.status_code == 404


class TestTwinAnalysis:
    def test_analyze_twin(self):
        response = client.post("/twin/analyze", json={"patient_id": "PT-001"})
        assert response.status_code == 200
        data = response.json()
        assert "report" in data
        assert "risk_scores" in data
        assert "alerts" in data
        assert "drug_interactions" in data
        assert "geo_context" in data
        assert "vitals_forecast" in data
        assert "clinical_reasoning" in data
        assert "federated_status" in data
        assert len(data["risk_scores"]) == 3

    def test_analyze_twin_not_found(self):
        response = client.post("/twin/analyze", json={"patient_id": "INVALID"})
        assert response.status_code == 404


class TestVitalsEndpoint:
    def test_get_vitals(self):
        response = client.get("/twin/PT-001/vitals?hours=6")
        assert response.status_code == 200
        data = response.json()
        assert data["patient_id"] == "PT-001"
        assert len(data["vitals"]) > 0
        assert "heart_rate" in data["vitals"][0]

    def test_vitals_not_found(self):
        response = client.get("/twin/INVALID/vitals")
        assert response.status_code == 404


class TestForecastEndpoint:
    def test_get_forecast(self):
        response = client.get("/twin/PT-001/forecast")
        assert response.status_code == 200
        data = response.json()
        assert "forecast" in data
        assert "heart_rate" in data["forecast"]


class TestSimulationEndpoint:
    def test_simulate(self):
        response = client.post("/twin/simulate", json={
            "patient_id": "PT-001",
            "scenario": "Add metformin 1000mg"
        })
        assert response.status_code == 200
        data = response.json()
        assert "predicted_outcome" in data
        assert "reasoning" in data


class TestFederatedEndpoint:
    def test_federated_status(self):
        response = client.get("/federated/status")
        assert response.status_code == 200

    def test_federated_train_round(self):
        response = client.post("/federated/train-round")
        assert response.status_code == 200
        data = response.json()
        assert "round" in data
        assert "global_auc" in data
        assert "privacy_budget_remaining" in data


class TestRiskModels:
    def test_cardiac_risk(self):
        from ml.models.risk_models import CardiacRiskModel
        model = CardiacRiskModel()
        result = model.predict({"age_over_65": 1.0, "heart_rate_elevated": 1.0})
        assert 0 <= result["score"] <= 1
        assert result["risk_type"] == "cardiac"

    def test_sepsis_warning(self):
        from ml.models.risk_models import SepsisWarningModel
        model = SepsisWarningModel()
        result = model.predict({"temperature": 39.0, "heart_rate": 110, "respiratory_rate": 24})
        assert result["score"] > 0
        assert result["risk_type"] == "sepsis"

    def test_readmission(self):
        from ml.models.risk_models import ReadmissionPredictor
        model = ReadmissionPredictor()
        result = model.predict({"conditions": ["a", "b", "c", "d"], "medications": list(range(7)), "age": 80})
        assert result["score"] > 0


class TestKnowledgeGraph:
    def test_drug_interactions(self):
        from databases.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        interactions = kg.check_drug_interactions(["warfarin", "aspirin"])
        assert len(interactions) == 1
        assert interactions[0]["severity"] == "high"

    def test_comorbidity_risk(self):
        from databases.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        risks = kg.get_comorbidity_risk(["hypertension"])
        assert len(risks) > 0

    def test_no_interactions(self):
        from databases.knowledge_graph import KnowledgeGraph
        kg = KnowledgeGraph()
        interactions = kg.check_drug_interactions(["metformin", "lisinopril"])
        assert len(interactions) == 0


class TestStreaming:
    def test_vitals_simulator(self):
        from streaming.vitals_stream import VitalsSimulator
        sim = VitalsSimulator("test-patient")
        stream = sim.generate_stream(hours=6, interval_minutes=15)
        assert len(stream) == 24
        assert "heart_rate" in stream[0]

    def test_stream_processor_detects_anomaly(self):
        from streaming.vitals_stream import StreamProcessor
        processor = StreamProcessor()
        # Feed normal readings then an anomaly
        for i in range(12):
            processor.process({"patient_id": "test", "timestamp": f"2024-01-01T0{i}:00:00",
                              "heart_rate": 72, "systolic_bp": 120, "spo2": 98,
                              "temperature": 36.8, "respiratory_rate": 16})
        alert = processor.process({"patient_id": "test", "timestamp": "2024-01-01T12:00:00",
                                   "heart_rate": 130, "systolic_bp": 85, "spo2": 88,
                                   "temperature": 39.0, "respiratory_rate": 28})
        assert alert is not None
        assert alert["severity"] == "critical"


class TestGeoEnrichment:
    def test_enrich_northeast(self):
        from geo.enrichment import GeoContextEnricher
        enricher = GeoContextEnricher()
        result = enricher.enrich(40.7, -74.0, ["asthma"])
        assert result["region"] == "urban_northeast"
        assert "environment" in result

    def test_risk_modifiers(self):
        from geo.enrichment import GeoContextEnricher
        enricher = GeoContextEnricher()
        result = enricher.enrich(40.7, -74.0, ["copd"])
        # AQI 85 > 50 but < 100, with copd should not trigger unless AQI > 100
        # but pollen is "high" which should trigger allergen
        assert "allergen_trigger" in result["risk_modifiers"]


class TestFederatedLearning:
    def test_training_round(self):
        from federated.aggregator import FederatedAggregator
        fed = FederatedAggregator(num_clients=3)
        fed.initialize_global_model()
        result = fed.simulate_training_round(1)
        assert result["round"] == 1
        assert 0 < result["global_auc"] < 1
        assert result["privacy_budget_remaining"] < 10.0

    def test_multiple_rounds_improve(self):
        from federated.aggregator import FederatedAggregator
        fed = FederatedAggregator(num_clients=3)
        fed.initialize_global_model()
        results = [fed.simulate_training_round(i) for i in range(1, 6)]
        # AUC should generally increase
        assert results[-1]["global_auc"] > results[0]["global_auc"]
