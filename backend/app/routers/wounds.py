import json
import logging
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from sqlalchemy.orm import Session

from ..core.config import WOUND_UPLOADS_DIR
from ..core.database import get_db
from ..core.security import get_current_user
from ..models.db_models import User, WoundImage, WoundMeasurement, WoundRecord
from ..schemas.schemas import CoinScaleDetectionOut, WoundImageOut, WoundMeasurementOut, WoundRecordOut
from ..services.wound_seg_service import wound_seg_service

router = APIRouter(prefix="/api/wounds", tags=["Wound Tracking & Segmentation"])
logger = logging.getLogger("dermavision.wounds")


def serialize_wound(w: WoundRecord) -> WoundRecordOut:
    imgs: List[WoundImageOut] = []
    for wi in sorted(w.images, key=lambda x: (x.captured_date, x.id)):
        m = wi.measurement
        meas_out = (
            WoundMeasurementOut(
                area_cm2=m.area_cm2,
                area_pixels=m.area_pixels,
                mask_coverage_pct=m.mask_coverage_pct,
                tissue_breakdown=json.loads(m.tissue_breakdown_json or "[]"),
                is_calibrated=m.is_calibrated,
                calibration_note=m.calibration_note,
                segmentation_model_status=m.segmentation_model_status,
            )
            if m
            else None
        )
        imgs.append(
            WoundImageOut(
                id=wi.id,
                image_url=f"/api/wounds/image/{wi.id}",
                overlay_url=f"/api/wounds/overlay/{wi.id}" if wi.overlay_path else None,
                is_baseline=wi.is_baseline,
                captured_date=wi.captured_date,
                pain_reported=wi.pain_reported,
                redness_reported=wi.redness_reported,
                swelling_reported=wi.swelling_reported,
                discharge_reported=wi.discharge_reported,
                notes=wi.notes,
                measurement=meas_out,
            )
        )
    return WoundRecordOut(
        id=w.id,
        wound_uid=w.wound_uid,
        title=w.title,
        wound_type=w.wound_type,
        body_location=w.body_location,
        status=w.status,
        created_at=w.created_at,
        updated_at=w.updated_at,
        images=imgs,
    )


async def _save_wound_entry(
    db: Session,
    user: User,
    wound: WoundRecord,
    file: UploadFile,
    is_baseline: bool,
    captured_date: str,
    pain_reported: bool,
    redness_reported: bool,
    swelling_reported: bool,
    discharge_reported: bool,
    notes: Optional[str],
    pixels_per_cm: Optional[float],
) -> None:
    if not user.consent_photo_storage:
        raise HTTPException(status_code=403, detail="Photo storage consent is required.")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Wound image file is empty.")

    user_dir = WOUND_UPLOADS_DIR / str(user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    uid = uuid.uuid4().hex[:10]
    ext = Path(file.filename or "wound.jpg").suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        ext = ".jpg"

    img_path = user_dir / f"wound_{wound.id}_{uid}{ext}"
    img_path.write_bytes(content)

    try:
        with Image.open(img_path) as im:
            im.verify()
    except Exception:
        img_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Invalid wound image file.")

    overlay_path = user_dir / f"wound_{wound.id}_{uid}_overlay.png"
    try:
        seg = wound_seg_service.segment_and_measure(img_path, overlay_path, pixels_per_cm)
    except (RuntimeError, ValueError, OSError, UnidentifiedImageError):
        logger.exception("Wound segmentation failed")
        overlay_path.unlink(missing_ok=True)
        seg = {
            "overlay_path": None,
            "area_cm2": None,
            "area_pixels": None,
            "mask_coverage_pct": None,
            "tissue_breakdown": [],
            "is_calibrated": False,
            "calibration_note": (
                "Wound segmentation failed; original photograph saved safely without simulated overlay."
            ),
            "segmentation_model_status": "segmentation_failed",
        }

    wi = WoundImage(
        wound_id=wound.id,
        user_id=user.id,
        image_path=str(img_path),
        overlay_path=seg["overlay_path"],  # type: ignore[arg-type]
        is_baseline=is_baseline,
        captured_date=captured_date,
        pain_reported=pain_reported,
        redness_reported=redness_reported,
        swelling_reported=swelling_reported,
        discharge_reported=discharge_reported,
        notes=notes,
    )
    db.add(wi)
    db.flush()

    meas = WoundMeasurement(
        wound_image_id=wi.id,
        wound_id=wound.id,
        area_cm2=seg["area_cm2"],  # type: ignore[arg-type]
        area_pixels=seg["area_pixels"],  # type: ignore[arg-type]
        mask_coverage_pct=seg["mask_coverage_pct"],  # type: ignore[arg-type]
        tissue_breakdown_json=json.dumps(seg.get("tissue_breakdown", [])),
        is_calibrated=bool(seg["is_calibrated"]),
        calibration_note=str(seg["calibration_note"]),
        segmentation_model_status=str(seg["segmentation_model_status"]),
    )
    db.add(meas)


@router.get("", response_model=List[WoundRecordOut])
def list_wounds(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(WoundRecord)
        .filter(WoundRecord.user_id == current_user.id)
        .order_by(WoundRecord.updated_at.desc())
        .all()
    )
    return [serialize_wound(w) for w in rows]


@router.post("", response_model=WoundRecordOut, status_code=status.HTTP_201_CREATED)
async def create_wound(
    title: str = Form(...),
    wound_type: str = Form(...),
    body_location: str = Form(...),
    captured_date: str = Form(...),
    pain_reported: bool = Form(False),
    redness_reported: bool = Form(False),
    swelling_reported: bool = Form(False),
    discharge_reported: bool = Form(False),
    notes: Optional[str] = Form(None),
    pixels_per_cm: Optional[float] = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wound = WoundRecord(
        wound_uid=f"WND-{uuid.uuid4().hex[:8].upper()}",
        user_id=current_user.id,
        title=title.strip(),
        wound_type=wound_type.strip(),
        body_location=body_location.strip(),
        status="Active Monitoring",
    )
    db.add(wound)
    db.flush()

    await _save_wound_entry(
        db=db,
        user=current_user,
        wound=wound,
        file=file,
        is_baseline=True,
        captured_date=captured_date,
        pain_reported=pain_reported,
        redness_reported=redness_reported,
        swelling_reported=swelling_reported,
        discharge_reported=discharge_reported,
        notes=notes,
        pixels_per_cm=pixels_per_cm,
    )
    db.commit()
    db.refresh(wound)
    return serialize_wound(wound)


@router.post("/{wound_id}/entries", response_model=WoundRecordOut)
async def add_wound_entry(
    wound_id: int,
    captured_date: str = Form(...),
    pain_reported: bool = Form(False),
    redness_reported: bool = Form(False),
    swelling_reported: bool = Form(False),
    discharge_reported: bool = Form(False),
    notes: Optional[str] = Form(None),
    status_update: Optional[str] = Form(None),
    pixels_per_cm: Optional[float] = Form(None),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wound = (
        db.query(WoundRecord)
        .filter(WoundRecord.id == wound_id, WoundRecord.user_id == current_user.id)
        .first()
    )
    if not wound:
        raise HTTPException(status_code=404, detail="Wound record not found.")

    if status_update:
        wound.status = status_update

    await _save_wound_entry(
        db=db,
        user=current_user,
        wound=wound,
        file=file,
        is_baseline=False,
        captured_date=captured_date,
        pain_reported=pain_reported,
        redness_reported=redness_reported,
        swelling_reported=swelling_reported,
        discharge_reported=discharge_reported,
        notes=notes,
        pixels_per_cm=pixels_per_cm,
    )
    db.commit()
    db.refresh(wound)
    return serialize_wound(wound)


@router.post("/detect-scale", response_model=CoinScaleDetectionOut)
async def detect_coin_scale(
    coin_type: str = Form("INR_10"),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Wound image file is empty.")
    try:
        result = wound_seg_service.detect_coin_scale(content, coin_type=coin_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid wound image file.")
    return CoinScaleDetectionOut(**result)


@router.delete("/{wound_id}")
def delete_wound(
    wound_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wound = (
        db.query(WoundRecord)
        .filter(WoundRecord.id == wound_id, WoundRecord.user_id == current_user.id)
        .first()
    )
    if not wound:
        raise HTTPException(status_code=404, detail="Wound record not found.")
    for wi in wound.images:
        Path(wi.image_path).unlink(missing_ok=True)
        if wi.overlay_path:
            Path(wi.overlay_path).unlink(missing_ok=True)
    db.delete(wound)
    db.commit()
    return {"message": "Wound record and images deleted."}


@router.delete("/{wound_id}/entries/{wound_image_id}", response_model=WoundRecordOut)
def delete_wound_entry(
    wound_id: int,
    wound_image_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wound = (
        db.query(WoundRecord)
        .filter(WoundRecord.id == wound_id, WoundRecord.user_id == current_user.id)
        .first()
    )
    if not wound:
        raise HTTPException(status_code=404, detail="Wound record not found.")

    wi = (
        db.query(WoundImage)
        .filter(
            WoundImage.id == wound_image_id,
            WoundImage.wound_id == wound.id,
            WoundImage.user_id == current_user.id,
        )
        .first()
    )
    if not wi:
        raise HTTPException(status_code=404, detail="Wound photograph not found.")

    img_path = Path(wi.image_path)
    overlay_path = Path(wi.overlay_path) if wi.overlay_path else None

    db.delete(wi)
    db.commit()

    img_path.unlink(missing_ok=True)
    if overlay_path is not None:
        overlay_path.unlink(missing_ok=True)

    db.refresh(wound)
    return serialize_wound(wound)


@router.get("/image/{wound_image_id}")
def get_wound_image(
    wound_image_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wi = (
        db.query(WoundImage)
        .filter(WoundImage.id == wound_image_id, WoundImage.user_id == current_user.id)
        .first()
    )
    if not wi or not Path(wi.image_path).is_file():
        raise HTTPException(status_code=404, detail="Wound image not found.")
    return FileResponse(wi.image_path)


@router.get("/overlay/{wound_image_id}")
def get_wound_overlay(
    wound_image_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wi = (
        db.query(WoundImage)
        .filter(WoundImage.id == wound_image_id, WoundImage.user_id == current_user.id)
        .first()
    )
    if not wi or not wi.overlay_path or not Path(wi.overlay_path).is_file():
        raise HTTPException(status_code=404, detail="Segmentation overlay not available.")
    return FileResponse(wi.overlay_path, media_type="image/png")
