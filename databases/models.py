"""Database connections and models for the Patient Digital Twin."""
from __future__ import annotations

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, JSON, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

from config.settings import settings

engine = create_engine(settings.postgres_url, echo=False)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String(50), unique=True, index=True)
    name = Column(String(200))
    age = Column(Integer)
    sex = Column(String(10))
    blood_type = Column(String(5))
    conditions = Column(JSON)  # list of active conditions
    medications = Column(JSON)  # current medications
    allergies = Column(JSON)
    genomic_variants = Column(JSON)  # key actionable variants
    location_lat = Column(Float)
    location_lng = Column(Float)
    zip_code = Column(String(10))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class VitalSign(Base):
    __tablename__ = "vital_signs"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String(50), index=True)
    timestamp = Column(DateTime, index=True)
    heart_rate = Column(Float)
    systolic_bp = Column(Float)
    diastolic_bp = Column(Float)
    spo2 = Column(Float)
    temperature = Column(Float)
    respiratory_rate = Column(Float)
    glucose = Column(Float)


class LabResult(Base):
    __tablename__ = "lab_results"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String(50), index=True)
    timestamp = Column(DateTime, index=True)
    test_name = Column(String(100))
    value = Column(Float)
    unit = Column(String(20))
    reference_low = Column(Float)
    reference_high = Column(Float)
    is_abnormal = Column(Boolean, default=False)


class RiskScore(Base):
    __tablename__ = "risk_scores"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String(50), index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    risk_type = Column(String(50))  # cardiac, sepsis, readmission, etc.
    score = Column(Float)
    confidence = Column(Float)
    contributing_factors = Column(JSON)
    model_version = Column(String(50))


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String(50), index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    severity = Column(String(20))  # critical, high, medium, low
    alert_type = Column(String(50))
    message = Column(Text)
    acknowledged = Column(Boolean, default=False)
    agent_source = Column(String(50))


class TwinSimulation(Base):
    __tablename__ = "twin_simulations"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String(50), index=True)
    timestamp = Column(DateTime, default=datetime.utcnow)
    scenario = Column(Text)  # "what if we add metformin 500mg?"
    predicted_outcome = Column(JSON)
    confidence = Column(Float)
    reasoning = Column(Text)


def init_db():
    Base.metadata.create_all(engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
