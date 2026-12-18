from typing import Optional
from fastapi import APIRouter, Depends, Query

from ..core.security import get_current_user
from ..models.db_models import User
from ..schemas.schemas import (
    AdaptiveStepRequest,
    AdaptiveStepResponse,
    ConditionSymptomQuestionsOut,
    SymptomQuestionItem,
    SymptomQuestionsRequest,
    SymptomQuestionsResponse,
)
from ..services.adaptive_tree_service import run_adaptive_step_with_llm
from ..services.symptom_knowledge import (
    KNOWLEDGE_INDEX,
    curate_questions_with_llm,
    get_symptom_knowledge_for_label,
    load_all_conditions,
    split_and_normalize_labels,
)

router = APIRouter(prefix="/api/knowledge", tags=["Treatment & Natural Remedies"])

CLINICAL_DISCLAIMER = (
    "Educational information only. Does not constitute a prescription, drug dosage, "
    "or personalized medical treatment order. Consult a qualified clinician."
)


def serialize_kb_entry(entry: dict) -> dict:
    tr = entry.get("treatments") or {}
    urg = entry.get("urgency") or {}
    red_flags = list(urg.get("red_flags") or entry.get("warning_signs") or [])
    triage_window = str(urg.get("triage_window") or "").strip()
    urgent_warnings = ([f"Triage window: {triage_window}"] if triage_window else []) + red_flags

    raw_rems = [r for r in (entry.get("natural_remedies") or {}).get("remedies", []) if isinstance(r, dict) and r.get("name")]
    remedies_blocked = bool(raw_rems) and all(not bool(r.get("is_appropriate", True)) for r in raw_rems)
    is_cancer = bool(entry.get("is_cancer_or_precancerous", False))
    safety_blocked = is_cancer or remedies_blocked

    return {
        "id": 0,
        "slug": entry["slug"],
        "name": entry["name"],
        "aliases": entry.get("aliases", []),
        "category": entry["category"],
        "overview": entry["overview"],
        "common_symptoms": entry.get("common_symptoms", []),
        "warning_signs": red_flags,
        "when_to_consult": entry.get("when_to_consult", []),
        "is_cancer_or_precancerous": is_cancer,
        "source_name": entry["source_name"],
        "source_url": entry["source_url"],
        "last_reviewed": entry["last_reviewed"],
        "remedy_safety": {
            "safety_blocked": safety_blocked,
            "safety_level": (
                "cancer_or_precancerous"
                if is_cancer
                else ("prompt_medical_evaluation" if safety_blocked else "supportive_care_available")
            ),
            "message": (
                f"Home or natural remedies are NOT appropriate for {entry['name']}. "
                "Prompt evaluation by a qualified dermatologist is required."
                if safety_blocked
                else None
            ),
        },
        "treatment": {
            "general_treatment_options": tr.get("allopathic", []),
            "basic_skincare": tr.get("skincare", []),
            "things_to_avoid": tr.get("things_to_avoid", []),
            "when_professional_needed": entry.get("when_to_consult", []),
            "urgent_warnings": urgent_warnings,
            "clinical_disclaimer": CLINICAL_DISCLAIMER,
            "source_name": entry["source_name"],
            "source_url": entry["source_url"],
        },
        "remedies": []
        if (remedies_blocked and not is_cancer)
        else [
            {
                "id": idx + 1,
                "remedy_name": r["name"],
                "helps_with": r.get("helps_with", "Supportive comfort alongside medical guidance."),
                "general_usage": r.get("usage", "Use gently on intact skin only."),
                "evidence_level": r.get("evidence_tier", "Supportive Care"),
                "irritation_allergy_risks": r.get("irritation_allergy_risks", "Possible local contact sensitivity."),
                "who_should_avoid": r.get("who_should_avoid", r.get("contraindications", "Individuals with known sensitivity or open wounds.")),
                "when_to_seek_medical_attention": r.get("when_to_seek_medical_attention", "If symptoms worsen or fail to improve."),
                "is_appropriate": bool(r.get("is_appropriate", True)),
                "unavailable_reason": None if bool(r.get("is_appropriate", True)) else r.get("helps_with"),
                "source_name": r.get("source_name", entry["source_name"]),
                "source_url": r.get("source_url", entry["source_url"]),
            }
            for idx, r in enumerate(raw_rems)
        ],
    }


@router.get("/conditions")
def list_conditions():
    entries = sorted(load_all_conditions(), key=lambda c: c["name"].lower())
    return [serialize_kb_entry(e) for e in entries]


@router.get("/condition")
def find_condition(name: Optional[str] = Query(None)):
    entries = load_all_conditions()
    if not name:
        return serialize_kb_entry(entries[0]) if entries else None

    exact = get_symptom_knowledge_for_label(name)
    if exact is not None:
        return serialize_kb_entry(exact)

    fuzzy = KNOWLEDGE_INDEX.fuzzy_search(name, limit=1)
    if fuzzy:
        return serialize_kb_entry(fuzzy[0])

    q = name.strip()
    return {
        "id": 0,
        "slug": q.lower().replace(" ", "-"),
        "name": q,
        "category": "General Dermatology",
        "overview": f"Condition-specific educational details for '{q}' were not found. Please consult a qualified dermatologist for examination.",
        "common_symptoms": [],
        "warning_signs": ["Rapidly spreading redness, warmth, pus, severe pain, or fever"],
        "when_to_consult": ["Any persistent, changing, or symptomatic skin lesion"],
        "is_cancer_or_precancerous": any(k in q.lower() for k in ("melanoma", "carcinoma", "keratosis", "cancer")),
        "source_name": "Indian Dermatology KB",
        "source_url": "https://stw.icmr.org.in/",
        "last_reviewed": "2026-12-18",
        "treatment": None,
        "remedies": [],
    }


@router.get("/search")
def search_conditions(
    q: str = Query(..., min_length=1),
    limit: int = Query(5, ge=1, le=10),
):
    """Fuzzy search returning top-N similar skin conditions directly from the in-memory JSON index."""
    matches = KNOWLEDGE_INDEX.fuzzy_search(q, limit=limit)
    return [serialize_kb_entry(m) for m in matches]


@router.post("/symptom-questions", response_model=SymptomQuestionsResponse)
async def get_disease_symptom_questions(
    payload: SymptomQuestionsRequest,
    current_user: User = Depends(get_current_user),
):
    """Return curated symptom questions for up to 5 candidate condition labels."""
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
