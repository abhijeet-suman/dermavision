import hashlib
import json
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from PIL import Image
from sqlalchemy.orm import Session

from ..core.config import UPLOADS_DIR
from ..core.database import get_db
from ..core.security import get_current_user
from ..models.db_models import (
    AnalysisResult,
    PdfReport,
    SkinAssessment,
    SymptomRecord,
    UploadedImage,
    User,
    UserFeedback,
    UserProfile,
    WoundRecord,
)
from ..schemas.schemas import (
    AnalysisResultOut,
    AssessmentOut,
    FeedbackCreateRequest,
    ImageSymptomAlignmentOut,
    PredictionAlternative,
    SymptomOut,
)
from ..services.alignment_service import compute_image_symptom_alignment
from ..services.skin_classifier_service import skin_classifier_service

router = APIRouter(prefix="/api", tags=["Skin Assessments & Model Inference"])

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_IMAGE_BYTES = 15 * 1024 * 1024


def serialize_assessment(a: SkinAssessment) -> AssessmentOut:
    img = a.images[0] if a.images else None
    sr = a.symptom_record
    ar = a.analysis_result

    sym_out = None
    if sr:
        try:
            cond_ans = json.loads(sr.conditional_answers_json or "{}")
        except Exception:
            cond_ans = {}
        sym_out = SymptomOut(
            itching=sr.itching,
            pain=sr.pain,
            redness_swelling=sr.redness_swelling,
            discharge=sr.discharge,
            dry_scaly=sr.dry_scaly,
            blisters=sr.blisters,
            size_increase=sr.size_increase,
            colour_change=sr.colour_change,
            recurrent=sr.recurrent,
            triggers=sr.triggers,
            other_symptoms=sr.other_symptoms,
            conditional_answers=cond_ans,
        )

    ar_out = None
    if ar:
        try:
            alts_raw = json.loads(ar.alternative_predictions_json or "[]")
            alts = [PredictionAlternative(**item) for item in alts_raw]
        except Exception:
            alts = []
        ar_out = AnalysisResultOut(
            id=ar.id,
            model_name=ar.model_name,
            model_status=ar.model_status,
            predicted_category=ar.predicted_category,
            predicted_condition=ar.predicted_condition,
            confidence_score=ar.confidence_score,
            alternative_predictions=alts,
            limitations_note=ar.limitations_note,
            requires_urgent_care=ar.requires_urgent_care,
        )

    alignment_out = None
    if ar:
        alignment_raw = compute_image_symptom_alignment(
            model_status=ar.model_status,
            predicted_condition=ar.predicted_condition,
            alternative_predictions=[alt.model_dump() for alt in alts],
            requires_urgent_care=ar.requires_urgent_care,
            conditional_answers=sym_out.conditional_answers if sym_out else {},
        )
        alignment_out = ImageSymptomAlignmentOut(**alignment_raw)

    return AssessmentOut(
        id=a.id,
        concern_category=a.concern_category,
        body_part=a.body_part,
        duration=a.duration,
        is_first_assessment=a.is_first_assessment,
        status=a.status,
        image_id=img.id if img else None,
        image_url=f"/api/images/{img.id}" if img else None,
        created_at=a.created_at,
        symptoms=sym_out,
        analysis_result=ar_out,
        alignment=alignment_out,
    )


@router.post("/assessments", response_model=AssessmentOut, status_code=status.HTTP_201_CREATED)
async def create_skin_assessment(
    concern_category: str = Form(...),
    body_part: Optional[str] = Form(None),
    duration: Optional[str] = Form(None),
    is_first_assessment: bool = Form(False),
    itching: Optional[str] = Form(None),
    pain: Optional[str] = Form(None),
    redness_swelling: Optional[str] = Form(None),
    discharge: Optional[str] = Form(None),
    dry_scaly: Optional[str] = Form(None),
    blisters: Optional[str] = Form(None),
    size_increase: Optional[str] = Form(None),
    colour_change: Optional[str] = Form(None),
    recurrent: Optional[str] = Form(None),
    triggers: Optional[str] = Form(None),
    other_symptoms: Optional[str] = Form(None),
    conditional_answers_json: Optional[str] = Form("{}"),
    consent_photo_storage: Optional[bool] = Form(None),
    file: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if file is not None:
        has_consent = current_user.consent_photo_storage or bool(consent_photo_storage)
        if not has_consent:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Informed consent is required before storing skin photographs.",
            )

    assessment = SkinAssessment(
        user_id=current_user.id,
        concern_category=concern_category.strip(),
        body_part=body_part.strip() if body_part else None,
        duration=duration.strip() if duration else None,
        is_first_assessment=is_first_assessment,
        status="completed",
    )
    db.add(assessment)
    db.flush()

    try:
        json.loads(conditional_answers_json or "{}")
        cond_json = conditional_answers_json or "{}"
    except Exception:
        cond_json = "{}"

    symptom = SymptomRecord(
        assessment_id=assessment.id,
        user_id=current_user.id,
        itching=itching,
        pain=pain,
        redness_swelling=redness_swelling,
        discharge=discharge,
        dry_scaly=dry_scaly,
        blisters=blisters,
        size_increase=size_increase,
        colour_change=colour_change,
        recurrent=recurrent,
        triggers=triggers,
        other_symptoms=other_symptoms,
        conditional_answers_json=cond_json,
    )
    db.add(symptom)

    uploaded_img: Optional[UploadedImage] = None
    if file is not None:
        if file.content_type and file.content_type.lower() not in ALLOWED_IMAGE_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Unsupported image format. Upload JPG, PNG, or WebP.",
            )
        content = await file.read()
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Uploaded image file is empty.")
        if len(content) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=400, detail="Image exceeds 15 MB limit.")

        user_dir = UPLOADS_DIR / str(current_user.id)
        user_dir.mkdir(parents=True, exist_ok=True)
        ext = Path(file.filename or "image.jpg").suffix.lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp"):
            ext = ".jpg"
        dest_path = user_dir / f"scan_{assessment.id}_{uuid.uuid4().hex[:10]}{ext}"
        dest_path.write_bytes(content)

        try:
            with Image.open(dest_path) as im:
                im.verify()
            with Image.open(dest_path) as im:
                width, height = im.size
        except Exception:
            dest_path.unlink(missing_ok=True)
            raise HTTPException(status_code=400, detail="Uploaded file is not a valid readable image.")

        uploaded_img = UploadedImage(
            user_id=current_user.id,
            assessment_id=assessment.id,
            file_path=str(dest_path),
            original_filename=file.filename or "upload.jpg",
            mime_type=file.content_type or "image/jpeg",
            file_size_bytes=len(content),
            width_px=width,
            height_px=height,
            sha256_hash=hashlib.sha256(content).hexdigest(),
            consent_granted=True,
        )
        db.add(uploaded_img)
        db.flush()

        pred = skin_classifier_service.predict(dest_path)
        red_flag_symptoms = any(x == "Yes" for x in (discharge, size_increase, colour_change))
        analysis = AnalysisResult(
            assessment_id=assessment.id,
            user_id=current_user.id,
            image_id=uploaded_img.id,
            model_name="EfficientNetV2-S + FixCaps-DS",
            model_status=str(pred["model_status"]),
            predicted_category=pred["predicted_category"],  # type: ignore[arg-type]
            predicted_condition=pred["predicted_condition"],  # type: ignore[arg-type]
            confidence_score=pred["confidence_score"],  # type: ignore[arg-type]
            alternative_predictions_json=json.dumps(pred["alternative_predictions"]),
            limitations_note=str(pred["limitations_note"]),
            requires_urgent_care=bool(pred["requires_urgent_care"]) or red_flag_symptoms,
        )
    else:
        red_flag_symptoms = any(x == "Yes" for x in (discharge, size_increase, colour_change))
        analysis = AnalysisResult(
            assessment_id=assessment.id,
            user_id=current_user.id,
            image_id=None,
            model_name="DenseNet121",
            model_status="no_image",
            predicted_category=concern_category,
            predicted_condition=None,
            confidence_score=None,
            alternative_predictions_json="[]",
            limitations_note=(
                "No photograph was submitted for this assessment. Symptom responses were saved, and "
                "you can review relevant educational guidance or consult a dermatologist directly."
            ),
            requires_urgent_care=red_flag_symptoms,
        )

    db.add(analysis)

    # Mark first assessment complete on user's profile
    profile = current_user.profile
    if not profile:
        profile = UserProfile(user_id=current_user.id, first_assessment_completed=True)
        db.add(profile)
    else:
        profile.first_assessment_completed = True

    db.commit()
    db.refresh(assessment)
    return serialize_assessment(assessment)


@router.get("/assessments", response_model=List[AssessmentOut])
def list_assessments(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(SkinAssessment)
        .filter(SkinAssessment.user_id == current_user.id)
        .order_by(SkinAssessment.created_at.desc())
        .all()
    )
    return [serialize_assessment(r) for r in rows]


@router.get("/assessments/{assessment_id}", response_model=AssessmentOut)
def get_assessment(
    assessment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(SkinAssessment)
        .filter(SkinAssessment.id == assessment_id, SkinAssessment.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return serialize_assessment(row)


@router.patch("/assessments/{assessment_id}/symptoms", response_model=AssessmentOut)
def update_assessment_symptoms(
    assessment_id: int,
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(SkinAssessment)
        .filter(SkinAssessment.id == assessment_id, SkinAssessment.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Assessment not found.")

    if payload.get("body_part") is not None:
        row.body_part = str(payload["body_part"])
    if payload.get("duration") is not None:
        row.duration = str(payload["duration"])

    sym = row.symptom_record
    if sym is None:
        sym = SymptomRecord(assessment_id=row.id)
        db.add(sym)

    for field in (
        "itching",
        "pain",
        "redness_swelling",
        "discharge",
        "dry_scaly",
        "blisters",
        "size_increase",
        "colour_change",
        "recurrent",
        "triggers",
        "other_symptoms",
    ):
        if field in payload:
            sym_val = payload[field]
            setattr(sym, field, str(sym_val) if sym_val is not None else None)

    if "conditional_answers" in payload and isinstance(payload["conditional_answers"], dict):
        sym.conditional_answers_json = json.dumps(payload["conditional_answers"])

    db.commit()
    db.refresh(row)
    return serialize_assessment(row)


@router.delete("/assessments/{assessment_id}")
def delete_assessment(
    assessment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(SkinAssessment)
        .filter(SkinAssessment.id == assessment_id, SkinAssessment.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    for img in row.images:
        Path(img.file_path).unlink(missing_ok=True)
    db.delete(row)
    db.commit()
    return {"message": "Assessment and associated image deleted."}


@router.get("/images/{image_id}")
def get_private_image(
    image_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    img = (
        db.query(UploadedImage)
        .filter(UploadedImage.id == image_id, UploadedImage.user_id == current_user.id)
        .first()
    )
    if not img or not Path(img.file_path).is_file():
        raise HTTPException(status_code=404, detail="Image not found.")
    return FileResponse(img.file_path, media_type=img.mime_type)


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    payload: FeedbackCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.assessment_id is not None:
        exists = (
            db.query(SkinAssessment)
            .filter(SkinAssessment.id == payload.assessment_id, SkinAssessment.user_id == current_user.id)
            .first()
        )
        if not exists:
            raise HTTPException(status_code=404, detail="Assessment not found.")
    fb = UserFeedback(
        user_id=current_user.id,
        assessment_id=payload.assessment_id,
        rating=payload.rating,
        helpful=payload.helpful,
        comments=payload.comments,
    )
    db.add(fb)
    db.commit()
    return {"message": "Thank you for your feedback."}


@router.get("/dashboard/summary")
def dashboard_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    total_assessments = db.query(SkinAssessment).filter(SkinAssessment.user_id == current_user.id).count()
    active_wounds = (
        db.query(WoundRecord)
        .filter(WoundRecord.user_id == current_user.id, WoundRecord.status != "Resolved")
        .count()
    )
    total_wounds = db.query(WoundRecord).filter(WoundRecord.user_id == current_user.id).count()
    total_reports = db.query(PdfReport).filter(PdfReport.user_id == current_user.id).count()

    recent_assessments = (
        db.query(SkinAssessment)
        .filter(SkinAssessment.user_id == current_user.id)
        .order_by(SkinAssessment.created_at.desc())
        .limit(5)
        .all()
    )
    recent_reports = (
        db.query(PdfReport)
        .filter(PdfReport.user_id == current_user.id)
        .order_by(PdfReport.created_at.desc())
        .limit(5)
        .all()
    )
    return {
        "total_assessments": total_assessments,
        "active_wounds": active_wounds,
        "total_wounds": total_wounds,
        "total_reports": total_reports,
        "recent_assessments": [serialize_assessment(a) for a in recent_assessments],
        "recent_reports": [
            {
                "id": r.id,
                "report_uid": r.report_uid,
                "title": r.title,
                "download_url": f"/api/reports/{r.id}/download",
                "created_at": r.created_at,
            }
            for r in recent_reports
        ],
    }
