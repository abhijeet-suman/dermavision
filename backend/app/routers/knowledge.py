import json
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..models.db_models import DiseaseInformation

router = APIRouter(prefix="/api/knowledge", tags=["Treatment & Natural Remedies"])


def serialize_disease(d: DiseaseInformation) -> dict:
    t = d.treatment_info
    return {
        "id": d.id,
        "slug": d.slug,
        "name": d.name,
        "aliases": json.loads(d.aliases_json or "[]"),
        "category": d.category,
        "overview": d.overview,
        "common_symptoms": json.loads(d.common_symptoms_json or "[]"),
        "warning_signs": json.loads(d.warning_signs_json or "[]"),
        "when_to_consult": json.loads(d.when_to_consult_json or "[]"),
        "is_cancer_or_precancerous": d.is_cancer_or_precancerous,
        "source_name": d.source_name,
        "source_url": d.source_url,
        "last_reviewed": d.last_reviewed,
        "treatment": {
            "general_treatment_options": json.loads(t.general_treatment_options_json or "[]"),
            "basic_skincare": json.loads(t.basic_skincare_json or "[]"),
            "things_to_avoid": json.loads(t.things_to_avoid_json or "[]"),
            "when_professional_needed": json.loads(t.when_professional_needed_json or "[]"),
            "urgent_warnings": json.loads(t.urgent_warnings_json or "[]"),
            "clinical_disclaimer": t.clinical_disclaimer,
            "source_name": t.source_name,
            "source_url": t.source_url,
        }
        if t
        else None,
        "remedies": [
            {
                "id": r.id,
                "remedy_name": r.remedy_name,
                "helps_with": r.helps_with,
                "general_usage": r.general_usage,
                "evidence_level": r.evidence_level,
                "irritation_allergy_risks": r.irritation_allergy_risks,
                "who_should_avoid": r.who_should_avoid,
                "when_to_seek_medical_attention": r.when_to_seek_medical_attention,
                "is_appropriate": r.is_appropriate,
                "unavailable_reason": r.unavailable_reason,
                "source_name": r.source_name,
                "source_url": r.source_url,
            }
            for r in d.natural_remedies
        ],
    }


@router.get("/conditions")
def list_conditions(db: Session = Depends(get_db)):
    rows = db.query(DiseaseInformation).order_by(DiseaseInformation.name.asc()).all()
    return [serialize_disease(r) for r in rows]


@router.get("/condition")
def find_condition(name: Optional[str] = Query(None), db: Session = Depends(get_db)):
    rows = db.query(DiseaseInformation).all()
    if not name:
        return serialize_disease(rows[0]) if rows else None

    q = name.strip().lower()
    for d in rows:
        aliases = [a.lower() for a in json.loads(d.aliases_json or "[]")]
        if d.slug == q or d.name.lower() == q or q in aliases:
            return serialize_disease(d)
    for d in rows:
        aliases = [a.lower() for a in json.loads(d.aliases_json or "[]")]
        if q in d.name.lower() or d.name.lower() in q or any(q in a or a in q for a in aliases):
            return serialize_disease(d)

    return {
        "id": 0,
        "slug": q.replace(" ", "-"),
        "name": name,
        "category": "General Dermatology",
        "overview": f"Condition-specific educational details for '{name}' are not stored locally. Please consult a qualified dermatologist for examination and verified care guidance.",
        "common_symptoms": [],
        "warning_signs": ["Rapid growth, bleeding, oozing, fever, spreading redness, or severe pain"],
        "when_to_consult": ["Any persistent, changing, or symptomatic skin lesion"],
        "is_cancer_or_precancerous": any(k in q for k in ("melanoma", "carcinoma", "keratosis", "cancer")),
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics",
        "last_reviewed": "2026-12-01",
        "treatment": None,
        "remedies": [
            {
                "id": 0,
                "remedy_name": "No Verified Home Remedy Available",
                "helps_with": "Safety precaution",
                "general_usage": "No reliable evidence-based home remedy entry exists for this condition.",
                "evidence_level": "Not Available",
                "irritation_allergy_risks": "Unverified DIY mixtures risk irritation or delayed care.",
                "who_should_avoid": "Everyone — consult a qualified healthcare provider.",
                "when_to_seek_medical_attention": "Promptly if persistent or worsening.",
                "is_appropriate": False,
                "unavailable_reason": f"No reliable curated home-care guidance is available for '{name}'. Please seek professional dermatological advice.",
                "source_name": "DermNet NZ",
                "source_url": "https://dermnetnz.org/topics",
            }
        ],
    }


@router.post("/ask")
async def ask_knowledge_ai(
    payload: dict,
    db: Session = Depends(get_db),
):
    from ..services.rag_service import rag_service

    query = str(payload.get("query") or "").strip()
    mode = str(payload.get("mode") or "treatment").strip().lower()
    if not query:
        return {
            "found": False,
            "llm_configured": rag_service.llm_configured,
            "answer": "Please enter a skin condition or question.",
            "citations": [],
            "retrieved_chunks": [],
        }
    return await rag_service.answer_query(db=db, query=query, mode=mode)
