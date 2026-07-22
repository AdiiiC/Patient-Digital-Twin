# Patient Digital Twin

A **clinical AI platform** that constructs a real-time digital twin for each patient — continuously fusing vitals streams, genomic variants, comorbidity graphs, and geospatial context through a 7-agent LangGraph pipeline to generate probabilistic risk scores, 24-hour vitals forecasts, and physician-grade clinical assessments.

---

## ✨ Features

| Module | Description |
|--------|-------------|
| **7-Agent Pipeline** | `data_fusion → risk_prediction → geo_enrichment → forecasting → clinical_reasoning → report_generation` with `alert_agent` branch on critical findings |
| **Risk Models** | Cardiac arrest, sepsis warning, 30-day readmission, comorbidity propagation (XGBoost + SHAP explainability) |
| **Vitals Forecasting** | 24-hour Prophet time-series forecast with confidence intervals |
| **Streaming Pipeline** | Kafka/Faust vitals simulator — continuous real-time stream processing |
| **Multi-database** | PostgreSQL (clinical records) · Neo4j (comorbidity knowledge graph) · Redis (cache) · Qdrant (vector store) |
| **Federated Learning** | Flower (flwr) DP-SGD aggregation across simulated hospital nodes |
| **Geospatial Enrichment** | H3 hexagonal indexing + PostGIS for environmental/demographic risk context |
| **LLM Clinical Reasoning** | Optional OpenAI GPT integration — deterministic fallback when key not set |
| **React Dashboard** | Glassmorphism UI with real-time vitals, risk gauges, forecasts, and alerts |
| **6 Demo Patients** | Pre-loaded cohort covering cardiology, oncology, nephrology, respiratory, and psychiatric profiles |

---

## 🗂️ Project Structure

```
Patient-Digital-Twin/
├── agents/
│   ├── supervisor.py       # LangGraph 7-agent orchestration
│   └── state.py            # TwinState + PatientContext Pydantic models
├── api/
│   └── main.py             # FastAPI — 14 endpoints
├── config/
│   └── settings.py         # Pydantic-settings (env vars)
├── databases/
│   ├── models.py           # SQLAlchemy ORM models
│   ├── knowledge_graph.py  # Neo4j comorbidity graph
│   └── clinical_reference.py
├── dashboard/              # React + Vite frontend
│   └── src/
│       ├── pages/          # PatientList, TwinView, Federated
│       ├── components/     # VitalsChart, RiskGauge, AlertFeed
│       └── api/            # Axios API client
├── federated/
│   └── aggregator.py       # Flower federated round manager
├── geo/
│   └── enrichment.py       # H3 + geospatial risk enrichment
├── ml/
│   ├── models/             # CardiacRisk, Sepsis, Readmission, VitalsForecast
│   └── training/           # Model training scripts
├── streaming/
│   └── vitals_stream.py    # Kafka/Faust vitals simulator
└── tests/                  # 24 pytest tests
```

---

## 🛠️ Tech Stack

### Backend
| Library | Purpose |
|---------|---------|
| FastAPI + Uvicorn | REST API |
| LangGraph + LangChain | Multi-agent orchestration |
| LangChain-OpenAI | LLM clinical reasoning (optional) |
| PyTorch + scikit-learn + XGBoost | Risk prediction models |
| SHAP | Explainability |
| Prophet | Vitals time-series forecasting |
| Confluent Kafka + Faust | Streaming pipeline |
| SQLAlchemy + psycopg2 | PostgreSQL ORM |
| Neo4j | Comorbidity knowledge graph |
| Redis | Caching |
| Qdrant | Vector store |
| Flower (flwr) | Federated learning |
| GeoPandas + H3 + Shapely | Geospatial enrichment |
| Transformers (HuggingFace) | NLP |
| MLflow | Model tracking |
| structlog | Structured logging |

### Frontend
| Library | Purpose |
|---------|---------|
| React (Vite) | UI framework |
| JSX + CSS modules | Glassmorphism components |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.9+
- Node.js 18+

### 1. Install backend

```bash
cd Patient-Digital-Twin
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env 2>/dev/null || echo "OPENAI_API_KEY=optional" > .env
```

> **LLM reasoning is optional.** Set `OPENAI_API_KEY` for GPT-enhanced clinical narratives; the system falls back to deterministic reasoning if the key is absent.

### 3. Install frontend

```bash
cd dashboard
npm install
```

### 4. Run

**Terminal 1 — API:**
```bash
source .venv/bin/activate
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — Dashboard:**
```bash
cd dashboard
npm run dev
```

| Service | URL |
|---------|-----|
| Dashboard | http://localhost:3000 |
| API docs | http://localhost:8000/docs |

### 5. Tests

```bash
source .venv/bin/activate
pytest                  # 24 tests
pytest --cov=.          # with coverage
```

---

## 🔌 API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/patients` | List all patients |
| `POST` | `/patients` | Create patient |
| `GET` | `/patients/{id}` | Get patient record |
| `GET` | `/config` | System configuration |
| `GET` | `/conditions` | Known clinical conditions |
| `POST` | `/twin/analyze` | Run full 7-agent pipeline |
| `GET` | `/twin/{id}/vitals` | Current vitals stream |
| `GET` | `/twin/{id}/forecast` | 24-hour vitals forecast |
| `GET` | `/twin/{id}/alerts` | Active clinical alerts |
| `GET` | `/twin/{id}/history` | Historical twin states |
| `POST` | `/twin/simulate` | Inject simulated vitals |
| `GET` | `/federated/status` | Federated learning status |
| `POST` | `/federated/train-round` | Trigger federated round |

---

## 🧑‍⚕️ Demo Patients

| ID | Name | Age | Primary Conditions |
|----|------|-----|--------------------|
| PT-001 | Eleanor Vance | 72F | Hypertension, T2DM, Atrial Fibrillation |
| PT-002 | Marcus Chen | 58M | CAD, COPD, Obesity |
| PT-003 | Sofia Rodriguez | 45F | Asthma, Anxiety, Migraine |
| PT-004 | James O'Brien | 67M | CKD, T2DM, Hypertension, Hyperlipidaemia |
| PT-005 | Amara Okafor | 54F | Malignancy, Depression, Hypothyroidism |
| PT-006 | Walter Nguyen | 79M | Heart Failure, AF, COPD, Sleep Apnoea |

---

## ⚠️ Disclaimer

This project is a **research prototype** for demonstrating clinical AI architectures. It is **not validated for clinical use** and must not be used for actual medical decision-making.
