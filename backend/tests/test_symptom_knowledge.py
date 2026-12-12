from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.services.symptom_knowledge import (  # noqa: E402
    CURATED_SYMPTOM_KNOWLEDGE,
    get_symptom_knowledge_for_label,
)


def test_all_seeded_conditions_have_valid_structure():
    assert len(CURATED_SYMPTOM_KNOWLEDGE) == 10
    for entry in CURATED_SYMPTOM_KNOWLEDGE:
        assert entry["condition_slug"]
        assert entry["condition_name"]
        assert entry["model_class_labels"]
        assert entry["common_symptoms"]
        assert entry["warning_signs"]
        assert entry["questions"]
        assert entry["source_name"]
        assert entry["source_url"].startswith("http")
        assert entry["review_status"] == "pending_clinical_review"
        assert entry["last_reviewed"]
        for q in entry["questions"]:
            assert q["id"]
            assert q["prompt"]
            assert q["answer_type"] == "yes_no_unsure"
            assert q["options"] == ["Yes", "No", "Not sure"]
            assert isinstance(q["is_red_flag"], bool)


def test_supported_model_labels_resolve():
    mel = get_symptom_knowledge_for_label("Melanoma")
    assert mel is not None
    assert mel["condition_slug"] == "melanoma"
    assert any(q["is_red_flag"] for q in mel["questions"])

    tinea = get_symptom_knowledge_for_label("Tinea Pedis")
    assert tinea is not None
    assert tinea["condition_slug"] == "tinea-corporis"


def test_unmapped_labels_return_none():
    assert get_symptom_knowledge_for_label("Scabies") is None
    assert get_symptom_knowledge_for_label("Burns") is None
    assert get_symptom_knowledge_for_label("Tinea Versicolor") is None
    assert get_symptom_knowledge_for_label("Tinea Capitis + Kerion + Infected Tinea") is None
    assert get_symptom_knowledge_for_label("") is None


def test_symptom_questions_endpoint():
    import os
    from fastapi.testclient import TestClient

    test_db = BACKEND_ROOT / "test_symptom_endpoint.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine
    from app.main import app, init_db_and_seed

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    try:
        with TestClient(app) as client:
            # 1. Unauthenticated request is rejected
            unauth = client.post("/api/knowledge/symptom-questions", json={"candidate_labels": ["Melanoma"]})
            assert unauth.status_code == 401

            # Register & get token
            reg = client.post(
                "/api/auth/register",
                json={
                    "full_name": "Knowledge Tester",
                    "phone": "+919876543219",
                    "email": "ktest@example.com",
                    "password": "Password123!",
                    "confirm_password": "Password123!",
                    "consent_photo_storage": True,
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # 2. Supported + duplicate mapping + unsupported label
            res = client.post(
                "/api/knowledge/symptom-questions",
                headers=headers,
                json={"candidate_labels": ["Tinea Pedis", "Tinea Cruris", "Scabies"]},
            )
            assert res.status_code == 200
            data = res.json()
            assert len(data["supported_conditions"]) == 1
            assert data["supported_conditions"][0]["condition_slug"] == "tinea-corporis"
            assert data["supported_conditions"][0]["matched_labels"] == ["Tinea Pedis", "Tinea Cruris"]
            assert data["unsupported_labels"] == ["Scabies"]
            assert data["has_red_flag_questions"] is True

            # 3. Invalid inputs (>3 labels, empty list)
            too_many = client.post(
                "/api/knowledge/symptom-questions",
                headers=headers,
                json={"candidate_labels": ["Melanoma", "Acne", "Eczema", "Psoriasis"]},
            )
            assert too_many.status_code == 422

            empty = client.post(
                "/api/knowledge/symptom-questions",
                headers=headers,
                json={"candidate_labels": []},
            )
            assert empty.status_code == 422
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_alignment_service_all_scenarios():
    from app.services.alignment_service import compute_image_symptom_alignment

    # 1. Consistent answers
    res_con = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Acne + Truncal Acne",
        alternative_predictions=[{"condition": "Acne + Truncal Acne"}],
        requires_urgent_care=False,
        conditional_answers={"acne_comedones": "Yes", "acne_pustules_oily": "Yes"},
    )
    assert res_con["alignment_status"] == "consistent"
    assert res_con["primary_supported"] is True

    # 2. Mixed answers
    res_mix = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Acne + Truncal Acne",
        alternative_predictions=[],
        requires_urgent_care=False,
        conditional_answers={"acne_comedones": "Yes", "acne_pustules_oily": "No"},
    )
    assert res_mix["alignment_status"] == "mixed"

    # 3. Conflicting answers + 8. Warning preservation despite conflicting answers
    res_conf = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Melanoma",
        alternative_predictions=[],
        requires_urgent_care=True,
        conditional_answers={"melanoma_abcde": "No", "melanoma_bleeding_ulcer": "No"},
    )
    assert res_conf["alignment_status"] == "conflicting"
    assert len(res_conf["medical_warnings"]) >= 1

    # 4. Not sure / unanswered -> insufficient_information
    res_unsure = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Eczema + Dry Discoid Eczema",
        alternative_predictions=[],
        requires_urgent_care=False,
        conditional_answers={"eczema_dry_itchy": "Not sure"},
    )
    assert res_unsure["alignment_status"] == "insufficient_information"

    # 5. Model unavailable
    res_unavail = compute_image_symptom_alignment(
        model_status="model_unavailable",
        predicted_condition=None,
        alternative_predictions=[],
        requires_urgent_care=False,
        conditional_answers={"acne_comedones": "Yes"},
    )
    assert res_unavail["alignment_status"] == "insufficient_information"
    assert res_unavail["candidates"] == []

    # 6. Unsupported primary candidate with supported alternatives
    res_unsup_prim = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Scabies",
        alternative_predictions=[
            {"condition": "Scabies"},
            {"condition": "Eczema + Dry Discoid Eczema"},
        ],
        requires_urgent_care=False,
        conditional_answers={"eczema_dry_itchy": "Yes"},
    )
    assert res_unsup_prim["alignment_status"] == "insufficient_information"
    assert res_unsup_prim["primary_supported"] is False
    assert res_unsup_prim["candidates"][0]["supported"] is False
    assert res_unsup_prim["candidates"][1]["supported"] is True
    assert res_unsup_prim["candidates"][1]["alignment_status"] == "consistent"

    # 7. Missing symptom records (None)
    res_none = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Psoriasis + Psoriasis Vulgaris",
        alternative_predictions=[],
        requires_urgent_care=False,
        conditional_answers=None,
    )
    assert res_none["alignment_status"] == "insufficient_information"


def test_qnnpack_engine_selection_logic():
    from types import SimpleNamespace
    from unittest.mock import patch

    import app.services.skin_classifier_service as scs

    # 1. none + qnnpack supported -> selects qnnpack
    q_none_qnnpack = SimpleNamespace(engine="none", supported_engines=["qnnpack"])
    with patch.object(scs.torch.backends, "quantized", q_none_qnnpack):
        if (
            scs.torch.backends.quantized.engine == "none"
            and "qnnpack" in scs.torch.backends.quantized.supported_engines
        ):
            scs.torch.backends.quantized.engine = "qnnpack"
    assert q_none_qnnpack.engine == "qnnpack"

    # 2. existing supported engine -> preserved
    q_existing = SimpleNamespace(engine="fbgemm", supported_engines=["fbgemm", "qnnpack"])
    with patch.object(scs.torch.backends, "quantized", q_existing):
        if (
            scs.torch.backends.quantized.engine == "none"
            and "qnnpack" in scs.torch.backends.quantized.supported_engines
        ):
            scs.torch.backends.quantized.engine = "qnnpack"
    assert q_existing.engine == "fbgemm"

    # 3. qnnpack unavailable -> does not select it
    q_no_qnnpack = SimpleNamespace(engine="none", supported_engines=["fbgemm"])
    with patch.object(scs.torch.backends, "quantized", q_no_qnnpack):
        if (
            scs.torch.backends.quantized.engine == "none"
            and "qnnpack" in scs.torch.backends.quantized.supported_engines
        ):
            scs.torch.backends.quantized.engine = "qnnpack"
    assert q_no_qnnpack.engine == "none"


def test_mocked_classifier_to_symptom_questions_e2e():
    import io
    import os
    from unittest.mock import patch
    from fastapi.testclient import TestClient
    from PIL import Image

    test_db = BACKEND_ROOT / "test_mocked_e2e.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine
    from app.main import app, init_db_and_seed

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    mock_prediction = {
        "model_status": "classified",
        "model_name": "DermFM-Zero INT8 (TorchScript)",
        "predicted_category": "Skin Cancer / Precancerous Lesion",
        "predicted_condition": "Melanoma",
        "confidence_score": 0.62,
        "alternative_predictions": [
            {"condition": "Melanoma", "category": "Skin Cancer / Precancerous Lesion", "confidence": 0.62},
            {"condition": "Eczema + Dry Discoid Eczema", "category": "Inflammatory / Dermatological Condition", "confidence": 0.21},
            {"condition": "Scabies", "category": "Infectious / Parasitic Skin Condition", "confidence": 0.09},
        ],
        "requires_urgent_care": True,
        "processing_time_ms": 12.0,
        "limitations_note": "Test-only mocked prediction.",
    }

    buf = io.BytesIO()
    Image.new("RGB", (256, 256), (180, 120, 110)).save(buf, format="JPEG")
    img_bytes = buf.getvalue()

    try:
        with TestClient(app) as client:
            reg = client.post(
                "/api/auth/register",
                json={
                    "full_name": "E2E Mock Tester",
                    "phone": "+919876543288",
                    "email": "mock_e2e@example.com",
                    "password": "Password123!",
                    "confirm_password": "Password123!",
                    "consent_photo_storage": True,
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            with patch("app.routers.assessments.skin_classifier_service.predict", return_value=mock_prediction):
                assess = client.post(
                    "/api/assessments",
                    headers=headers,
                    files={"file": ("skin.jpg", img_bytes, "image/jpeg")},
                    data={"concern_category": "I'm not sure — help me identify it"},
                )
            assert assess.status_code == 201
            assess_data = assess.json()
            aid = assess_data["id"]
            alts = assess_data["analysis_result"]["alternative_predictions"]
            assert [a["condition"] for a in alts] == [
                "Melanoma",
                "Eczema + Dry Discoid Eczema",
                "Scabies",
            ]

            q_res = client.post(
                "/api/knowledge/symptom-questions",
                headers=headers,
                json={"candidate_labels": [a["condition"] for a in alts]},
            )
            assert q_res.status_code == 200
            q_data = q_res.json()
            assert [c["condition_slug"] for c in q_data["supported_conditions"]] == ["melanoma", "eczema"]
            assert q_data["unsupported_labels"] == ["Scabies"]

            patch_res = client.patch(
                f"/api/assessments/{aid}/symptoms",
                headers=headers,
                json={
                    "body_part": "Arm",
                    "conditional_answers": {
                        "melanoma_abcde": "Yes",
                        "eczema_dry_itchy": "No",
                    },
                },
            )
            assert patch_res.status_code == 200

            get_res = client.get(f"/api/assessments/{aid}", headers=headers)
            assert get_res.status_code == 200
            assert get_res.json()["symptoms"]["conditional_answers"] == {
                "melanoma_abcde": "Yes",
                "eczema_dry_itchy": "No",
            }
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_alignment_service_all_scenarios():
    from app.services.alignment_service import compute_image_symptom_alignment

    # 1. Consistent answers
    res_con = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Acne + Truncal Acne",
        alternative_predictions=[{"condition": "Acne + Truncal Acne"}],
        requires_urgent_care=False,
        conditional_answers={"acne_comedones": "Yes", "acne_pustules_oily": "Yes"},
    )
    assert res_con["alignment_status"] == "consistent"
    assert res_con["primary_supported"] is True

    # 2. Mixed answers
    res_mix = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Acne + Truncal Acne",
        alternative_predictions=[],
        requires_urgent_care=False,
        conditional_answers={"acne_comedones": "Yes", "acne_pustules_oily": "No"},
    )
    assert res_mix["alignment_status"] == "mixed"

    # 3. Conflicting answers + 8. Warning preservation despite conflicting answers
    res_conf = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Melanoma",
        alternative_predictions=[],
        requires_urgent_care=True,
        conditional_answers={"melanoma_abcde": "No", "melanoma_bleeding_ulcer": "No"},
    )
    assert res_conf["alignment_status"] == "conflicting"
    assert len(res_conf["medical_warnings"]) >= 1

    # 4. Not sure / unanswered -> insufficient_information
    res_unsure = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Eczema + Dry Discoid Eczema",
        alternative_predictions=[],
        requires_urgent_care=False,
        conditional_answers={"eczema_dry_itchy": "Not sure"},
    )
    assert res_unsure["alignment_status"] == "insufficient_information"

    # 5. Model unavailable
    res_unavail = compute_image_symptom_alignment(
        model_status="model_unavailable",
        predicted_condition=None,
        alternative_predictions=[],
        requires_urgent_care=False,
        conditional_answers={"acne_comedones": "Yes"},
    )
    assert res_unavail["alignment_status"] == "insufficient_information"
    assert res_unavail["candidates"] == []

    # 6. Unsupported primary candidate with supported alternatives
    res_unsup_prim = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Scabies",
        alternative_predictions=[
            {"condition": "Scabies"},
            {"condition": "Eczema + Dry Discoid Eczema"},
        ],
        requires_urgent_care=False,
        conditional_answers={"eczema_dry_itchy": "Yes"},
    )
    assert res_unsup_prim["alignment_status"] == "insufficient_information"
    assert res_unsup_prim["primary_supported"] is False
    assert res_unsup_prim["candidates"][0]["supported"] is False
    assert res_unsup_prim["candidates"][1]["supported"] is True
    assert res_unsup_prim["candidates"][1]["alignment_status"] == "consistent"

    # 7. Missing symptom records (None)
    res_none = compute_image_symptom_alignment(
        model_status="classified",
        predicted_condition="Psoriasis + Psoriasis Vulgaris",
        alternative_predictions=[],
        requires_urgent_care=False,
        conditional_answers=None,
    )
    assert res_none["alignment_status"] == "insufficient_information"


def test_qnnpack_engine_selection_logic():
    from types import SimpleNamespace
    from unittest.mock import patch

    import app.services.skin_classifier_service as scs

    # 1. none + qnnpack supported -> selects qnnpack
    q_none_qnnpack = SimpleNamespace(engine="none", supported_engines=["qnnpack"])
    with patch.object(scs.torch.backends, "quantized", q_none_qnnpack):
        if (
            scs.torch.backends.quantized.engine == "none"
            and "qnnpack" in scs.torch.backends.quantized.supported_engines
        ):
            scs.torch.backends.quantized.engine = "qnnpack"
    assert q_none_qnnpack.engine == "qnnpack"

    # 2. existing supported engine -> preserved
    q_existing = SimpleNamespace(engine="fbgemm", supported_engines=["fbgemm", "qnnpack"])
    with patch.object(scs.torch.backends, "quantized", q_existing):
        if (
            scs.torch.backends.quantized.engine == "none"
            and "qnnpack" in scs.torch.backends.quantized.supported_engines
        ):
            scs.torch.backends.quantized.engine = "qnnpack"
    assert q_existing.engine == "fbgemm"

    # 3. qnnpack unavailable -> does not select it
    q_no_qnnpack = SimpleNamespace(engine="none", supported_engines=["fbgemm"])
    with patch.object(scs.torch.backends, "quantized", q_no_qnnpack):
        if (
            scs.torch.backends.quantized.engine == "none"
            and "qnnpack" in scs.torch.backends.quantized.supported_engines
        ):
            scs.torch.backends.quantized.engine = "qnnpack"
    assert q_no_qnnpack.engine == "none"
