import json
import threading
from sqlalchemy.orm import Session

from ..models.db_models import DiseaseInformation, NaturalRemedy, TreatmentInformation
from .symptom_knowledge import load_all_conditions

_SEED_LOCK = threading.Lock()

CLINICAL_DISCLAIMER = (
    "Educational information only. Does not constitute a prescription, drug dosage, "
    "or personalized medical treatment order. Consult a qualified clinician."
)


def ensure_seeded(db: Session) -> None:
    """Fast check to seed lazily if disease_information is not yet populated."""
    if db.query(DiseaseInformation.id).count() >= 280:
        return
    with _SEED_LOCK:
        if db.query(DiseaseInformation.id).count() < 280:
            seed_medical_knowledge(db)


def seed_medical_knowledge(db: Session) -> None:
    """Idempotently seed disease_information, treatment_information, and natural_remedies
    exclusively from backend/app/data/indian_skin_conditions.json.
    """
    entries = load_all_conditions()
    existing_by_slug = {row.slug: row for row in db.query(DiseaseInformation).all()}

    for item in entries:
        slug = item["slug"]
        tr = item.get("treatments") or {}
        urg = item.get("urgency") or {}
        red_flags = list(urg.get("red_flags") or item.get("warning_signs") or [])
        triage_window = str(urg.get("triage_window") or "").strip()
        urgent_warnings = ([f"Triage window: {triage_window}"] if triage_window else []) + red_flags

        disease = existing_by_slug.get(slug)
        if not disease:
            disease = DiseaseInformation(
                slug=slug,
                name=item["name"],
                aliases_json=json.dumps(item.get("aliases", [])),
                category=item["category"],
                overview=item["overview"],
                common_symptoms_json=json.dumps(item.get("common_symptoms", [])),
                warning_signs_json=json.dumps(red_flags),
                when_to_consult_json=json.dumps(item.get("when_to_consult", [])),
                is_cancer_or_precancerous=bool(item.get("is_cancer_or_precancerous", False)),
                source_name=item["source_name"],
                source_url=item["source_url"],
                last_reviewed=item["last_reviewed"],
            )
            db.add(disease)
            db.flush()
            existing_by_slug[slug] = disease
        elif (disease.overview or "").startswith("Clinical reference entry for "):
            # Upgrade previously stubbed rows with full Indian KB data
            disease.aliases_json = json.dumps(item.get("aliases", []))
            disease.category = item["category"]
            disease.overview = item["overview"]
            disease.common_symptoms_json = json.dumps(item.get("common_symptoms", []))
            disease.warning_signs_json = json.dumps(red_flags)
            disease.when_to_consult_json = json.dumps(item.get("when_to_consult", []))
            disease.is_cancer_or_precancerous = bool(item.get("is_cancer_or_precancerous", False))
            disease.source_name = item["source_name"]
            disease.source_url = item["source_url"]
            disease.last_reviewed = item["last_reviewed"]

        has_treatment = db.query(TreatmentInformation.id).filter(TreatmentInformation.disease_id == disease.id).first()
        if not has_treatment:
            db.add(
                TreatmentInformation(
                    disease_id=disease.id,
                    general_treatment_options_json=json.dumps(tr.get("allopathic", [])),
                    basic_skincare_json=json.dumps(tr.get("skincare", [])),
                    things_to_avoid_json=json.dumps(tr.get("things_to_avoid", [])),
                    when_professional_needed_json=json.dumps(item.get("when_to_consult", [])),
                    urgent_warnings_json=json.dumps(urgent_warnings),
                    clinical_disclaimer=CLINICAL_DISCLAIMER,
                    source_name=item["source_name"],
                    source_url=item["source_url"],
                )
            )

        has_remedies = db.query(NaturalRemedy.id).filter(NaturalRemedy.disease_id == disease.id).first()
        if not has_remedies:
            nr = item.get("natural_remedies") or {}
            for r in nr.get("remedies", []):
                if not isinstance(r, dict) or not r.get("name"):
                    continue
                is_app = bool(r.get("is_appropriate", True))
                db.add(
                    NaturalRemedy(
                        disease_id=disease.id,
                        remedy_name=r["name"],
                        helps_with=r.get("helps_with", "Supportive comfort alongside medical guidance."),
                        general_usage=r.get("usage", "Use gently on intact skin only."),
                        evidence_level=r.get("evidence_tier", "Supportive Care"),
                        irritation_allergy_risks=r.get("irritation_allergy_risks", "Possible local contact sensitivity."),
                        who_should_avoid=r.get("who_should_avoid", r.get("contraindications", "Individuals with known sensitivity or open wounds.")),
                        when_to_seek_medical_attention=r.get("when_to_seek_medical_attention", "If symptoms worsen or fail to improve."),
                        is_appropriate=is_app,
                        unavailable_reason=None if is_app else r.get("helps_with"),
                        source_name=r.get("source_name", item["source_name"]),
                        source_url=r.get("source_url", item["source_url"]),
                    )
                )

    db.commit()
