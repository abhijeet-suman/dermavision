import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Image as RLImage, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..models.db_models import (
    DiseaseInformation,
    SkinAssessment,
    TreatmentInformation,
    User,
    WoundRecord,
)


def build_report_pdf(
    output_path: Path,
    report_uid: str,
    user: User,
    assessment: Optional[SkinAssessment],
    wound: Optional[WoundRecord],
    disease: Optional[DiseaseInformation],
    treatment: Optional[TreatmentInformation],
) -> None:
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=42,
        bottomMargin=42,
    )
    styles = getSampleStyleSheet()
    sage = colors.HexColor("#4A6B5D")
    teal = colors.HexColor("#3E7B82")
    charcoal = colors.HexColor("#1E2623")
    soft_bg = colors.HexColor("#F4F7F5")

    h1 = ParagraphStyle("DVH1", parent=styles["Heading1"], fontSize=18, textColor=sage, spaceAfter=4)
    h2 = ParagraphStyle("DVH2", parent=styles["Heading2"], fontSize=12, textColor=teal, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("DVBody", parent=styles["Normal"], fontSize=9.5, leading=13, textColor=charcoal)
    small = ParagraphStyle("DVSmall", parent=styles["Normal"], fontSize=8.5, leading=11.5, textColor=colors.HexColor("#4E5B56"))

    story = []
    story.append(Paragraph("DermaVision — Skin & Wound Assessment Report", h1))
    story.append(
        Paragraph(
            f"<b>Report ID:</b> {report_uid} &nbsp;|&nbsp; "
            f"<b>Generated:</b> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            small,
        )
    )
    story.append(Spacer(1, 10))

    # Patient Details
    story.append(Paragraph("Patient-Provided Details", h2))
    p = user.profile
    location_parts = [x for x in (p.locality if p else None, p.city if p else None, p.state if p else None, p.pin_code if p else None) if x]
    location_str = ", ".join(location_parts) if location_parts else "Not provided"
    patient_rows = [
        ["Full Name", user.full_name, "Age / DOB", str(p.age if p and p.age else (p.date_of_birth if p and p.date_of_birth else "Not provided"))],
        ["Phone", user.phone, "Email", user.email],
        ["Location", location_str, "Allergies", (p.allergies if p and p.allergies else "None reported")],
    ]
    tbl = Table(patient_rows, colWidths=[85, 170, 75, 175])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), soft_bg),
        ("BACKGROUND", (2, 0), (2, -1), soft_bg),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBDAD2")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E4E8E5")),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 8))

    # Assessment & Model Results
    if assessment:
        story.append(Paragraph("Skin Assessment & Analysis Summary", h2))
        story.append(
            Paragraph(
                f"<b>Concern:</b> {assessment.concern_category} &nbsp;|&nbsp; "
                f"<b>Body Location:</b> {assessment.body_part or 'Not specified'} &nbsp;|&nbsp; "
                f"<b>Duration:</b> {assessment.duration or 'Not specified'}",
                body,
            )
        )
        if assessment.symptom_record:
            sr = assessment.symptom_record
            sym_items = [
                f"Itching: {sr.itching or 'Skipped'}",
                f"Pain: {sr.pain or 'Skipped'}",
                f"Redness/Swelling: {sr.redness_swelling or 'Skipped'}",
                f"Discharge: {sr.discharge or 'Skipped'}",
                f"Dry/Scaly: {sr.dry_scaly or 'Skipped'}",
                f"Blisters: {sr.blisters or 'Skipped'}",
                f"Size Increase: {sr.size_increase or 'Skipped'}",
                f"Colour Change: {sr.colour_change or 'Skipped'}",
            ]
            story.append(Paragraph(f"<b>Reported Symptoms:</b> {' | '.join(sym_items)}", body))
            if sr.other_symptoms:
                story.append(Paragraph(f"<b>Additional Notes:</b> {sr.other_symptoms}", body))

        if assessment.analysis_result:
            ar = assessment.analysis_result
            story.append(Spacer(1, 4))
            conf_pct = f"{ar.confidence_score * 100:.1f}%" if ar.confidence_score is not None else "N/A"
            story.append(
                Paragraph(
                    f"<b>AI-Assisted Model Status:</b> {ar.model_status} ({ar.model_name})<br/>"
                    f"<b>Possible Condition:</b> {ar.predicted_condition or 'Not classified'} "
                    f"({ar.predicted_category or 'Unassigned'}) &nbsp;|&nbsp; <b>Confidence:</b> {conf_pct}",
                    body,
                )
            )
            story.append(Paragraph(f"<b>Model Limitations:</b> {ar.limitations_note}", small))

        if assessment.images:
            img_path = Path(assessment.images[0].file_path)
            if img_path.is_file():
                story.append(Spacer(1, 6))
                story.append(RLImage(str(img_path), width=2.0 * inch, height=2.0 * inch))
                story.append(Paragraph("Submitted Skin Image", small))

    # Educational Care Guidance
    if disease:
        story.append(Paragraph(f"Educational Care Guidance — {disease.name}", h2))
        story.append(Paragraph(disease.overview, body))
        if treatment:
            sc_list = json.loads(treatment.basic_skincare_json)
            if sc_list:
                story.append(Paragraph("<b>General Care Considerations:</b> " + "; ".join(sc_list), body))
        ws_list = json.loads(disease.warning_signs_json)
        if ws_list:
            story.append(Paragraph("<b>When to Consult a Qualified Doctor:</b> " + "; ".join(ws_list), body))
        story.append(Paragraph(f"Source: {disease.source_name} ({disease.source_url})", small))

    # Wound Tracking History
    if wound:
        story.append(Paragraph(f"Wound Tracking History — {wound.title} ({wound.wound_uid})", h2))
        story.append(
            Paragraph(
                f"<b>Location:</b> {wound.body_location} &nbsp;|&nbsp; <b>Type:</b> {wound.wound_type} &nbsp;|&nbsp; <b>Status:</b> {wound.status}",
                body,
            )
        )
        for wi in wound.images:
            flags = []
            if wi.pain_reported:
                flags.append("Pain")
            if wi.redness_reported:
                flags.append("Redness")
            if wi.swelling_reported:
                flags.append("Swelling")
            if wi.discharge_reported:
                flags.append("Discharge")
            flag_str = f" [Symptoms: {', '.join(flags)}]" if flags else ""
            meas_str = ""
            if wi.measurement and wi.measurement.area_cm2 is not None:
                meas_str = f" (Calibrated area: {wi.measurement.area_cm2} cm²)"
            story.append(Paragraph(f"• {wi.captured_date}: {wi.notes or 'Logged observation'}{flag_str}{meas_str}", body))

    # Mandatory Medical Disclaimer
    story.append(Spacer(1, 14))
    disclaimer_tbl = Table(
        [[
            Paragraph(
                "<b>IMPORTANT MEDICAL DISCLAIMER:</b> This DermaVision report is informational only and is "
                "<b>NOT a confirmed medical diagnosis, prescription, or medical treatment plan</b>. "
                "Please consult a qualified dermatologist or physician for professional evaluation.",
                small,
            )
        ]],
        colWidths=[505],
    )
    disclaimer_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), soft_bg),
        ("BOX", (0, 0), (-1, -1), 0.75, sage),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(disclaimer_tbl)

    doc.build(story)
