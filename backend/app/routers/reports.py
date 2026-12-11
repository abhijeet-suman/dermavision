import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..core.config import REPORTS_DIR
from ..core.database import get_db
from ..core.security import get_current_user
from ..models.db_models import (
    DiseaseInformation,
    PdfReport,
    SkinAssessment,
    User,
    WoundRecord,
)
from ..schemas.schemas import GenerateReportRequest, PdfReportOut
from ..services.pdf_service import build_report_pdf

router = APIRouter(prefix="/api/reports", tags=["PDF Reports"])


def serialize_report(r: PdfReport) -> PdfReportOut:
    return PdfReportOut(
        id=r.id,
        report_uid=r.report_uid,
        title=r.title,
        assessment_id=r.assessment_id,
        wound_id=r.wound_id,
        download_url=f"/api/reports/{r.id}/download",
        created_at=r.created_at,
    )


@router.get("", response_model=List[PdfReportOut])
def list_reports(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(PdfReport)
        .filter(PdfReport.user_id == current_user.id)
        .order_by(PdfReport.created_at.desc())
        .all()
    )
    return [serialize_report(r) for r in rows]


@router.post("/generate", response_model=PdfReportOut, status_code=status.HTTP_201_CREATED)
def generate_report(
    payload: GenerateReportRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assessment = None
    if payload.assessment_id is not None:
        assessment = (
            db.query(SkinAssessment)
            .filter(SkinAssessment.id == payload.assessment_id, SkinAssessment.user_id == current_user.id)
            .first()
        )
        if not assessment:
            raise HTTPException(status_code=404, detail="Assessment not found.")

    wound = None
    if payload.wound_id is not None:
        wound = (
            db.query(WoundRecord)
            .filter(WoundRecord.id == payload.wound_id, WoundRecord.user_id == current_user.id)
            .first()
        )
        if not wound:
            raise HTTPException(status_code=404, detail="Wound record not found.")

    disease = None
    if assessment and assessment.analysis_result and assessment.analysis_result.predicted_condition:
        cond_name = assessment.analysis_result.predicted_condition.strip().lower()
        disease = (
            db.query(DiseaseInformation)
            .filter(DiseaseInformation.name.ilike(f"%{cond_name}%"))
            .first()
        )

    report_uid = f"DV-{uuid.uuid4().hex[:8].upper()}"
    user_dir = REPORTS_DIR / str(current_user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = user_dir / f"{report_uid}.pdf"

    build_report_pdf(
        output_path=pdf_path,
        report_uid=report_uid,
        user=current_user,
        assessment=assessment,
        wound=wound,
        disease=disease,
        treatment=disease.treatment_info if disease else None,
    )

    title = payload.title
    if not title:
        if assessment and assessment.analysis_result and assessment.analysis_result.predicted_condition:
            title = f"{assessment.analysis_result.predicted_condition} Assessment Report"
        elif assessment:
            title = f"{assessment.concern_category} Assessment Report"
        elif wound:
            title = f"{wound.title} Wound History Report"
        else:
            title = "DermaVision Personal Summary Report"

    rep = PdfReport(
        report_uid=report_uid,
        user_id=current_user.id,
        assessment_id=assessment.id if assessment else None,
        wound_id=wound.id if wound else None,
        title=title,
        file_path=str(pdf_path),
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return serialize_report(rep)


@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rep = (
        db.query(PdfReport)
        .filter(PdfReport.id == report_id, PdfReport.user_id == current_user.id)
        .first()
    )
    if not rep or not Path(rep.file_path).is_file():
        raise HTTPException(status_code=404, detail="Report file not found.")
    return FileResponse(
        rep.file_path,
        media_type="application/pdf",
        filename=f"{rep.report_uid}_DermaVision_Report.pdf",
    )


@router.delete("/{report_id}")
def delete_report(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rep = (
        db.query(PdfReport)
        .filter(PdfReport.id == report_id, PdfReport.user_id == current_user.id)
        .first()
    )
    if not rep:
        raise HTTPException(status_code=404, detail="Report not found.")
    Path(rep.file_path).unlink(missing_ok=True)
    db.delete(rep)
    db.commit()
    return {"message": "Report deleted."}
