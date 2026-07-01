from __future__ import annotations

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database URLs
    postgres_url: str = "sqlite:///patient_twin.db"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"
    redis_url: str = "redis://localhost:6379/0"
    qdrant_url: str = "http://localhost:6333"
    timescale_url: str = "sqlite:///vitals.db"

    # LLM
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"

    # Geospatial APIs
    airnow_api_key: Optional[str] = None
    openweather_api_key: Optional[str] = None

    # Federated
    federated_server_address: str = "localhost:8080"
    num_hospital_clients: int = 3

    # Kafka
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_vitals_topic: str = "patient-vitals"

    # App
    app_name: str = "Patient Digital Twin"
    debug: bool = True

    # Risk scoring thresholds
    risk_threshold_critical: float = 0.7
    risk_threshold_elevated: float = 0.4

    class Config:
        env_file = ".env"


settings = Settings()
