"""Curated, source-grounded symptom questions for seeded DermaVision conditions.

Only the 10 conditions with verified seeded knowledge in `knowledge_seed.py`
are supported here. Unmapped `model_1` class labels are explicitly unsupported
until reliable clinical knowledge is added and reviewed.
"""

from typing import Any, Dict, List, Optional

STANDARD_YNU_OPTIONS = ["Yes", "No", "Not sure"]

CURATED_SYMPTOM_KNOWLEDGE: List[Dict[str, Any]] = [
    {
        "condition_slug": "acne",
        "condition_name": "Acne",
        "model_class_labels": [
            "Acne + Truncal Acne",
            "Acne Conglobata",
            "Acne Scars",
        ],
        "common_symptoms": [
            "Open and closed comedones (blackheads and whiteheads)",
            "Tender red papules or pus-filled pustules on face, chest, or upper back",
            "Oily skin and possible post-inflammatory dark marks",
        ],
        "warning_signs": [
            "Deep painful nodules or cysts leaving scars",
            "Sudden severe flare with fever or joint aches",
        ],
        "questions": [
            {
                "id": "acne_comedones",
                "prompt": "Do you notice blackheads or whiteheads in the affected area?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
            {
                "id": "acne_pustules_oily",
                "prompt": "Are there tender red bumps or pus-filled spots on oily skin (face, chest, or upper back)?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
            {
                "id": "acne_deep_nodules",
                "prompt": "Are there deep, painful lumps or cysts that are leaving scars?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
        ],
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/acne",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
    {
        "condition_slug": "eczema",
        "condition_name": "Eczema",
        "model_class_labels": [
            "Atopic Dermatitis",
            "Eczema + Dry Discoid Eczema",
            "Infected Eczema + Dyshidrotic Eczema",
        ],
        "common_symptoms": [
            "Dry, itchy, inflamed, or scaly patches",
            "Skin thickening from scratching or occasional oozing/crusting",
        ],
        "warning_signs": [
            "Yellow crusting, pus, spreading warmth, or fever (possible secondary infection)",
            "Rapidly worsening painful blisters",
        ],
        "questions": [
            {
                "id": "eczema_dry_itchy",
                "prompt": "Is the affected skin dry, itchy, inflamed, or scaly?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
            {
                "id": "eczema_infection_signs",
                "prompt": "Do you see yellow crusting, pus, spreading warmth, or have a fever?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
        ],
        "source_name": "NHS",
        "source_url": "https://www.nhs.uk/conditions/atopic-eczema/",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
    {
        "condition_slug": "psoriasis",
        "condition_name": "Psoriasis",
        "model_class_labels": [
            "Psoriasis + Psoriasis Vulgaris",
            "Guttate Psoriasis",
        ],
        "common_symptoms": [
            "Well-demarcated raised plaques with silvery-white scale",
            "Commonly on elbows, knees, scalp, or lower back",
        ],
        "warning_signs": [
            "Joint pain/stiffness (possible psoriatic arthritis)",
            "Widespread fiery redness or pus-filled bumps with fever",
        ],
        "questions": [
            {
                "id": "psoriasis_silvery_plaques",
                "prompt": "Are there well-defined raised patches with silvery-white scale (e.g., on elbows, knees, scalp, or lower back)?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
            {
                "id": "psoriasis_joint_pain",
                "prompt": "Are you experiencing joint pain or stiffness alongside the skin patches?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
        ],
        "source_name": "AAD",
        "source_url": "https://www.aad.org/public/diseases/psoriasis",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
    {
        "condition_slug": "tinea-corporis",
        "condition_name": "Tinea Corporis",
        "model_class_labels": [
            "Tinea (Ringworm) + Tinea Corporis",
            "Tinea Cruris",
            "Tinea Faciei",
            "Tinea Manuum",
            "Tinea Pedis",
        ],
        "common_symptoms": [
            "Itchy, circular or ring-shaped patch with a scaly raised edge",
            "Central clearing as the ring expands",
        ],
        "warning_signs": [
            "Spreading redness, pus, severe pain, or scalp involvement with hair loss",
        ],
        "questions": [
            {
                "id": "tinea_ring_edge",
                "prompt": "Does the rash have an itchy, circular or ring-shaped raised scaly border?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
            {
                "id": "tinea_scalp_pus",
                "prompt": "Is there spreading redness, pus, severe pain, or scalp involvement with hair loss?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
        ],
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/tinea-corporis",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
    {
        "condition_slug": "vitiligo",
        "condition_name": "Vitiligo",
        "model_class_labels": ["Vitiligo"],
        "common_symptoms": [
            "Smooth, well-defined white or depigmented patches of skin",
            "Symmetrical distribution around hands, face, or body folds",
        ],
        "warning_signs": [
            "Rapidly spreading depigmentation or associated thyroid/autoimmune symptoms",
        ],
        "questions": [
            {
                "id": "vitiligo_white_patches",
                "prompt": "Are the patches smooth, well-defined, and completely lighter/white compared to surrounding skin?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
            {
                "id": "vitiligo_rapid_spread",
                "prompt": "Are the depigmented patches spreading rapidly?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
        ],
        "source_name": "NHS",
        "source_url": "https://www.nhs.uk/conditions/vitiligo/",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
    {
        "condition_slug": "melasma",
        "condition_name": "Melasma",
        "model_class_labels": ["Melasma"],
        "common_symptoms": [
            "Symmetrical brown or grey-brown patches on cheeks, forehead, nose, or upper lip",
        ],
        "warning_signs": [
            "A single dark spot that is asymmetric, changing shape, bleeding, or has irregular borders",
        ],
        "questions": [
            {
                "id": "melasma_symmetrical_patches",
                "prompt": "Are the brown or grey-brown patches symmetrical on sun-exposed facial areas?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
            {
                "id": "melasma_changing_spot",
                "prompt": "Is there a single dark spot that is changing shape, bleeding, or has irregular borders?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
        ],
        "source_name": "AAD",
        "source_url": "https://www.aad.org/public/diseases/a-z/melasma-overview",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
    {
        "condition_slug": "melanoma",
        "condition_name": "Melanoma",
        "model_class_labels": ["Melanoma"],
        "common_symptoms": [
            "Asymmetric dark or multi-colored spot, irregular border, diameter > 6 mm, or evolving shape/color",
        ],
        "warning_signs": [
            "Rapidly changing mole, bleeding, crusting, ulceration, or a new dark streak under a nail",
        ],
        "questions": [
            {
                "id": "melanoma_abcde",
                "prompt": "Does the spot show asymmetry, irregular borders, multiple colors, or recent change in size/shape?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
            {
                "id": "melanoma_bleeding_ulcer",
                "prompt": "Is the spot bleeding, crusting, or ulcerating?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
        ],
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/melanoma",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
    {
        "condition_slug": "basal-cell-carcinoma",
        "condition_name": "Basal Cell Carcinoma",
        "model_class_labels": ["Basal Cell Carcinoma"],
        "common_symptoms": [
            "Pearly or translucent bump with tiny visible blood vessels",
            "Non-healing sore that bleeds, crusts, or recurs",
        ],
        "warning_signs": [
            "Any sore that fails to heal within 4 weeks or bleeds easily",
        ],
        "questions": [
            {
                "id": "bcc_pearly_bump",
                "prompt": "Is it a pearly or translucent bump with tiny visible blood vessels?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
            {
                "id": "bcc_non_healing_sore",
                "prompt": "Is it a sore that has failed to heal within 4 weeks or bleeds easily?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
        ],
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/basal-cell-carcinoma",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
    {
        "condition_slug": "squamous-cell-carcinoma",
        "condition_name": "Squamous Cell Carcinoma",
        "model_class_labels": ["Squamous Cell Carcinoma"],
        "common_symptoms": [
            "Firm red nodule, rough scaly patch, or crusted sore that may bleed",
        ],
        "warning_signs": [
            "Rapidly growing tender lump or non-healing ulcer on sun-exposed skin",
        ],
        "questions": [
            {
                "id": "scc_firm_nodule",
                "prompt": "Is there a firm red lump, rough scaly patch, or crusted sore on sun-exposed skin?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
            {
                "id": "scc_rapid_growth",
                "prompt": "Is the lump growing rapidly, tender, or failing to heal?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
        ],
        "source_name": "AAD",
        "source_url": "https://www.aad.org/public/diseases/skin-cancer/types/common/scc",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
    {
        "condition_slug": "actinic-keratosis",
        "condition_name": "Actinic Keratosis",
        "model_class_labels": ["Actinic Keratosis"],
        "common_symptoms": [
            "Rough, dry, sandpaper-like scaly patch on chronically sun-exposed skin",
        ],
        "warning_signs": [
            "Thickening, tenderness, bleeding, or rapid growth (requires evaluation to rule out SCC)",
        ],
        "questions": [
            {
                "id": "ak_sandpaper_patch",
                "prompt": "Does the patch feel rough, dry, or sandpaper-like on chronically sun-exposed skin?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": False,
            },
            {
                "id": "ak_thickening_bleeding",
                "prompt": "Is the patch thickening, tender, bleeding, or growing rapidly?",
                "answer_type": "yes_no_unsure",
                "options": STANDARD_YNU_OPTIONS,
                "is_red_flag": True,
            },
        ],
        "source_name": "DermNet NZ",
        "source_url": "https://dermnetnz.org/topics/actinic-keratosis",
        "review_status": "pending_clinical_review",
        "last_reviewed": "2026-12-01",
    },
]


def _build_label_index() -> Dict[str, Dict[str, Any]]:
    index: Dict[str, Dict[str, Any]] = {}
    for entry in CURATED_SYMPTOM_KNOWLEDGE:
        index[entry["condition_name"].lower()] = entry
        index[entry["condition_slug"].lower()] = entry
        for label in entry["model_class_labels"]:
            index[label.lower()] = entry
    return index


_LABEL_INDEX = _build_label_index()


def get_symptom_knowledge_for_label(label: str) -> Optional[Dict[str, Any]]:
    """Return curated symptom knowledge for a supported condition or model_1 label.

    Returns None for unmapped labels so callers can explicitly mark them unsupported.
    """
    key = (label or "").strip().lower()
    if not key:
        return None
    return _LABEL_INDEX.get(key)
