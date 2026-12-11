import io
import os
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient
from PIL import Image

# Ensure backend root is on sys.path and use an isolated test sqlite DB
BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

TEST_DB = BACKEND_ROOT / "test_dermavision.db"
if TEST_DB.exists():
    TEST_DB.unlink()

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["ENVIRONMENT"] = "development"

from app.core.database import Base, engine, SessionLocal  # noqa: E402
from app.main import app, init_db_and_seed  # noqa: E402
from app.models.db_models import User  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


def make_test_image_bytes(width=256, height=256, color=(180, 120, 110)) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (width, height), color)
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_full_user_journey_and_isolation(client: TestClient):
    # 1. Registration rejects missing consent
    bad_reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Nair",
            "phone": "+919876543210",
            "email": "priya@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "consent_photo_storage": False,
        },
    )
    assert bad_reg.status_code == 422

    # 2. Valid registration succeeds
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Nair",
            "phone": "+919876543210",
            "email": "priya@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "consent_photo_storage": True,
        },
    )
    assert reg.status_code == 201
    data_a = reg.json()
    token_a = data_a["access_token"]
    assert data_a["user"]["profile"]["onboarding_completed"] is False
    assert data_a["user"]["profile"]["first_assessment_completed"] is False

    # Verify password is NOT stored in plaintext
    db = SessionLocal()
    u = db.query(User).filter(User.email == "priya@example.com").first()
    assert u is not None
    assert u.password_hash != "Password123!"
    assert u.password_hash.startswith("$2")
    db.close()

    # 3. Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Priya Clone",
            "phone": "+919876543211",
            "email": "priya@example.com",
            "password": "Password123!",
            "confirm_password": "Password123!",
            "consent_photo_storage": True,
        },
    )
    assert dup.status_code == 409

    # 4. Complete Profile Onboarding
    headers_a = {"Authorization": f"Bearer {token_a}"}
    prof = client.put(
        "/api/profile/me",
        headers=headers_a,
        json={
            "age": 29,
            "locality": "Indiranagar",
            "city": "Bengaluru",
            "state": "Karnataka",
            "pin_code": "560038",
            "allergies": "Fragrance",
            "skin_notes": "Sensitive skin",
        },
    )
    assert prof.status_code == 200
    assert prof.json()["profile"]["onboarding_completed"] is True
    assert prof.json()["profile"]["pin_code"] == "560038"

    # 5. First-Time Skin Assessment with Image Upload
    img_bytes = make_test_image_bytes()
    assess = client.post(
        "/api/assessments",
        headers=headers_a,
        data={
            "concern_category": "Acne or pimples",
            "body_part": "Face / Cheeks",
            "duration": "1 to 4 weeks",
            "is_first_assessment": "true",
            "itching": "No",
            "pain": "Yes",
            "redness_swelling": "Yes",
            "discharge": "No",
        },
        files={"file": ("cheek.jpg", img_bytes, "image/jpeg")},
    )
    assert assess.status_code == 201
    assess_data = assess.json()
    assert assess_data["is_first_assessment"] is True
    assert assess_data["image_id"] is not None
    # When weights are loaded, real inference runs (returning 'ready' or 'inconclusive' on synthetic image);
    # when weights are absent, it returns 'model_unavailable'.
    assert assess_data["analysis_result"]["model_status"] in ("ready", "inconclusive", "model_unavailable")
    if assess_data["analysis_result"]["model_status"] == "ready":
        assert assess_data["analysis_result"]["predicted_condition"] is not None
    else:
        assert assess_data["analysis_result"]["predicted_condition"] is None

    # Profile should now mark first_assessment_completed = True
    me_after = client.get("/api/profile/me", headers=headers_a)
    assert me_after.json()["profile"]["first_assessment_completed"] is True

    # Assessment without photo also works cleanly
    assess_no_img = client.post(
        "/api/assessments",
        headers=headers_a,
        data={
            "concern_category": "Skin spots or pigmentation",
            "body_part": "Forearm",
            "duration": "1 to 6 months",
            "is_first_assessment": "false",
        },
    )
    assert assess_no_img.status_code == 201
    assert assess_no_img.json()["analysis_result"]["model_status"] == "no_image"

    # 6. Private image accessible to owner
    img_res = client.get(assess_data["image_url"], headers=headers_a)
    assert img_res.status_code == 200

    # 7. Knowledge endpoint checks cancer safety rule
    mel_info = client.get("/api/knowledge/condition", params={"name": "Melanoma"})
    assert mel_info.status_code == 200
    assert mel_info.json()["is_cancer_or_precancerous"] is True
    assert mel_info.json()["remedies"][0]["is_appropriate"] is False

    # 8. Wound Tracking create + follow-up entry
    w_create = client.post(
        "/api/wounds",
        headers=headers_a,
        data={
            "title": "Left Forearm Scrape",
            "wound_type": "Abrasions",
            "body_location": "Left Forearm (Front)",
            "captured_date": "2026-12-01",
            "pain_reported": "true",
            "notes": "Baseline entry",
        },
        files={"file": ("wound1.jpg", img_bytes, "image/jpeg")},
    )
    assert w_create.status_code == 201
    wound_id = w_create.json()["id"]
    assert len(w_create.json()["images"]) == 1
    assert w_create.json()["images"][0]["is_baseline"] is True

    w_fu = client.post(
        f"/api/wounds/{wound_id}/entries",
        headers=headers_a,
        data={
            "captured_date": "2026-12-05",
            "notes": "Follow-up entry",
        },
        files={"file": ("wound2.jpg", img_bytes, "image/jpeg")},
    )
    assert w_fu.status_code == 200
    assert len(w_fu.json()["images"]) == 2

    # 9. PDF Report Generation & Binary Download
    rep = client.post(
        "/api/reports/generate",
        headers=headers_a,
        json={"assessment_id": assess_data["id"], "wound_id": wound_id},
    )
    assert rep.status_code == 201
    pdf_dl = client.get(rep.json()["download_url"], headers=headers_a)
    assert pdf_dl.status_code == 200
    assert pdf_dl.content[:4] == b"%PDF"

    # 10. Cross-user access control test (User B cannot access User A data)
    reg_b = client.post(
        "/api/auth/register",
        json={
            "full_name": "Rohan Mehta",
            "phone": "+919111222333",
            "email": "rohan@example.com",
            "password": "Password456!",
            "confirm_password": "Password456!",
            "consent_photo_storage": True,
        },
    )
    assert reg_b.status_code == 201
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

    assert client.get(f"/api/assessments/{assess_data['id']}", headers=headers_b).status_code == 404
    assert client.get(assess_data["image_url"], headers=headers_b).status_code == 404
    assert client.get(rep.json()["download_url"], headers=headers_b).status_code == 404
    assert client.delete(f"/api/wounds/{wound_id}", headers=headers_b).status_code == 404

    # 11. Password Recovery & Logout invalidation
    forgot = client.post("/api/auth/forgot-password", json={"email": "priya@example.com"})
    assert forgot.status_code == 200
    reset_tok = forgot.json()["dev_reset_token"]
    reset = client.post(
        "/api/auth/reset-password",
        json={"email": "priya@example.com", "token": reset_tok, "new_password": "NewPassword999!"},
    )
    assert reset.status_code == 200
    # Old token should now be rejected because token_version incremented
    assert client.get("/api/profile/me", headers=headers_a).status_code == 401
    # New login works
    relogin = client.post(
        "/api/auth/login", json={"email": "priya@example.com", "password": "NewPassword999!"}
    )
    assert relogin.status_code == 200
