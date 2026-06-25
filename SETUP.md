# Patient Digital Twin — Setup & Run Guide

## Prerequisites
- Python 3.9+
- Node.js 18+

## 1. Backend Setup

```bash
cd Patient-Digital-Twin
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Frontend Setup

```bash
cd dashboard
npm install
```

## 3. Run the Application

### Terminal 1 — API Server:
```bash
source .venv/bin/activate
uvicorn api.main:app --host 0.0.0.0 --port 8000
```

### Terminal 2 — React Dashboard:
```bash
cd dashboard
npm run dev
```

## 4. Access
- Dashboard: **http://localhost:3000**
- API Docs: **http://localhost:8000/docs**

## 5. Run Tests
```bash
source .venv/bin/activate
pytest
```

All 24 tests should pass.

## Architecture

```
├── agents/        # LangGraph multi-agent orchestration (7 agents)
├── api/           # FastAPI backend
├── config/        # Settings & environment
├── databases/     # SQLAlchemy models + Neo4j Knowledge Graph
├── dashboard/     # React + Vite frontend (glassmorphism UI)
├── federated/     # Federated learning with DP-SGD
├── geo/           # Geospatial enrichment (PostGIS/H3)
├── ml/models/     # Risk prediction (cardiac, sepsis, readmission, GNN)
├── streaming/     # Kafka/Flink simulation (vitals stream)
└── tests/         # Pytest test suite
```

## Key Features
- **7 AI Agents**: Data Fusion, Risk Prediction, Geo Enrichment, Forecasting, Clinical Reasoning (RAG), Federated Learning, Report Generation
- **5 Database Types**: PostgreSQL, Neo4j (knowledge graph), TimescaleDB, Redis (feature store), Qdrant (vector DB)
- **Streaming Pipeline**: Simulated Kafka → Flink real-time vitals processing
- **Federated Learning**: FedAvg with Byzantine robustness + differential privacy
- **Geospatial**: Environmental risk modifiers (AQI, heat, pollen, ER proximity)
- **What-If Simulator**: Counterfactual treatment scenario modeling
