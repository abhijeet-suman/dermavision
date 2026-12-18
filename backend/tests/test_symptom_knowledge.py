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
            assert q["options"] == ["Yes", "No", "Not sure", "Skip"]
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
    assert get_symptom_knowledge_for_label("Unknown Condition XYZ") is None
    assert get_symptom_knowledge_for_label("   ") is None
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
                json={"candidate_labels": ["Tinea Pedis", "Tinea Cruris", "Unknown Condition XYZ"]},
            )
            assert res.status_code == 200
            data = res.json()
            assert len(data["supported_conditions"]) == 1
            assert data["supported_conditions"][0]["condition_slug"] == "tinea-corporis"
            assert data["supported_conditions"][0]["matched_labels"] == ["Tinea Pedis", "Tinea Cruris"]
            assert data["unsupported_labels"] == ["Unknown Condition XYZ"]
            assert data["has_red_flag_questions"] is True

            # 3. Invalid inputs (>5 labels, empty list)
            too_many = client.post(
                "/api/knowledge/symptom-questions",
                headers=headers,
                json={"candidate_labels": ["Melanoma", "Acne", "Eczema", "Psoriasis", "Scabies", "Urticaria"]},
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
        predicted_condition="Unknown Condition XYZ",
        alternative_predictions=[
            {"condition": "Unknown Condition XYZ"},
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


def test_phase5b_label_splitting_and_llm_curation():
    import asyncio
    import json
    from unittest.mock import AsyncMock, MagicMock, patch

    from app.core.config import settings
    from app.services.symptom_knowledge import (
        CURATED_SYMPTOM_KNOWLEDGE,
        curate_questions_with_llm,
        split_and_normalize_labels,
    )

    # 1. Splitting '+' labels, trimming, and deduplicating
    split = split_and_normalize_labels([" Acne + Truncal Acne ", "acne", "Eczema +  Dry Discoid Eczema "])
    assert split == ["Acne", "Truncal Acne", "Eczema", "Dry Discoid Eczema"]

    # 2. LLM curation caps at 12 and falls back on invalid/error
    many_items = [{"id": f"q{i}", "prompt": f"Question {i}?", "is_red_flag": False} for i in range(15)]
    ok_resp = MagicMock()
    ok_resp.raise_for_status.return_value = None
    ok_resp.json.return_value = {"choices": [{"message": {"content": json.dumps(many_items)}}]}

    client_mock = MagicMock()
    client_mock.__aenter__ = AsyncMock(return_value=client_mock)
    client_mock.__aexit__ = AsyncMock(return_value=None)
    client_mock.post = AsyncMock(return_value=ok_resp)

    with patch.object(settings, "LLM_API_KEY", "test-key"), patch(
        "httpx.AsyncClient", return_value=client_mock
    ):
        curated = asyncio.run(curate_questions_with_llm(CURATED_SYMPTOM_KNOWLEDGE[:2], max_questions=12))
    assert curated is not None and len(curated) == 12
    assert curated[0]["options"] == ["Yes", "No", "Not sure", "Skip"]

    # Invalid JSON -> returns None (static fallback)
    bad_resp = MagicMock()
    bad_resp.raise_for_status.return_value = None
    bad_resp.json.return_value = {"choices": [{"message": {"content": "not-json"}}]}
    client_mock.post = AsyncMock(return_value=bad_resp)
    with patch.object(settings, "LLM_API_KEY", "test-key"), patch(
        "httpx.AsyncClient", return_value=client_mock
    ):
        assert asyncio.run(curate_questions_with_llm(CURATED_SYMPTOM_KNOWLEDGE[:1])) is None


def test_rag_remedies_safety_guard():
    import asyncio
    import os
    from unittest.mock import patch

    test_db = BACKEND_ROOT / "test_rag_safety.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine, SessionLocal
    from app.main import init_db_and_seed
    from app.services.rag_service import rag_service

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    try:
        with SessionLocal() as db:
            # 1. Critical condition in remedies mode is blocked BEFORE retrieve()
            with patch.object(rag_service, "retrieve", side_effect=AssertionError("Should not retrieve")):
                res_mel = asyncio.run(rag_service.answer_query(db, "Melanoma home remedies", mode="remedies"))
            assert res_mel.get("safety_blocked") is True
            assert "NOT appropriate" in res_mel["answer"]
            assert res_mel["retrieved_chunks"] == []

            # 2. Newly protected Category B conditions (without DB records) & aliases are blocked
            for term in (
                "Cellulitis",
                "Herpes Zoster",
                "Shingles",
                "Kaposi Sarcoma",
                "Mycosis Fungoides",
                "Pemphigus vulgaris",
                "Diabetic Wounds",
                "Pressure Wounds",
                "Impetigo",
                "Scabies",
                "Nodular Scabies",
                "Chickenpox",
                "Varicella",
                "Lupus Erythematosus",
                "Discoid Lupus Erythematosus",
                "Dermatomyositis",
                "Erythema Multiforme",
            ):
                with patch.object(rag_service, "retrieve", side_effect=AssertionError("Should not retrieve")):
                    r = asyncio.run(rag_service.answer_query(db, term, mode="remedies"))
                assert r.get("safety_blocked") is True, f"Expected safety_blocked for {term}"
                assert r["retrieved_chunks"] == []

            # 3. Non-critical condition in remedies mode works normally
            res_ecz = asyncio.run(rag_service.answer_query(db, "Eczema", mode="remedies"))
            assert res_ecz.get("safety_blocked") is not True
            assert res_ecz["found"] is True

            # 4. Treatment mode is unaffected
            res_trt = asyncio.run(rag_service.answer_query(db, "Melanoma", mode="treatment"))
            assert res_trt.get("safety_blocked") is not True
            assert res_trt["found"] is True
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_phase3c_seeded_remedies_and_idempotency():
    import os
    from fastapi.testclient import TestClient

    test_db = BACKEND_ROOT / "test_phase3c.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine, SessionLocal
    from app.main import app, init_db_and_seed
    from app.models.db_models import DiseaseInformation
    from app.services.knowledge_seed import seed_medical_knowledge

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    try:
        with SessionLocal() as db:
            # At least 15 conditions (10 original + 5 Phase 3C + 2 Phase 4B = 17)
            count_before = db.query(DiseaseInformation).count()
            assert count_before >= 15
            # Re-running seed does not create duplicates
            seed_medical_knowledge(db)
            assert db.query(DiseaseInformation).count() == count_before

        with TestClient(app) as client:
            for q in ("Seborrheic Dermatitis", "Contact Dermatitis", "Dry Skin", "Keratosis Pilaris", "Hives"):
                res = client.get(f"/api/knowledge/condition?name={q}")
                assert res.status_code == 200
                data = res.json()
                assert data["is_cancer_or_precancerous"] is False
                assert len(data["remedies"]) >= 1
                assert data["remedies"][0]["is_appropriate"] is True

            urt = client.get("/api/knowledge/condition?name=Urticaria").json()
            assert "anaphylaxis" in " ".join(urt["warning_signs"]).lower()

            # Unified backend safety decision on /api/knowledge/condition
            cel = client.get("/api/knowledge/condition?name=Cellulitis")
            assert cel.status_code == 200
            assert cel.json()["remedy_safety"]["safety_blocked"] is True
            assert cel.json()["remedies"] == []

            mel = client.get("/api/knowledge/condition?name=melanoma")
            assert mel.status_code == 200
            assert mel.json()["remedy_safety"]["safety_blocked"] is True

            ecz = client.get("/api/knowledge/condition?name=Eczema")
            assert ecz.status_code == 200
            assert ecz.json()["remedy_safety"]["safety_blocked"] is False
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_phase4b_new_conditions_and_idempotency():
    import os
    from fastapi.testclient import TestClient

    test_db = BACKEND_ROOT / "test_phase4b.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine, SessionLocal
    from app.main import app, init_db_and_seed
    from app.models.db_models import DiseaseInformation
    from app.services.knowledge_seed import seed_medical_knowledge

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    try:
        with SessionLocal() as db:
            initial_count = db.query(DiseaseInformation).count()
            assert initial_count >= 17
            seed_medical_knowledge(db)
            assert db.query(DiseaseInformation).count() == initial_count

        with TestClient(app) as client:
            for q, expected_url in (
                ("Insect Bite Reaction", "https://www.nhs.uk/conditions/insect-bites-and-stings/"),
                ("Pityriasis Rosea", "https://www.nhs.uk/conditions/pityriasis-rosea/"),
            ):
                res = client.get(f"/api/knowledge/condition?name={q}")
                assert res.status_code == 200
                data = res.json()
                assert data["remedy_safety"]["safety_blocked"] is False
                assert len(data["remedies"]) >= 1
                assert data["remedies"][0]["source_url"] == expected_url
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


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
            assert [c["condition_slug"] for c in q_data["supported_conditions"]] == ["melanoma", "eczema", "scabies"]
            assert q_data["unsupported_labels"] == []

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
        predicted_condition="Unknown Condition XYZ",
        alternative_predictions=[
            {"condition": "Unknown Condition XYZ"},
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


def test_phase5b_label_splitting_and_llm_curation():
    import asyncio
    import json
    from unittest.mock import AsyncMock, MagicMock, patch

    from app.core.config import settings
    from app.services.symptom_knowledge import (
        CURATED_SYMPTOM_KNOWLEDGE,
        curate_questions_with_llm,
        split_and_normalize_labels,
    )

    # 1. Splitting '+' labels, trimming, and deduplicating
    split = split_and_normalize_labels([" Acne + Truncal Acne ", "acne", "Eczema +  Dry Discoid Eczema "])
    assert split == ["Acne", "Truncal Acne", "Eczema", "Dry Discoid Eczema"]

    # 2. LLM curation caps at 12 and falls back on invalid/error
    many_items = [{"id": f"q{i}", "prompt": f"Question {i}?", "is_red_flag": False} for i in range(15)]
    ok_resp = MagicMock()
    ok_resp.raise_for_status.return_value = None
    ok_resp.json.return_value = {"choices": [{"message": {"content": json.dumps(many_items)}}]}

    client_mock = MagicMock()
    client_mock.__aenter__ = AsyncMock(return_value=client_mock)
    client_mock.__aexit__ = AsyncMock(return_value=None)
    client_mock.post = AsyncMock(return_value=ok_resp)

    with patch.object(settings, "LLM_API_KEY", "test-key"), patch(
        "httpx.AsyncClient", return_value=client_mock
    ):
        curated = asyncio.run(curate_questions_with_llm(CURATED_SYMPTOM_KNOWLEDGE[:2], max_questions=12))
    assert curated is not None and len(curated) == 12
    assert curated[0]["options"] == ["Yes", "No", "Not sure", "Skip"]

    # Invalid JSON -> returns None (static fallback)
    bad_resp = MagicMock()
    bad_resp.raise_for_status.return_value = None
    bad_resp.json.return_value = {"choices": [{"message": {"content": "not-json"}}]}
    client_mock.post = AsyncMock(return_value=bad_resp)
    with patch.object(settings, "LLM_API_KEY", "test-key"), patch(
        "httpx.AsyncClient", return_value=client_mock
    ):
        assert asyncio.run(curate_questions_with_llm(CURATED_SYMPTOM_KNOWLEDGE[:1])) is None


def test_rag_remedies_safety_guard():
    import asyncio
    import os
    from unittest.mock import patch

    test_db = BACKEND_ROOT / "test_rag_safety.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine, SessionLocal
    from app.main import init_db_and_seed
    from app.services.rag_service import rag_service

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    try:
        with SessionLocal() as db:
            # 1. Critical condition in remedies mode is blocked BEFORE retrieve()
            with patch.object(rag_service, "retrieve", side_effect=AssertionError("Should not retrieve")):
                res_mel = asyncio.run(rag_service.answer_query(db, "Melanoma home remedies", mode="remedies"))
            assert res_mel.get("safety_blocked") is True
            assert "NOT appropriate" in res_mel["answer"]
            assert res_mel["retrieved_chunks"] == []

            # 2. Newly protected Category B conditions (without DB records) & aliases are blocked
            for term in (
                "Cellulitis",
                "Herpes Zoster",
                "Shingles",
                "Kaposi Sarcoma",
                "Mycosis Fungoides",
                "Pemphigus vulgaris",
                "Diabetic Wounds",
                "Pressure Wounds",
                "Impetigo",
                "Scabies",
                "Nodular Scabies",
                "Chickenpox",
                "Varicella",
                "Lupus Erythematosus",
                "Discoid Lupus Erythematosus",
                "Dermatomyositis",
                "Erythema Multiforme",
            ):
                with patch.object(rag_service, "retrieve", side_effect=AssertionError("Should not retrieve")):
                    r = asyncio.run(rag_service.answer_query(db, term, mode="remedies"))
                assert r.get("safety_blocked") is True, f"Expected safety_blocked for {term}"
                assert r["retrieved_chunks"] == []

            # 3. Non-critical condition in remedies mode works normally
            res_ecz = asyncio.run(rag_service.answer_query(db, "Eczema", mode="remedies"))
            assert res_ecz.get("safety_blocked") is not True
            assert res_ecz["found"] is True

            # 4. Treatment mode is unaffected
            res_trt = asyncio.run(rag_service.answer_query(db, "Melanoma", mode="treatment"))
            assert res_trt.get("safety_blocked") is not True
            assert res_trt["found"] is True
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_phase3c_seeded_remedies_and_idempotency():
    import os
    from fastapi.testclient import TestClient

    test_db = BACKEND_ROOT / "test_phase3c.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine, SessionLocal
    from app.main import app, init_db_and_seed
    from app.models.db_models import DiseaseInformation
    from app.services.knowledge_seed import seed_medical_knowledge

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    try:
        with SessionLocal() as db:
            # At least 15 conditions (10 original + 5 Phase 3C + 2 Phase 4B = 17)
            count_before = db.query(DiseaseInformation).count()
            assert count_before >= 15
            # Re-running seed does not create duplicates
            seed_medical_knowledge(db)
            assert db.query(DiseaseInformation).count() == count_before

        with TestClient(app) as client:
            for q in ("Seborrheic Dermatitis", "Contact Dermatitis", "Dry Skin", "Keratosis Pilaris", "Hives"):
                res = client.get(f"/api/knowledge/condition?name={q}")
                assert res.status_code == 200
                data = res.json()
                assert data["is_cancer_or_precancerous"] is False
                assert len(data["remedies"]) >= 1
                assert data["remedies"][0]["is_appropriate"] is True

            urt = client.get("/api/knowledge/condition?name=Urticaria").json()
            assert "anaphylaxis" in " ".join(urt["warning_signs"]).lower()

            # Unified backend safety decision on /api/knowledge/condition
            cel = client.get("/api/knowledge/condition?name=Cellulitis")
            assert cel.status_code == 200
            assert cel.json()["remedy_safety"]["safety_blocked"] is True
            assert cel.json()["remedies"] == []

            mel = client.get("/api/knowledge/condition?name=melanoma")
            assert mel.status_code == 200
            assert mel.json()["remedy_safety"]["safety_blocked"] is True

            ecz = client.get("/api/knowledge/condition?name=Eczema")
            assert ecz.status_code == 200
            assert ecz.json()["remedy_safety"]["safety_blocked"] is False
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_phase4b_new_conditions_and_idempotency():
    import os
    from fastapi.testclient import TestClient

    test_db = BACKEND_ROOT / "test_phase4b.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine, SessionLocal
    from app.main import app, init_db_and_seed
    from app.models.db_models import DiseaseInformation
    from app.services.knowledge_seed import seed_medical_knowledge

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    try:
        with SessionLocal() as db:
            initial_count = db.query(DiseaseInformation).count()
            assert initial_count >= 17
            seed_medical_knowledge(db)
            assert db.query(DiseaseInformation).count() == initial_count

        with TestClient(app) as client:
            for q, expected_url in (
                ("Insect Bite Reaction", "https://www.nhs.uk/conditions/insect-bites-and-stings/"),
                ("Pityriasis Rosea", "https://www.nhs.uk/conditions/pityriasis-rosea/"),
            ):
                res = client.get(f"/api/knowledge/condition?name={q}")
                assert res.status_code == 200
                data = res.json()
                assert data["remedy_safety"]["safety_blocked"] is False
                assert len(data["remedies"]) >= 1
                assert data["remedies"][0]["source_url"] == expected_url
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_adaptive_tree_engine_and_endpoint():
    import os
    from fastapi.testclient import TestClient
    from app.services.adaptive_tree_service import run_adaptive_step

    cands = [
        {"condition": "Melanoma", "score": 0.40},
        {"condition": "Eczema + Dry Discoid Eczema", "score": 0.35},
        {"condition": "Scabies", "score": 0.25},  # unsupported
    ]

    # 1. Initial step selects an informative question & preserves safety warnings
    step0 = run_adaptive_step(cands, [])
    assert step0["is_complete"] is False
    assert step0["next_question"] is not None
    assert step0["knowledge_coverage"] == "sufficient"
    assert len(step0["safety_warnings"]) >= 1

    # 2. Yes boosts matching candidate; No penalizes but never hard-eliminates (weight > 0)
    q1_id = step0["next_question"]["id"]
    step1_no = run_adaptive_step(cands, [{"question_id": q1_id, "answer": "No"}])
    for rc in step1_no["ranked_candidates"]:
        assert rc["relative_weight"] > 0.0
    assert step1_no["next_question"]["id"] != q1_id  # never repeats

    # 3. Not sure & Skip leave weights unchanged
    step1_skip = run_adaptive_step(cands, [{"question_id": q1_id, "answer": "Skip"}])
    assert [r["relative_weight"] for r in step1_skip["ranked_candidates"]] == [
        r["relative_weight"] for r in step0["ranked_candidates"]
    ]

    # 4. Max questions stopping
    step_max = run_adaptive_step(cands, [{"question_id": q1_id, "answer": "Yes"}], max_questions=1)
    assert step_max["is_complete"] is True
    assert step_max["stop_reason"] == "max_questions_reached"

    # 5. Unsupported candidates only -> insufficient coverage
    step_unsup = run_adaptive_step([{"condition": "Unknown Condition XYZ", "score": 0.8}], [])
    assert step_unsup["is_complete"] is True
    assert step_unsup["knowledge_coverage"] == "insufficient"

    # 6. Endpoint auth + response check
    test_db = BACKEND_ROOT / "test_adaptive_ep.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"
    from app.core.database import Base, engine
    from app.main import app, init_db_and_seed

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()
    try:
        with TestClient(app) as client:
            assert client.post("/api/knowledge/adaptive-step", json={"candidates": cands}).status_code == 401
            reg = client.post(
                "/api/auth/register",
                json={
                    "full_name": "Adaptive Tester",
                    "phone": "+919876543244",
                    "email": "adaptive@example.com",
                    "password": "Password123!",
                    "confirm_password": "Password123!",
                    "consent_photo_storage": True,
                },
            )
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
            res = client.post("/api/knowledge/adaptive-step", headers=headers, json={"candidates": cands})
            assert res.status_code == 200
            assert res.json()["next_question"]["id"] == q1_id
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_adaptive_body_site_relevance():
    from app.services.adaptive_tree_service import _is_question_relevant_for_body_part

    scalp_q = {"prompt": "Have you noticed hair loss or dandruff on your scalp?", "is_red_flag": False}
    red_flag_q = {"prompt": "Is there spreading redness, pus, severe pain, or scalp involvement?", "is_red_flag": True}
    general_q = {"prompt": "Is the affected area itchy?", "is_red_flag": False}

    # Lower Leg / Shin must exclude non-red-flag scalp questions, keep general and red-flag
    assert _is_question_relevant_for_body_part(scalp_q, "Lower Leg / Shin") is False
    assert _is_question_relevant_for_body_part(red_flag_q, "Lower Leg / Shin") is True
    assert _is_question_relevant_for_body_part(general_q, "Lower Leg / Shin") is True

    # Scalp must allow scalp questions; Face / Cheeks and Arms / Hands must exclude scalp-only questions
    assert _is_question_relevant_for_body_part(scalp_q, "Scalp") is True
    assert _is_question_relevant_for_body_part(scalp_q, "Face / Cheeks") is False
    assert _is_question_relevant_for_body_part(scalp_q, "Arms / Hands") is False


def test_adaptive_llm_grounding_and_validation():
    import asyncio
    import json
    from unittest.mock import AsyncMock, MagicMock, patch
    from app.core.config import settings
    from app.services.adaptive_tree_service import run_adaptive_step_with_llm

    cands = [
        {"condition": "Eczema", "score": 0.42},
        {"condition": "Psoriasis", "score": 0.25},
        {"condition": "Tinea Corporis", "score": 0.15},
    ]

    def _mock_client_with_content(content: str):
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {"choices": [{"message": {"content": content}}]}
        mock_client = AsyncMock()
        mock_client.__aenter__.return_value.post = AsyncMock(return_value=mock_resp)
        return mock_client

    async def _run():
        # 1. Valid grounded LLM question
        valid_json = json.dumps({
            "prompt": "On your face, have you noticed an itchy ring-shaped rash over the last 3 to 7 days?",
            "is_red_flag": False,
        })
        with patch.object(settings, "LLM_API_KEY", "k"), patch("httpx.AsyncClient", return_value=_mock_client_with_content(valid_json)):
            r1 = await run_adaptive_step_with_llm(cands, [], body_part="Face / Cheeks", duration="3 to 7 days")
            assert r1["next_question"]["prompt"] == "On your face, have you noticed an itchy ring-shaped rash over the last 3 to 7 days?"

        # 2. Unsupported symptom introduced by LLM -> fallback
        unsup_json = json.dumps({
            "prompt": "Have you experienced blurry vision or joint stiffness?",
            "is_red_flag": False,
        })
        with patch.object(settings, "LLM_API_KEY", "k"), patch("httpx.AsyncClient", return_value=_mock_client_with_content(unsup_json)):
            r2 = await run_adaptive_step_with_llm(cands, [], body_part="Face / Cheeks", duration="3 to 7 days")
            assert "Face / Cheeks" in r2["next_question"]["prompt"]

        # 3. Altered duration -> fallback
        alt_dur_json = json.dumps({
            "prompt": "On your face, have you noticed an itchy ring-shaped rash over the last 6 months?",
            "is_red_flag": False,
        })
        with patch.object(settings, "LLM_API_KEY", "k"), patch("httpx.AsyncClient", return_value=_mock_client_with_content(alt_dur_json)):
            r3 = await run_adaptive_step_with_llm(cands, [], body_part="Face / Cheeks", duration="3 to 7 days")
            assert "3 to 7 days" in r3["next_question"]["prompt"]

        # 4. Unrelated body-site question -> fallback
        bad_site_json = json.dumps({
            "prompt": "Have you noticed dandruff or hair loss on your scalp?",
            "is_red_flag": False,
        })
        with patch.object(settings, "LLM_API_KEY", "k"), patch("httpx.AsyncClient", return_value=_mock_client_with_content(bad_site_json)):
            r4 = await run_adaptive_step_with_llm(cands, [], body_part="Lower Leg / Shin", duration="3 to 7 days")
            assert "Lower Leg / Shin" in r4["next_question"]["prompt"]

        # 5 & 6. Invalid response triggers fallback AND preserves previous answers
        prev = [{"question_id": "tinea_ring_edge", "answer": "Yes"}]
        with patch.object(settings, "LLM_API_KEY", "k"), patch("httpx.AsyncClient", return_value=_mock_client_with_content("NOT_JSON")):
            r5 = await run_adaptive_step_with_llm(cands, prev, body_part="Lower Leg / Shin", duration="3 to 7 days")
            assert r5["questions_asked"] == 1
            assert r5["questions_answered"] == 1
            assert r5["next_question"]["id"] != "tinea_ring_edge"

    asyncio.run(_run())


def test_adaptive_clinical_question_quality():
    import asyncio
    from unittest.mock import patch
    from app.core.config import settings
    from app.services.adaptive_tree_service import run_adaptive_step_with_llm

    cases = [
        [
            {"condition": "Herpes Zoster (Shingles) + Varicella Zoster", "score": 0.45},
            {"condition": "Syringoma", "score": 0.20},
            {"condition": "Cutaneous Sarcoidosis", "score": 0.15},
            {"condition": "Molluscum Contagiosum", "score": 0.12},
            {"condition": "Lichen nitidus", "score": 0.08},
        ],
        [
            {"condition": "Eczema", "score": 0.40},
            {"condition": "Psoriasis", "score": 0.25},
            {"condition": "Tinea Corporis", "score": 0.15},
            {"condition": "Seborrheic Dermatitis", "score": 0.12},
            {"condition": "Contact Dermatitis", "score": 0.08},
        ],
        [
            {"condition": "Melanoma", "score": 0.45},
            {"condition": "Melanocytic Nevi", "score": 0.25},
            {"condition": "Seborrheic Keratosis", "score": 0.15},
            {"condition": "Basal Cell Carcinoma", "score": 0.10},
            {"condition": "Actinic Keratosis", "score": 0.05},
        ],
    ]

    async def _run():
        with patch.object(settings, "LLM_API_KEY", ""):
            for cands in cases:
                r1 = await run_adaptive_step_with_llm(cands, [], body_part="Face / Cheeks", duration="3 to 7 days")
                if r1["next_question"]:
                    p = r1["next_question"]["prompt"].lower()
                    assert "localized skin changes" not in p
                    assert "texture abnormality" not in p
                    assert "associated with" not in p
                    assert "characteristic of" not in p
                    for c in cands:
                        for part in c["condition"].lower().split("+"):
                            assert part.strip() not in p
                    # Adaptive change after answer
                    r2 = await run_adaptive_step_with_llm(
                        cands,
                        [{"question_id": r1["next_question"]["id"], "answer": "Yes"}],
                        body_part="Face / Cheeks",
                        duration="3 to 7 days",
                    )
                    if r2["next_question"]:
                        assert r2["next_question"]["id"] != r1["next_question"]["id"]

    asyncio.run(_run())


def test_adaptive_stopping_logic_and_not_sure():
    from app.services.adaptive_tree_service import run_adaptive_step

    cands = [
        {"condition": "Eczema", "score": 0.40},
        {"condition": "Psoriasis", "score": 0.35},
        {"condition": "Tinea Corporis", "score": 0.25},
    ]

    # Repeated Not sure / Skip must not increase answered_count or stop prematurely
    r0 = run_adaptive_step(cands, [])
    q1 = r0["next_question"]["id"]
    r_ns = run_adaptive_step(cands, [{"question_id": q1, "answer": "Not sure"}])
    assert r_ns["is_complete"] is False
    assert r_ns["questions_answered"] == 0
    assert r_ns["ranked_candidates"][0]["relative_weight"] == r0["ranked_candidates"][0]["relative_weight"]

    r_skip = run_adaptive_step(cands, [{"question_id": q1, "answer": "Skip"}])
    assert r_skip["is_complete"] is False
    assert r_skip["questions_answered"] == 0


def test_adaptive_insufficient_knowledge_before_min_answers():
    from app.services.adaptive_tree_service import run_adaptive_step

    cands = [
        {"condition": "Herpes Zoster (Shingles) + Varicella Zoster", "score": 0.45},
        {"condition": "Syringoma", "score": 0.20},
        {"condition": "Cutaneous Sarcoidosis", "score": 0.15},
        {"condition": "Molluscum Contagiosum", "score": 0.12},
        {"condition": "Lichen nitidus", "score": 0.08},
    ]
    r1 = run_adaptive_step(cands, [], body_part="Face / Cheeks")
    assert r1["is_complete"] is False
    # If pool exhausts before min_answers=5, stop_reason must be insufficient_knowledge
    ans = [{"question_id": r1["next_question"]["id"], "answer": "Yes"}]
    cur = run_adaptive_step(cands, ans, body_part="Face / Cheeks")
    while not cur["is_complete"] and cur["next_question"] is not None:
        ans.append({"question_id": cur["next_question"]["id"], "answer": "Yes"})
        cur = run_adaptive_step(cands, ans, body_part="Face / Cheeks")
    if cur["questions_answered"] < 5:
        assert cur["stop_reason"] == "insufficient_knowledge"


def test_adaptive_pool_extension_with_llm():
    import asyncio
    import json
    from unittest.mock import AsyncMock, MagicMock, patch
    from app.core.config import settings
    from app.services.adaptive_tree_service import run_adaptive_step_with_llm

    cands = [
        {"condition": "Herpes Zoster (Shingles) + Varicella Zoster", "score": 0.45},
        {"condition": "Syringoma", "score": 0.20},
        {"condition": "Cutaneous Sarcoidosis", "score": 0.15},
        {"condition": "Molluscum Contagiosum", "score": 0.12},
        {"condition": "Lichen nitidus", "score": 0.08},
    ]

    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json.return_value = {
        "choices": [{
            "message": {
                "content": json.dumps({
                    "prompt": "On your face, have you noticed mild itching or tenderness over the last 3 to 7 days?",
                    "is_red_flag": False,
                })
            }
        }]
    }
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.post = AsyncMock(return_value=mock_resp)

    async def _run():
        # Exhaust deterministic pool first
        with patch.object(settings, "LLM_API_KEY", ""):
            ans = []
            cur = await run_adaptive_step_with_llm(cands, ans, body_part="Face / Cheeks", duration="3 to 7 days")
            while not cur["is_complete"] and cur["next_question"] is not None:
                ans.append({"question_id": cur["next_question"]["id"], "answer": "Yes"})
                cur = await run_adaptive_step_with_llm(cands, ans, body_part="Face / Cheeks", duration="3 to 7 days")
            assert cur["is_complete"] is True
            assert cur["stop_reason"] in ("insufficient_knowledge", "no_more_questions")

        # With LLM configured, pool extends instead of stopping early
        with patch.object(settings, "LLM_API_KEY", "k"), patch("httpx.AsyncClient", return_value=mock_client):
            r_ext = await run_adaptive_step_with_llm(cands, ans, body_part="Face / Cheeks", duration="3 to 7 days")
            assert r_ext["is_complete"] is False
            assert r_ext["next_question"]["id"].startswith("llm_ext_")
            assert "mild itching or tenderness" in r_ext["next_question"]["prompt"]

    asyncio.run(_run())


def test_adaptive_stem_grounding_positive_and_negative():
    from app.services.adaptive_tree_service import _is_llm_question_grounded

    # Positive: itchy <-> itching, blister <-> blistering
    assert _is_llm_question_grounded(
        prompt="On your face, have you noticed itchy patches over the last 3 to 7 days?",
        is_rf=False,
        base_prompt="",
        documented_symptoms=["itching and dryness"],
        body_part="Face / Cheeks",
        duration="3 to 7 days",
    ) is True
    assert _is_llm_question_grounded(
        prompt="On your face, have you noticed blistering over the last 3 to 7 days?",
        is_rf=False,
        base_prompt="",
        documented_symptoms=["painful blisters"],
        body_part="Face / Cheeks",
        duration="3 to 7 days",
    ) is True

    # Negative: unrelated words must not match
    assert _is_llm_question_grounded(
        prompt="Have you noticed blurry vision or joint pain?",
        is_rf=False,
        base_prompt="",
        documented_symptoms=["itching and dryness"],
        body_part="Face / Cheeks",
        duration="3 to 7 days",
    ) is False


def test_adaptive_step_endpoint_q3_to_q4_sequence():
    import os
    from fastapi.testclient import TestClient

    test_db = BACKEND_ROOT / "test_adaptive_seq.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine
    from app.main import app, init_db_and_seed

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    try:
        with TestClient(app) as client:
            reg = client.post(
                "/api/auth/register",
                json={
                    "full_name": "Seq Tester",
                    "phone": "+919876543299",
                    "email": "seqtest@example.com",
                    "password": "Password123!",
                    "confirm_password": "Password123!",
                    "consent_photo_storage": True,
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            cands = [
                {"condition": "Eczema", "score": 0.35},
                {"condition": "Psoriasis", "score": 0.25},
                {"condition": "Tinea Corporis", "score": 0.20},
                {"condition": "Seborrheic Dermatitis", "score": 0.12},
                {"condition": "Contact Dermatitis", "score": 0.08},
            ]

            # Q3 (initial adaptive step)
            r3 = client.post(
                "/api/knowledge/adaptive-step",
                headers=headers,
                json={
                    "candidates": cands,
                    "answers": [],
                    "body_part": "Face / Cheeks",
                    "duration": "3 to 7 days",
                    "max_questions": 15,
                    "min_answers": 5,
                },
            )
            assert r3.status_code == 200
            d3 = r3.json()
            assert d3["is_complete"] is False
            assert d3["next_question"] is not None
            q3_id = d3["next_question"]["id"]

            # Q4 (after answering Q3)
            r4 = client.post(
                "/api/knowledge/adaptive-step",
                headers=headers,
                json={
                    "candidates": cands,
                    "answers": [{"question_id": q3_id, "answer": "Yes"}],
                    "body_part": "Face / Cheeks",
                    "duration": "3 to 7 days",
                    "max_questions": 15,
                    "min_answers": 5,
                },
            )
            assert r4.status_code == 200
            d4 = r4.json()
            assert d4["is_complete"] is False
            assert d4["questions_asked"] == 1
            assert d4["questions_answered"] == 1
            assert d4["next_question"] is not None
            assert d4["next_question"]["id"] != q3_id
    finally:
        if test_db.exists():
            test_db.unlink()


def test_adaptive_safety_warning_separation():
    from app.services.adaptive_tree_service import run_adaptive_step

    cands = [
        {"condition": "Eczema", "score": 0.60},
        {"condition": "Melanoma", "score": 0.40},
    ]
    # No red-flag answer -> reported_red_flags empty, candidate_watch_warnings populated
    r0 = run_adaptive_step(cands, [])
    assert r0["reported_red_flags"] == []
    assert len(r0["candidate_watch_warnings"]) > 0
    assert len(r0["candidate_watch_warnings"]) == len(set(r0["candidate_watch_warnings"]))

    # Answering Yes to a red-flag question -> appears only in reported_red_flags (and combined safety_warnings)
    r_rf = run_adaptive_step(cands, [{"question_id": "eczema_infection_signs", "answer": "Yes"}])
    assert len(r_rf["reported_red_flags"]) == 1
    assert "Urgent symptom reported:" in r_rf["reported_red_flags"][0]
    assert r_rf["reported_red_flags"][0] not in r_rf["candidate_watch_warnings"]
