"""Deterministic image-and-symptom alignment service.

Compares up to 3 image classification candidates against the user's
curated symptom answers without arbitrary weights or LLM diagnoses.
"""

from typing import Any, Dict, List, Optional

from .symptom_knowledge import get_symptom_knowledge_for_label

UNCERTAINTY_NOTE = (
    "This alignment summary compares visual model candidates with your reported "
    "symptoms for informational purposes only. It is not a medical diagnosis."
)


def _evaluate_candidate_answers(
    questions: List[Dict[str, Any]],
    conditional_answers: Dict[str, Any],
) -> tuple[str, int, int, int, List[str]]:
    yes_count = 0
    no_count = 0
    ignored_count = 0
    triggered_warnings: List[str] = []

    for q in questions:
        qid = q["id"]
        raw = conditional_answers.get(qid)
        ans = str(raw).strip().lower() if raw is not None else ""
        if ans == "yes":
            yes_count += 1
            if q.get("is_red_flag"):
                triggered_warnings.append(q["prompt"])
        elif ans == "no":
            no_count += 1
        else:
            ignored_count += 1

    if yes_count == 0 and no_count == 0:
        status = "insufficient_information"
    elif yes_count > 0 and no_count == 0:
        status = "consistent"
    elif no_count > 0 and yes_count == 0:
        status = "conflicting"
    else:
        status = "mixed"

    return status, yes_count, no_count, ignored_count, triggered_warnings


def compute_image_symptom_alignment(
    model_status: Optional[str],
    predicted_condition: Optional[str],
    alternative_predictions: Optional[List[Dict[str, Any]]],
    requires_urgent_care: bool,
    conditional_answers: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    answers = conditional_answers if isinstance(conditional_answers, dict) else {}

    # Collect up to 3 unique candidates preserving primary-first order
    ordered_candidates: List[str] = []
    if predicted_condition:
        ordered_candidates.append(predicted_condition)
    for alt in alternative_predictions or []:
        cond = alt.get("condition") if isinstance(alt, dict) else None
        if cond and cond not in ordered_candidates:
            ordered_candidates.append(cond)
        if len(ordered_candidates) >= 3:
            break

    medical_warnings: List[str] = []
    if requires_urgent_care:
        medical_warnings.append(
            "The visual model flagged a potentially high-risk lesion pattern; "
            "prompt professional dermatology evaluation is recommended."
        )

    if model_status in (None, "model_unavailable", "inconclusive") or not ordered_candidates:
        return {
            "alignment_status": "insufficient_information",
            "summary": (
                "Image classification is unavailable or inconclusive, so image-symptom "
                "alignment cannot be determined."
            ),
            "primary_supported": False,
            "candidates": [],
            "medical_warnings": medical_warnings,
            "uncertainty_note": UNCERTAINTY_NOTE,
        }

    candidate_results: List[Dict[str, Any]] = []
    for idx, label in enumerate(ordered_candidates):
        role = "primary" if idx == 0 else "alternative"
        entry = get_symptom_knowledge_for_label(label)
        if entry is None:
            candidate_results.append(
                {
                    "condition_label": label,
                    "role": role,
                    "supported": False,
                    "condition_name": None,
                    "alignment_status": "insufficient_information",
                    "yes_count": 0,
                    "no_count": 0,
                    "ignored_count": 0,
                }
            )
            continue

        c_status, y_cnt, n_cnt, ign_cnt, warnings = _evaluate_candidate_answers(
            entry["questions"], answers
        )
        for w in warnings:
            note = f"{entry['condition_name']}: {w}"
            if note not in medical_warnings:
                medical_warnings.append(note)

        candidate_results.append(
            {
                "condition_label": label,
                "role": role,
                "supported": True,
                "condition_name": entry["condition_name"],
                "alignment_status": c_status,
                "yes_count": y_cnt,
                "no_count": n_cnt,
                "ignored_count": ign_cnt,
            }
        )

    primary = candidate_results[0]
    primary_supported = primary["supported"]

    if not primary_supported:
        overall_status = "insufficient_information"
        summary = (
            f"The primary candidate ({primary['condition_label']}) does not have curated "
            "symptom questions yet, so overall image-symptom alignment cannot be established."
        )
    else:
        overall_status = primary["alignment_status"]
        if overall_status == "consistent":
            summary = f"Reported symptoms are consistent with the primary candidate ({primary['condition_name']})."
        elif overall_status == "conflicting":
            summary = f"Reported symptoms conflict with the primary candidate ({primary['condition_name']})."
        elif overall_status == "mixed":
            summary = f"Reported symptoms show mixed alignment with the primary candidate ({primary['condition_name']})."
        else:
            summary = f"Insufficient symptom answers were provided for the primary candidate ({primary['condition_name']})."

    return {
        "alignment_status": overall_status,
        "summary": summary,
        "primary_supported": primary_supported,
        "candidates": candidate_results,
        "medical_warnings": medical_warnings,
        "uncertainty_note": UNCERTAINTY_NOTE,
    }
