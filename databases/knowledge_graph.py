"""Graph database operations for disease-gene-drug-pathway knowledge graph."""
from __future__ import annotations

from typing import List, Dict, Any

from databases.clinical_reference import COMORBIDITY_EDGES


class KnowledgeGraph:
    """Interface to Neo4j knowledge graph (falls back to in-memory for demo)."""

    def __init__(self):
        self._graph: Dict[str, List[Dict[str, Any]]] = {}
        self._load_demo_graph()

    def _load_demo_graph(self):
        """Load a demo knowledge graph for drug-disease-gene interactions."""
        self._graph = {
            "drug_interactions": [
                {"drug_a": "warfarin", "drug_b": "aspirin", "severity": "high",
                 "effect": "Increased bleeding risk due to synergistic anticoagulation"},
                {"drug_a": "metformin", "drug_b": "contrast_dye", "severity": "high",
                 "effect": "Risk of lactic acidosis; hold metformin 48h before contrast"},
                {"drug_a": "lisinopril", "drug_b": "potassium", "severity": "medium",
                 "effect": "Hyperkalemia risk; monitor serum K+"},
                {"drug_a": "simvastatin", "drug_b": "amlodipine", "severity": "medium",
                 "effect": "Increased statin levels; limit simvastatin to 20mg"},
                {"drug_a": "ssri", "drug_b": "tramadol", "severity": "high",
                 "effect": "Serotonin syndrome risk"},
                {"drug_a": "warfarin", "drug_b": "amiodarone", "severity": "high",
                 "effect": "Amiodarone inhibits warfarin metabolism; reduce dose and monitor INR"},
                {"drug_a": "clopidogrel", "drug_b": "omeprazole", "severity": "medium",
                 "effect": "Omeprazole reduces clopidogrel activation via CYP2C19; prefer pantoprazole"},
                {"drug_a": "lisinopril", "drug_b": "spironolactone", "severity": "high",
                 "effect": "Additive hyperkalemia risk; monitor potassium closely"},
                {"drug_a": "digoxin", "drug_b": "amiodarone", "severity": "high",
                 "effect": "Amiodarone raises digoxin levels; halve digoxin dose"},
                {"drug_a": "metformin", "drug_b": "alcohol", "severity": "medium",
                 "effect": "Increased lactic acidosis risk with heavy alcohol use"},
            ],
            "gene_drug_response": [
                {"gene": "CYP2D6", "variant": "*4/*4", "drug": "codeine",
                 "effect": "Poor metabolizer — no analgesic effect; use alternative"},
                {"gene": "CYP2C19", "variant": "*2/*2", "drug": "clopidogrel",
                 "effect": "Poor metabolizer — reduced antiplatelet effect; consider prasugrel"},
                {"gene": "HLA-B*5801", "variant": "positive", "drug": "allopurinol",
                 "effect": "High risk of severe cutaneous reaction; contraindicated"},
                {"gene": "VKORC1", "variant": "A/A", "drug": "warfarin",
                 "effect": "Increased sensitivity — reduce initial dose by 50%"},
                {"gene": "CYP2C9", "variant": "*3/*3", "drug": "warfarin",
                 "effect": "Poor metabolizer — markedly reduce warfarin dose; monitor INR"},
                {"gene": "SLCO1B1", "variant": "*5/*5", "drug": "simvastatin",
                 "effect": "Increased myopathy risk; cap dose or switch statin (CPIC)"},
                {"gene": "TPMT", "variant": "*3A/*3A", "drug": "azathioprine",
                 "effect": "Poor metabolizer — severe myelosuppression risk; reduce dose 10-fold"},
                {"gene": "HLA-B*1502", "variant": "positive", "drug": "carbamazepine",
                 "effect": "High risk of Stevens-Johnson syndrome; contraindicated"},
            ],
            "disease_pathways": [
                {"disease": "type_2_diabetes", "pathway": "insulin_signaling",
                 "genes": ["IRS1", "TCF7L2", "PPARG"], "risk_increase": 2.5},
                {"disease": "coronary_artery_disease", "pathway": "lipid_metabolism",
                 "genes": ["LDLR", "PCSK9", "APOB"], "risk_increase": 3.1},
                {"disease": "breast_cancer", "pathway": "DNA_repair",
                 "genes": ["BRCA1", "BRCA2", "TP53"], "risk_increase": 5.0},
            ],
            "comorbidity_edges": COMORBIDITY_EDGES,
        }

    def check_drug_interactions(self, medications: List[str]) -> List[Dict[str, Any]]:
        """Check for drug-drug interactions given a medication list."""
        interactions = []
        meds_lower = [m.lower() for m in medications]
        for interaction in self._graph["drug_interactions"]:
            if (interaction["drug_a"] in meds_lower and interaction["drug_b"] in meds_lower):
                interactions.append(interaction)
        return interactions

    def get_pharmacogenomic_alerts(self, variants: Dict[str, str], medications: List[str]) -> List[Dict[str, Any]]:
        """Check genomic variants against current medications for PGx alerts."""
        alerts = []
        meds_lower = [m.lower() for m in medications]
        for pgx in self._graph["gene_drug_response"]:
            if pgx["gene"] in variants and pgx["drug"] in meds_lower:
                if variants[pgx["gene"]] == pgx["variant"]:
                    alerts.append(pgx)
        return alerts

    def get_comorbidity_risk(self, conditions: List[str]) -> List[Dict[str, Any]]:
        """Get connected comorbidity risks for current conditions."""
        risks = []
        conds_lower = [c.lower().replace(" ", "_") for c in conditions]
        for edge in self._graph["comorbidity_edges"]:
            if edge["condition_a"] in conds_lower and edge["condition_b"] not in conds_lower:
                risks.append({"at_risk_for": edge["condition_b"], "strength": edge["strength"]})
            elif edge["condition_b"] in conds_lower and edge["condition_a"] not in conds_lower:
                risks.append({"at_risk_for": edge["condition_a"], "strength": edge["strength"]})
        return risks

    def get_genetic_risk(self, variants: Dict[str, str]) -> List[Dict[str, Any]]:
        """Assess genetic risk based on known disease pathways."""
        risks = []
        for pathway in self._graph["disease_pathways"]:
            overlap = [g for g in pathway["genes"] if g in variants]
            if overlap:
                risks.append({
                    "disease": pathway["disease"],
                    "pathway": pathway["pathway"],
                    "variants_found": overlap,
                    "risk_multiplier": pathway["risk_increase"],
                })
        return risks
