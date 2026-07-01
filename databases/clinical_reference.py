"""Clinical reference data grounded in public clinical datasets.

Data provenance
---------------
1. Charlson/Deyo Comorbidity Index (ICD-10-CM mapped) — the ``charlson`` weight and
   ICD-10 prefixes for each registry entry follow the validated Charlson/Deyo
   variant (Deyo 1992; Quan 2005 ICD-10 coding). This lets an arbitrary recognised
   diagnosis map to a body system and mortality weight instead of a hardcoded set.
2. CPIC / PharmGKB pharmacogenomics + DrugBank-style interaction pairs — used by the
   knowledge graph for gene-drug and drug-drug alerts.
3. MIMIC-IV / eICU-derived vital-sign reference ranges — the normal/critical bands
   surfaced alongside forecasts and alerts.

The resolver accepts free text ("high blood pressure", "afib", "T2DM", "heart
attack") and maps it to a canonical condition. Unrecognised terms degrade
gracefully to a low-weight generic entry so the twin never fails on novel input.
"""
from __future__ import annotations

import difflib
import re
from typing import Any, Dict, List


# ---------------------------------------------------------------------------
# Condition registry (Charlson/Deyo grounded)
# ---------------------------------------------------------------------------
# Each entry:
#   display     - human readable name
#   system      - body system used for grouping + environmental sensitivity
#   icd10       - representative ICD-10-CM prefix/range
#   charlson    - Charlson/Deyo mortality weight (0 for non-Charlson chronic disease)
#   cardiac     - additive contribution to the cardiac risk model score
#   sepsis      - baseline susceptibility added to the sepsis early-warning score
#   readmission - additive contribution to the 30-day readmission model
CONDITION_REGISTRY: Dict[str, Dict[str, Any]] = {
    # --- Cardiovascular ---
    "myocardial_infarction": {"display": "Myocardial infarction", "system": "cardiovascular", "icd10": "I21-I22", "charlson": 1, "cardiac": 1.4, "sepsis": 0.1, "readmission": 0.35},
    "coronary_artery_disease": {"display": "Coronary artery disease", "system": "cardiovascular", "icd10": "I25", "charlson": 1, "cardiac": 1.2, "sepsis": 0.0, "readmission": 0.25},
    "heart_failure": {"display": "Congestive heart failure", "system": "cardiovascular", "icd10": "I50", "charlson": 1, "cardiac": 1.3, "sepsis": 0.1, "readmission": 0.4},
    "atrial_fibrillation": {"display": "Atrial fibrillation", "system": "cardiovascular", "icd10": "I48", "charlson": 0, "cardiac": 0.9, "sepsis": 0.0, "readmission": 0.2},
    "hypertension": {"display": "Hypertension", "system": "cardiovascular", "icd10": "I10", "charlson": 0, "cardiac": 0.7, "sepsis": 0.0, "readmission": 0.1},
    "peripheral_vascular_disease": {"display": "Peripheral vascular disease", "system": "cardiovascular", "icd10": "I73", "charlson": 1, "cardiac": 0.6, "sepsis": 0.1, "readmission": 0.2},
    "cerebrovascular_disease": {"display": "Cerebrovascular disease", "system": "neurologic", "icd10": "I60-I69", "charlson": 1, "cardiac": 0.5, "sepsis": 0.1, "readmission": 0.3},

    # --- Metabolic / endocrine ---
    "diabetes": {"display": "Diabetes mellitus", "system": "metabolic", "icd10": "E11", "charlson": 1, "cardiac": 0.9, "sepsis": 0.3, "readmission": 0.25},
    "diabetes_with_complications": {"display": "Diabetes with complications", "system": "metabolic", "icd10": "E11.2-E11.6", "charlson": 2, "cardiac": 1.1, "sepsis": 0.4, "readmission": 0.35},
    "hyperlipidemia": {"display": "Hyperlipidemia", "system": "metabolic", "icd10": "E78", "charlson": 0, "cardiac": 0.6, "sepsis": 0.0, "readmission": 0.05},
    "obesity": {"display": "Obesity", "system": "metabolic", "icd10": "E66", "charlson": 0, "cardiac": 0.5, "sepsis": 0.1, "readmission": 0.1},
    "hypothyroidism": {"display": "Hypothyroidism", "system": "metabolic", "icd10": "E03", "charlson": 0, "cardiac": 0.2, "sepsis": 0.0, "readmission": 0.05},

    # --- Respiratory ---
    "copd": {"display": "Chronic pulmonary disease (COPD)", "system": "respiratory", "icd10": "J44", "charlson": 1, "cardiac": 0.6, "sepsis": 0.3, "readmission": 0.35},
    "asthma": {"display": "Asthma", "system": "respiratory", "icd10": "J45", "charlson": 0, "cardiac": 0.2, "sepsis": 0.1, "readmission": 0.15},
    "pulmonary_fibrosis": {"display": "Pulmonary fibrosis", "system": "respiratory", "icd10": "J84", "charlson": 1, "cardiac": 0.4, "sepsis": 0.2, "readmission": 0.25},
    "sleep_apnea": {"display": "Obstructive sleep apnea", "system": "respiratory", "icd10": "G47.3", "charlson": 0, "cardiac": 0.5, "sepsis": 0.0, "readmission": 0.1},

    # --- Renal ---
    "chronic_kidney_disease": {"display": "Chronic kidney disease", "system": "renal", "icd10": "N18", "charlson": 2, "cardiac": 0.8, "sepsis": 0.4, "readmission": 0.35},
    "end_stage_renal_disease": {"display": "End-stage renal disease", "system": "renal", "icd10": "N18.6", "charlson": 2, "cardiac": 1.0, "sepsis": 0.6, "readmission": 0.45},

    # --- Hepatic / GI ---
    "mild_liver_disease": {"display": "Mild liver disease", "system": "hepatic", "icd10": "K70-K73", "charlson": 1, "cardiac": 0.2, "sepsis": 0.3, "readmission": 0.2},
    "moderate_severe_liver_disease": {"display": "Moderate/severe liver disease", "system": "hepatic", "icd10": "K72", "charlson": 3, "cardiac": 0.3, "sepsis": 0.6, "readmission": 0.4},
    "peptic_ulcer_disease": {"display": "Peptic ulcer disease", "system": "gastrointestinal", "icd10": "K25-K27", "charlson": 1, "cardiac": 0.1, "sepsis": 0.2, "readmission": 0.15},
    "gerd": {"display": "Gastroesophageal reflux disease", "system": "gastrointestinal", "icd10": "K21", "charlson": 0, "cardiac": 0.0, "sepsis": 0.0, "readmission": 0.05},

    # --- Neurologic / psychiatric ---
    "dementia": {"display": "Dementia", "system": "neurologic", "icd10": "F00-F03", "charlson": 1, "cardiac": 0.2, "sepsis": 0.2, "readmission": 0.3},
    "parkinsons": {"display": "Parkinson's disease", "system": "neurologic", "icd10": "G20", "charlson": 0, "cardiac": 0.2, "sepsis": 0.2, "readmission": 0.25},
    "epilepsy": {"display": "Epilepsy", "system": "neurologic", "icd10": "G40", "charlson": 0, "cardiac": 0.1, "sepsis": 0.1, "readmission": 0.2},
    "hemiplegia": {"display": "Hemiplegia or paraplegia", "system": "neurologic", "icd10": "G81-G82", "charlson": 2, "cardiac": 0.2, "sepsis": 0.3, "readmission": 0.3},
    "migraine": {"display": "Migraine", "system": "neurologic", "icd10": "G43", "charlson": 0, "cardiac": 0.1, "sepsis": 0.0, "readmission": 0.05},
    "depression": {"display": "Depression", "system": "psychiatric", "icd10": "F32-F33", "charlson": 0, "cardiac": 0.2, "sepsis": 0.0, "readmission": 0.2},
    "anxiety": {"display": "Anxiety disorder", "system": "psychiatric", "icd10": "F41", "charlson": 0, "cardiac": 0.2, "sepsis": 0.0, "readmission": 0.1},

    # --- Immune / rheumatologic / oncologic ---
    "rheumatologic_disease": {"display": "Rheumatologic disease", "system": "immune", "icd10": "M05-M06, M32-M34", "charlson": 1, "cardiac": 0.3, "sepsis": 0.3, "readmission": 0.2},
    "malignancy": {"display": "Malignancy (localized)", "system": "oncologic", "icd10": "C00-C75", "charlson": 2, "cardiac": 0.2, "sepsis": 0.4, "readmission": 0.3},
    "metastatic_solid_tumor": {"display": "Metastatic solid tumor", "system": "oncologic", "icd10": "C77-C80", "charlson": 6, "cardiac": 0.3, "sepsis": 0.6, "readmission": 0.5},
    "leukemia": {"display": "Leukemia", "system": "oncologic", "icd10": "C91-C95", "charlson": 2, "cardiac": 0.2, "sepsis": 0.6, "readmission": 0.35},
    "lymphoma": {"display": "Lymphoma", "system": "oncologic", "icd10": "C81-C85", "charlson": 2, "cardiac": 0.2, "sepsis": 0.5, "readmission": 0.3},
    "aids_hiv": {"display": "AIDS/HIV", "system": "immune", "icd10": "B20", "charlson": 6, "cardiac": 0.2, "sepsis": 0.6, "readmission": 0.3},

    # --- Musculoskeletal ---
    "osteoarthritis": {"display": "Osteoarthritis", "system": "musculoskeletal", "icd10": "M15-M19", "charlson": 0, "cardiac": 0.0, "sepsis": 0.0, "readmission": 0.1},
    "osteoporosis": {"display": "Osteoporosis", "system": "musculoskeletal", "icd10": "M80-M81", "charlson": 0, "cardiac": 0.0, "sepsis": 0.0, "readmission": 0.1},
}


# ---------------------------------------------------------------------------
# Alias table -> canonical key (normalised with underscores)
# ---------------------------------------------------------------------------
CONDITION_ALIASES: Dict[str, str] = {
    # diabetes
    "type_2_diabetes": "diabetes", "type_ii_diabetes": "diabetes", "t2dm": "diabetes",
    "dm2": "diabetes", "diabetes_mellitus": "diabetes", "diabetes_type_2": "diabetes",
    "type_1_diabetes": "diabetes", "t1dm": "diabetes", "diabetic": "diabetes",
    "uncontrolled_diabetes": "diabetes_with_complications", "diabetic_nephropathy": "diabetes_with_complications",
    "diabetic_neuropathy": "diabetes_with_complications", "diabetic_retinopathy": "diabetes_with_complications",
    # hypertension
    "high_blood_pressure": "hypertension", "htn": "hypertension", "hbp": "hypertension",
    "essential_hypertension": "hypertension", "raised_blood_pressure": "hypertension",
    # lipids
    "high_cholesterol": "hyperlipidemia", "dyslipidemia": "hyperlipidemia",
    "hypercholesterolemia": "hyperlipidemia", "cholesterol": "hyperlipidemia",
    # cardiac
    "afib": "atrial_fibrillation", "a_fib": "atrial_fibrillation", "af": "atrial_fibrillation",
    "atrial_fib": "atrial_fibrillation", "heart_attack": "myocardial_infarction",
    "mi": "myocardial_infarction", "stemi": "myocardial_infarction", "nstemi": "myocardial_infarction",
    "chf": "heart_failure", "congestive_heart_failure": "heart_failure",
    "cardiac_failure": "heart_failure", "cad": "coronary_artery_disease",
    "ischemic_heart_disease": "coronary_artery_disease", "ihd": "coronary_artery_disease",
    "angina": "coronary_artery_disease", "pad": "peripheral_vascular_disease",
    "pvd": "peripheral_vascular_disease",
    # cerebrovascular
    "stroke": "cerebrovascular_disease", "cva": "cerebrovascular_disease",
    "tia": "cerebrovascular_disease", "transient_ischemic_attack": "cerebrovascular_disease",
    # respiratory
    "chronic_obstructive_pulmonary_disease": "copd", "emphysema": "copd",
    "chronic_bronchitis": "copd", "osa": "sleep_apnea",
    "obstructive_sleep_apnea": "sleep_apnea", "ipf": "pulmonary_fibrosis",
    # renal
    "ckd": "chronic_kidney_disease", "kidney_disease": "chronic_kidney_disease",
    "renal_disease": "chronic_kidney_disease", "renal_failure": "chronic_kidney_disease",
    "esrd": "end_stage_renal_disease", "dialysis": "end_stage_renal_disease",
    # hepatic / GI
    "cirrhosis": "moderate_severe_liver_disease", "liver_failure": "moderate_severe_liver_disease",
    "hepatitis": "mild_liver_disease", "fatty_liver": "mild_liver_disease", "nafld": "mild_liver_disease",
    "pud": "peptic_ulcer_disease", "ulcer": "peptic_ulcer_disease", "acid_reflux": "gerd", "reflux": "gerd",
    # neuro / psych
    "alzheimers": "dementia", "alzheimer": "dementia", "alzheimers_disease": "dementia",
    "parkinson": "parkinsons", "parkinson_disease": "parkinsons",
    "seizure_disorder": "epilepsy", "seizures": "epilepsy",
    "paraplegia": "hemiplegia", "hemiparesis": "hemiplegia",
    "migraines": "migraine", "mdd": "depression", "major_depression": "depression",
    "gad": "anxiety", "generalized_anxiety_disorder": "anxiety",
    # immune / onc
    "ra": "rheumatologic_disease", "rheumatoid_arthritis": "rheumatologic_disease",
    "lupus": "rheumatologic_disease", "sle": "rheumatologic_disease",
    "connective_tissue_disease": "rheumatologic_disease",
    "cancer": "malignancy", "tumor": "malignancy", "carcinoma": "malignancy", "neoplasm": "malignancy",
    "metastatic_cancer": "metastatic_solid_tumor", "mets": "metastatic_solid_tumor",
    "hiv": "aids_hiv", "aids": "aids_hiv",
    # msk
    "arthritis": "osteoarthritis", "oa": "osteoarthritis", "degenerative_joint_disease": "osteoarthritis",
    # metabolic
    "obese": "obesity", "morbid_obesity": "obesity",
    "hypothyroid": "hypothyroidism", "underactive_thyroid": "hypothyroidism",
}


# ---------------------------------------------------------------------------
# Comorbidity graph edges (real disease associations, canonical keys)
# ---------------------------------------------------------------------------
COMORBIDITY_EDGES: List[Dict[str, Any]] = [
    {"condition_a": "hypertension", "condition_b": "coronary_artery_disease", "strength": 0.85},
    {"condition_a": "hypertension", "condition_b": "heart_failure", "strength": 0.7},
    {"condition_a": "hypertension", "condition_b": "chronic_kidney_disease", "strength": 0.68},
    {"condition_a": "coronary_artery_disease", "condition_b": "myocardial_infarction", "strength": 0.8},
    {"condition_a": "coronary_artery_disease", "condition_b": "heart_failure", "strength": 0.66},
    {"condition_a": "diabetes", "condition_b": "chronic_kidney_disease", "strength": 0.72},
    {"condition_a": "diabetes", "condition_b": "coronary_artery_disease", "strength": 0.7},
    {"condition_a": "diabetes", "condition_b": "peripheral_vascular_disease", "strength": 0.6},
    {"condition_a": "diabetes", "condition_b": "diabetes_with_complications", "strength": 0.55},
    {"condition_a": "obesity", "condition_b": "diabetes", "strength": 0.78},
    {"condition_a": "obesity", "condition_b": "sleep_apnea", "strength": 0.7},
    {"condition_a": "obesity", "condition_b": "hypertension", "strength": 0.68},
    {"condition_a": "hyperlipidemia", "condition_b": "coronary_artery_disease", "strength": 0.74},
    {"condition_a": "atrial_fibrillation", "condition_b": "cerebrovascular_disease", "strength": 0.65},
    {"condition_a": "atrial_fibrillation", "condition_b": "heart_failure", "strength": 0.6},
    {"condition_a": "copd", "condition_b": "heart_failure", "strength": 0.58},
    {"condition_a": "copd", "condition_b": "pulmonary_fibrosis", "strength": 0.4},
    {"condition_a": "chronic_kidney_disease", "condition_b": "end_stage_renal_disease", "strength": 0.5},
    {"condition_a": "chronic_kidney_disease", "condition_b": "heart_failure", "strength": 0.55},
    {"condition_a": "sleep_apnea", "condition_b": "atrial_fibrillation", "strength": 0.5},
    {"condition_a": "cerebrovascular_disease", "condition_b": "hemiplegia", "strength": 0.6},
    {"condition_a": "mild_liver_disease", "condition_b": "moderate_severe_liver_disease", "strength": 0.45},
]


# ---------------------------------------------------------------------------
# MIMIC-IV / eICU-derived vital-sign reference ranges
# ---------------------------------------------------------------------------
VITAL_REFERENCE_RANGES: Dict[str, Dict[str, Any]] = {
    "heart_rate": {"unit": "bpm", "normal": [60, 100], "critical_low": 40, "critical_high": 130},
    "systolic_bp": {"unit": "mmHg", "normal": [90, 140], "critical_low": 80, "critical_high": 180},
    "diastolic_bp": {"unit": "mmHg", "normal": [60, 90], "critical_low": 40, "critical_high": 120},
    "respiratory_rate": {"unit": "breaths/min", "normal": [12, 20], "critical_low": 8, "critical_high": 30},
    "spo2": {"unit": "%", "normal": [95, 100], "critical_low": 88, "critical_high": 100},
    "temperature": {"unit": "\u00b0C", "normal": [36.1, 37.8], "critical_low": 35.0, "critical_high": 39.4},
}


_TOKEN_RE = re.compile(r"[^a-z0-9]+")


def normalize(text: str) -> str:
    """Lowercase, strip punctuation, and join tokens with underscores."""
    cleaned = _TOKEN_RE.sub(" ", str(text).lower()).strip()
    return "_".join(cleaned.split())


def _build_match(canonical: str, method: str, raw: str) -> Dict[str, Any]:
    spec = CONDITION_REGISTRY[canonical]
    return {
        "input": raw,
        "canonical": canonical,
        "display": spec["display"],
        "system": spec["system"],
        "icd10": spec["icd10"],
        "charlson": spec["charlson"],
        "cardiac": spec["cardiac"],
        "sepsis": spec["sepsis"],
        "readmission": spec["readmission"],
        "recognized": True,
        "method": method,
    }


def resolve_condition(text: str) -> Dict[str, Any]:
    """Map free-text condition input to a canonical registry entry.

    Resolution order: exact canonical -> alias -> fuzzy -> generic unknown.
    Unknown terms return a low-weight entry flagged ``recognized=False`` so the
    pipeline keeps working on novel input.
    """
    raw = str(text).strip()
    key = normalize(raw)
    if not key:
        return {
            "input": raw, "canonical": "", "display": raw or "(blank)", "system": "other",
            "icd10": None, "charlson": 0, "cardiac": 0.0, "sepsis": 0.0, "readmission": 0.0,
            "recognized": False, "method": "empty",
        }

    if key in CONDITION_REGISTRY:
        return _build_match(key, "exact", raw)
    if key in CONDITION_ALIASES:
        return _build_match(CONDITION_ALIASES[key], "alias", raw)

    candidates = list(CONDITION_REGISTRY.keys()) + list(CONDITION_ALIASES.keys())
    close = difflib.get_close_matches(key, candidates, n=1, cutoff=0.86)
    if close:
        hit = close[0]
        canonical = hit if hit in CONDITION_REGISTRY else CONDITION_ALIASES[hit]
        return _build_match(canonical, "fuzzy", raw)

    return {
        "input": raw, "canonical": key, "display": raw.title(), "system": "other",
        "icd10": None, "charlson": 0, "cardiac": 0.15, "sepsis": 0.0, "readmission": 0.1,
        "recognized": False, "method": "unknown",
    }


def resolve_conditions(conditions: List[str]) -> List[Dict[str, Any]]:
    """Resolve a list of free-text conditions, de-duplicating by canonical key."""
    resolved: List[Dict[str, Any]] = []
    seen: set = set()
    for c in conditions:
        match = resolve_condition(c)
        dedupe_key = match["canonical"] or normalize(match["input"])
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        resolved.append(match)
    return resolved


def summarize_conditions(conditions: List[str]) -> Dict[str, Any]:
    """Aggregate resolved-condition contributions for the risk models."""
    resolved = resolve_conditions(conditions)
    return {
        "resolved": resolved,
        "canonical": [r["canonical"] for r in resolved if r["recognized"]],
        "charlson_total": sum(r["charlson"] for r in resolved),
        "cardiac_total": round(sum(r["cardiac"] for r in resolved), 3),
        "sepsis_total": round(sum(r["sepsis"] for r in resolved), 3),
        "readmission_total": round(sum(r["readmission"] for r in resolved), 3),
        "systems": sorted({r["system"] for r in resolved}),
        "recognized_count": sum(1 for r in resolved if r["recognized"]),
        "unrecognized": [r["input"] for r in resolved if not r["recognized"]],
    }


def condition_catalog() -> List[Dict[str, Any]]:
    """Return the registry as a sorted catalog for UI autocomplete."""
    return sorted(
        (
            {
                "canonical": key,
                "display": spec["display"],
                "system": spec["system"],
                "icd10": spec["icd10"],
                "charlson": spec["charlson"],
            }
            for key, spec in CONDITION_REGISTRY.items()
        ),
        key=lambda x: x["display"],
    )
