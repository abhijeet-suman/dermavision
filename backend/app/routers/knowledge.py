import json
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..core.database import get_db
from ..core.security import get_current_user
from ..models.db_models import DiseaseInformation, User
from ..schemas.schemas import (
    AdaptiveStepRequest,
    AdaptiveStepResponse,
    ConditionSymptomQuestionsOut,
    SymptomQuestionItem,
    SymptomQuestionsRequest,
    SymptomQuestionsResponse,
)
from ..services.adaptive_tree_service import run_adaptive_step_with_llm
from ..services.knowledge_seed import ensure_seeded
from ..services.symptom_knowledge import (
    curate_questions_with_llm,
    get_symptom_knowledge_for_label,
    split_and_normalize_labels,
)

router = APIRouter(prefix="/api/knowledge", tags=["Treatment & Natural Remedies"])


def serialize_disease(d: DiseaseInformation) -> dict:
    t = d.treatment_info
    all_rems = list(d.natural_remedies or [])
    remedies_blocked = bool(all_rems) and all(not r.is_appropriate for r in all_rems)
    safety_blocked = bool(d.is_cancer_or_precancerous) or remedies_blocked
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
        "remedy_safety": {
            "safety_blocked": safety_blocked,
            "safety_level": (
                "cancer_or_precancerous"
                if d.is_cancer_or_precancerous
                else ("prompt_medical_evaluation" if safety_blocked else "supportive_care_available")
            ),
            "message": (
                f"Home or natural remedies are NOT appropriate for {d.name}. "
                "Prompt evaluation by a qualified dermatologist is required."
                if safety_blocked
                else None
            ),
        },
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
        "remedies": []
        if (remedies_blocked and not d.is_cancer_or_precancerous)
        else [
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
            for r in all_rems
        ],
    }


@router.get("/conditions")
def list_conditions(db: Session = Depends(get_db)):
    ensure_seeded(db)
    rows = db.query(DiseaseInformation).order_by(DiseaseInformation.name.asc()).all()
    return [serialize_disease(r) for r in rows]


@router.get("/condition")
def find_condition(name: Optional[str] = Query(None), db: Session = Depends(get_db)):
    ensure_seeded(db)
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

    from ..services.rag_service import rag_service

    critical = rag_service._find_critical_condition(db, name or "")
    if critical is not None:
        return {
            "id": 0,
            "slug": "medical-evaluation-required",
            "name": critical["name"],
            "aliases": [],
            "category": "Medical Evaluation Required",
            "overview": critical.get("message") or "Medical evaluation is required.",
            "common_symptoms": [],
            "warning_signs": [critical.get("message") or "Seek professional medical evaluation."],
            "when_to_consult": ["Consult a qualified healthcare professional."],
            "is_cancer_or_precancerous": critical.get("safety_level") == "cancer_or_precancerous",
            "source_name": "DermaVision Safety Policy",
            "source_url": "",
            "last_reviewed": "2026-12-14",
            "remedy_safety": {
                "safety_blocked": True,
                "safety_level": critical.get("safety_level", "prompt_medical_evaluation"),
                "message": critical.get("message"),
            },
            "treatment": None,
            "remedies": [],
        }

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


@router.post("/symptom-questions", response_model=SymptomQuestionsResponse)
async def get_disease_symptom_questions(
    payload: SymptomQuestionsRequest,
    current_user: User = Depends(get_current_user),
):
    """Return curated symptom questions for up to 3 candidate condition labels."""
    by_slug: dict[str, dict] = {}
    unsupported: list[str] = []

    expanded_labels: list[str] = []
    for raw_label in payload.candidate_labels:
        if get_symptom_knowledge_for_label(raw_label) is not None:
            expanded_labels.append(raw_label.strip())
        else:
            expanded_labels.extend(split_and_normalize_labels([raw_label]))

    for label in expanded_labels:
        entry = get_symptom_knowledge_for_label(label)
        if entry is None:
            if label not in unsupported:
                unsupported.append(label)
            continue

        slug = entry["condition_slug"]
        if slug not in by_slug:
            by_slug[slug] = {
                "entry": entry,
                "matched_labels": [label],
            }
        elif label not in by_slug[slug]["matched_labels"]:
            by_slug[slug]["matched_labels"].append(label)

    supported_conditions = []
    has_red_flag = False
    for item in by_slug.values():
        entry = item["entry"]
        questions = [SymptomQuestionItem(**q) for q in entry["questions"]]
        if any(q.is_red_flag for q in questions):
            has_red_flag = True
        supported_conditions.append(
            ConditionSymptomQuestionsOut(
                condition_slug=entry["condition_slug"],
                condition_name=entry["condition_name"],
                matched_labels=item["matched_labels"],
                warning_signs=entry["warning_signs"],
                questions=questions,
                source_name=entry["source_name"],
                source_url=entry["source_url"],
                review_status=entry["review_status"],
                last_reviewed=entry["last_reviewed"],
            )
        )

    if supported_conditions:
        curated = await curate_questions_with_llm(
            [item["entry"] for item in by_slug.values()],
            max_questions=12,
        )
        if curated:
            supported_conditions[0].questions = [SymptomQuestionItem(**q) for q in curated]
            if any(q.is_red_flag for q in supported_conditions[0].questions):
                has_red_flag = True

    return SymptomQuestionsResponse(
        supported_conditions=supported_conditions,
        unsupported_labels=unsupported,
        has_red_flag_questions=has_red_flag,
    )


@router.post("/adaptive-step", response_model=AdaptiveStepResponse)
async def get_adaptive_symptom_step(
    payload: AdaptiveStepRequest,
    current_user: User = Depends(get_current_user),
):
    """Return the next adaptive symptom question and updated candidate weights."""
    result = await run_adaptive_step_with_llm(
        candidates=[c.model_dump() for c in payload.candidates],
        answers=[a.model_dump() for a in payload.answers],
        body_part=payload.body_part,
        duration=payload.duration,
        max_questions=payload.max_questions,
        min_answers=payload.min_answers,
    )
    return AdaptiveStepResponse(**result)
