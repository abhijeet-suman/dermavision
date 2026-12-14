from pathlib import Path
import sys

from PIL import Image, UnidentifiedImageError
import pytest
import torch
import torch.nn as nn

BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.services.wound_seg_service import WoundSegmentationService  # noqa: E402


class _MockSegModel(nn.Module):
    """Deterministic 9-class mock returning Granulation (1) in center quadrant."""

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        b, _, h, w = x.shape
        logits = torch.zeros((b, 9, h, w), dtype=torch.float32)
        logits[:, 0, :, :] = 2.0  # Background
        logits[:, 1, h // 4 : (3 * h) // 4, w // 4 : (3 * w) // 4] = 5.0  # Granulation
        return logits


class _FailingSegModel(nn.Module):
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        raise RuntimeError("Simulated inference failure")


def _make_loaded_service(model: nn.Module) -> WoundSegmentationService:
    svc = WoundSegmentationService.__new__(WoundSegmentationService)
    svc._loaded = True
    svc._load_error = None
    svc._device = torch.device("cpu")
    svc._model = model
    from torchvision import transforms

    svc._transform = transforms.Compose([
        transforms.Resize((512, 512)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    return svc


def test_valid_rgb_inference_overlay_and_area(tmp_path: Path):
    svc = _make_loaded_service(_MockSegModel())
    img_path = tmp_path / "wound.jpg"
    overlay_path = tmp_path / "overlay.png"
    Image.new("RGB", (320, 240), (180, 120, 110)).save(img_path, format="JPEG")

    # Uncalibrated: area_cm2 must be None, is_calibrated False
    res = svc.segment_and_measure(img_path, overlay_path, pixels_per_cm=None)
    assert res["segmentation_model_status"] == "segmented"
    assert res["is_calibrated"] is False
    assert res["area_cm2"] is None
    assert res["area_pixels"] > 0
    assert res["mask_coverage_pct"] > 0

    # Overlay is valid PNG matching original dimensions (320x240)
    assert overlay_path.is_file()
    with Image.open(overlay_path) as ov:
        assert ov.format == "PNG"
        assert ov.size == (320, 240)

    # Tissue breakdown structure
    tb = res["tissue_breakdown"]
    assert isinstance(tb, list) and len(tb) == 1
    assert tb[0]["class_id"] == 1
    assert tb[0]["name"] == "Granulation"
    assert tb[0]["hex"] == "#FF0000"
    assert tb[0]["pixels"] == res["area_pixels"]

    # Calibrated: area_cm2 computed from pixels_per_cm
    res_cal = svc.segment_and_measure(img_path, overlay_path, pixels_per_cm=20.0)
    assert res_cal["is_calibrated"] is True
    assert res_cal["area_cm2"] == round(res_cal["area_pixels"] / (20.0 ** 2), 2)


def test_missing_model_weights_returns_unavailable(tmp_path: Path):
    svc = WoundSegmentationService.__new__(WoundSegmentationService)
    svc._loaded = False
    svc._load_error = "MODEL_2_WEIGHTS_PATH not found"
    svc._model = None

    img_path = tmp_path / "wound.jpg"
    overlay_path = tmp_path / "overlay.png"
    Image.new("RGB", (100, 100), (180, 120, 110)).save(img_path, format="JPEG")

    res = svc.segment_and_measure(img_path, overlay_path)
    assert res["segmentation_model_status"] == "model_unavailable"
    assert res["overlay_path"] is None
    assert res["area_cm2"] is None
    assert res["area_pixels"] is None
    assert res["tissue_breakdown"] == []
    assert not overlay_path.exists()


def test_invalid_and_corrupted_image_inputs(tmp_path: Path):
    svc = _make_loaded_service(_MockSegModel())
    overlay_path = tmp_path / "overlay.png"

    # Non-existent file
    with pytest.raises(FileNotFoundError):
        svc.segment_and_measure(tmp_path / "missing.jpg", overlay_path)

    # Corrupted image bytes
    corrupt_path = tmp_path / "corrupt.jpg"
    corrupt_path.write_bytes(b"not-a-valid-image")
    with pytest.raises(UnidentifiedImageError):
        svc.segment_and_measure(corrupt_path, overlay_path)


def test_inference_failure_raises_runtime_error(tmp_path: Path):
    svc = _make_loaded_service(_FailingSegModel())
    img_path = tmp_path / "wound.jpg"
    overlay_path = tmp_path / "overlay.png"
    Image.new("RGB", (128, 128), (180, 120, 110)).save(img_path, format="JPEG")

    with pytest.raises(RuntimeError, match="Simulated inference failure"):
        svc.segment_and_measure(img_path, overlay_path)
    assert not overlay_path.exists()


def test_wound_endpoint_graceful_segmentation_failure_and_invalid_image():
    import io
    import os
    from unittest.mock import patch
    from fastapi.testclient import TestClient

    test_db = BACKEND_ROOT / "test_wound_graceful.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine
    from app.main import app, init_db_and_seed

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    buf = io.BytesIO()
    Image.new("RGB", (200, 200), (180, 120, 110)).save(buf, format="JPEG")
    valid_img = buf.getvalue()

    try:
        with TestClient(app) as client:
            reg = client.post(
                "/api/auth/register",
                json={
                    "full_name": "Wound Tester",
                    "phone": "+919876543277",
                    "email": "wound_graceful@example.com",
                    "password": "Password123!",
                    "confirm_password": "Password123!",
                    "consent_photo_storage": True,
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # 1. Unexpected inference failure still saves wound entry & original image
            with patch(
                "app.routers.wounds.wound_seg_service.segment_and_measure",
                side_effect=RuntimeError("Unexpected CUDA/CPU error"),
            ):
                res = client.post(
                    "/api/wounds",
                    headers=headers,
                    files={"file": ("wound.jpg", valid_img, "image/jpeg")},
                    data={
                        "title": "Leg Wound",
                        "wound_type": "Abrasions",
                        "body_location": "Leg",
                        "captured_date": "2026-12-13",
                    },
                )
            assert res.status_code == 201
            data = res.json()
            assert len(data["images"]) == 1
            img_rec = data["images"][0]
            assert img_rec["overlay_url"] is None
            assert img_rec["measurement"]["segmentation_model_status"] == "segmentation_failed"
            assert img_rec["measurement"]["area_cm2"] is None
            assert img_rec["measurement"]["area_pixels"] is None
            assert img_rec["measurement"]["tissue_breakdown"] == []

            # 2. Invalid image upload is still rejected with 400
            bad_res = client.post(
                "/api/wounds",
                headers=headers,
                files={"file": ("bad.jpg", b"not-an-image", "image/jpeg")},
                data={
                    "title": "Bad Wound",
                    "wound_type": "Abrasions",
                    "body_location": "Arm",
                    "captured_date": "2026-12-13",
                },
            )
            assert bad_res.status_code == 400
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()


def test_individual_wound_entry_deletion():
    import io
    import os
    from fastapi.testclient import TestClient

    test_db = BACKEND_ROOT / "test_wound_entry_delete.db"
    if test_db.exists():
        test_db.unlink()
    os.environ["DATABASE_URL"] = f"sqlite:///{test_db.as_posix()}"

    from app.core.database import Base, engine, SessionLocal
    from app.main import app, init_db_and_seed
    from app.models.db_models import WoundImage, WoundMeasurement

    Base.metadata.drop_all(bind=engine)
    init_db_and_seed()

    buf = io.BytesIO()
    Image.new("RGB", (200, 200), (180, 120, 110)).save(buf, format="JPEG")
    valid_img = buf.getvalue()

    try:
        with TestClient(app) as client:
            reg_a = client.post(
                "/api/auth/register",
                json={
                    "full_name": "User A",
                    "phone": "+919876543261",
                    "email": "usera_del@example.com",
                    "password": "Password123!",
                    "confirm_password": "Password123!",
                    "consent_photo_storage": True,
                },
            )
            assert reg_a.status_code == 201
            headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}

            reg_b = client.post(
                "/api/auth/register",
                json={
                    "full_name": "User B",
                    "phone": "+919876543262",
                    "email": "userb_del@example.com",
                    "password": "Password123!",
                    "confirm_password": "Password123!",
                    "consent_photo_storage": True,
                },
            )
            assert reg_b.status_code == 201
            headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

            # Create wound 1 with baseline + 2 follow-ups
            w1 = client.post(
                "/api/wounds",
                headers=headers_a,
                files={"file": ("b.jpg", valid_img, "image/jpeg")},
                data={"title": "Wound 1", "wound_type": "Abrasions", "body_location": "Arm", "captured_date": "2026-12-01"},
            )
            assert w1.status_code == 201
            w1_id = w1.json()["id"]

            f1 = client.post(
                f"/api/wounds/{w1_id}/entries",
                headers=headers_a,
                files={"file": ("f1.jpg", valid_img, "image/jpeg")},
                data={"captured_date": "2026-12-02"},
            )
            assert f1.status_code == 200
            f2 = client.post(
                f"/api/wounds/{w1_id}/entries",
                headers=headers_a,
                files={"file": ("f2.jpg", valid_img, "image/jpeg")},
                data={"captured_date": "2026-12-03"},
            )
            assert f2.status_code == 200
            imgs = f2.json()["images"]
            assert len(imgs) == 3
            baseline_id, fu1_id, fu2_id = imgs[0]["id"], imgs[1]["id"], imgs[2]["id"]

            # Create wound 2 for cross-wound 404 check
            w2 = client.post(
                "/api/wounds",
                headers=headers_a,
                files={"file": ("w2.jpg", valid_img, "image/jpeg")},
                data={"title": "Wound 2", "wound_type": "Abrasions", "body_location": "Leg", "captured_date": "2026-12-01"},
            )
            assert w2.status_code == 201
            w2_id = w2.json()["id"]

            # Capture file paths before deletion
            with SessionLocal() as db:
                fu1_row = db.query(WoundImage).filter(WoundImage.id == fu1_id).first()
                fu2_row = db.query(WoundImage).filter(WoundImage.id == fu2_id).first()
                fu1_img_path = Path(fu1_row.image_path)
                fu2_img_path = Path(fu2_row.image_path)
                assert fu1_img_path.is_file()
                assert fu2_img_path.is_file()

            # Cross-user, cross-wound, and nonexistent 404 checks
            assert client.delete(f"/api/wounds/{w1_id}/entries/{fu1_id}", headers=headers_b).status_code == 404
            assert client.delete(f"/api/wounds/{w2_id}/entries/{fu1_id}", headers=headers_a).status_code == 404
            assert client.delete(f"/api/wounds/{w1_id}/entries/999999", headers=headers_a).status_code == 404
            assert client.delete(f"/api/wounds/999999/entries/{fu1_id}", headers=headers_a).status_code == 404

            # 1. Delete follow-up 1 -> removes only fu1, measurement, and its file; sibling fu2 intact
            del_fu1 = client.delete(f"/api/wounds/{w1_id}/entries/{fu1_id}", headers=headers_a)
            assert del_fu1.status_code == 200
            assert [i["id"] for i in del_fu1.json()["images"]] == [baseline_id, fu2_id]
            assert not fu1_img_path.exists()
            assert fu2_img_path.is_file()
            with SessionLocal() as db:
                assert db.query(WoundMeasurement).filter(WoundMeasurement.wound_image_id == fu1_id).first() is None

            # 2. Delete baseline -> preserves remaining follow-up (fu2)
            del_base = client.delete(f"/api/wounds/{w1_id}/entries/{baseline_id}", headers=headers_a)
            assert del_base.status_code == 200
            assert [i["id"] for i in del_base.json()["images"]] == [fu2_id]

            # 3. Whole-wound deletion still works
            assert client.delete(f"/api/wounds/{w1_id}", headers=headers_a).status_code == 200
            assert not fu2_img_path.exists()
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
        if test_db.exists():
            test_db.unlink()
