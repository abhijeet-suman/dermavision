from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from ..core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    phone = Column(String(32), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)
    phone_verified = Column(Boolean, default=False, nullable=False)
    consent_photo_storage = Column(Boolean, default=False, nullable=False)
    consent_timestamp = Column(DateTime(timezone=True), nullable=True)
    token_version = Column(Integer, default=1, nullable=False)
    reset_token_hash = Column(String(128), nullable=True)
    reset_token_expires_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    assessments = relationship("SkinAssessment", back_populates="user", cascade="all, delete-orphan")
    wounds = relationship("WoundRecord", back_populates="user", cascade="all, delete-orphan")
    reports = relationship("PdfReport", back_populates="user", cascade="all, delete-orphan")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    age = Column(Integer, nullable=True)
    date_of_birth = Column(String(20), nullable=True)
    locality = Column(String(150), nullable=True)
    city = Column(String(120), nullable=True, index=True)
    state = Column(String(120), nullable=True)
    pin_code = Column(String(20), nullable=True, index=True)
    allergies = Column(Text, nullable=True)
    skin_notes = Column(Text, nullable=True)
    onboarding_completed = Column(Boolean, default=False, nullable=False)
    first_assessment_completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="profile")


class SkinAssessment(Base):
    __tablename__ = "skin_assessments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    concern_category = Column(String(120), nullable=False)
    body_part = Column(String(120), nullable=True)
    duration = Column(String(80), nullable=True)
    is_first_assessment = Column(Boolean, default=False, nullable=False)
    status = Column(String(40), default="completed", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="assessments")
    images = relationship("UploadedImage", back_populates="assessment", cascade="all, delete-orphan")
    symptom_record = relationship("SymptomRecord", back_populates="assessment", uselist=False, cascade="all, delete-orphan")
    analysis_result = relationship("AnalysisResult", back_populates="assessment", uselist=False, cascade="all, delete-orphan")


class UploadedImage(Base):
    __tablename__ = "uploaded_images"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("skin_assessments.id", ondelete="CASCADE"), nullable=True, index=True)
    file_path = Column(String(500), nullable=False)
    original_filename = Column(String(255), nullable=False)
    mime_type = Column(String(64), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    width_px = Column(Integer, nullable=True)
    height_px = Column(Integer, nullable=True)
    sha256_hash = Column(String(64), nullable=False)
    consent_granted = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    assessment = relationship("SkinAssessment", back_populates="images")


class SymptomRecord(Base):
    __tablename__ = "symptoms"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("skin_assessments.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    itching = Column(String(30), nullable=True)
    pain = Column(String(30), nullable=True)
    redness_swelling = Column(String(30), nullable=True)
    discharge = Column(String(30), nullable=True)
    dry_scaly = Column(String(30), nullable=True)
    blisters = Column(String(30), nullable=True)
    size_increase = Column(String(30), nullable=True)
    colour_change = Column(String(30), nullable=True)
    recurrent = Column(String(30), nullable=True)
    triggers = Column(String(30), nullable=True)
    other_symptoms = Column(Text, nullable=True)
    conditional_answers_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    assessment = relationship("SkinAssessment", back_populates="symptom_record")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("skin_assessments.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    image_id = Column(Integer, ForeignKey("uploaded_images.id", ondelete="SET NULL"), nullable=True)
    model_name = Column(String(100), default="DenseNet121", nullable=False)
    model_status = Column(String(40), nullable=False)  # classified | inconclusive | model_unavailable | no_image
    predicted_category = Column(String(120), nullable=True)
    predicted_condition = Column(String(160), nullable=True)
    confidence_score = Column(Float, nullable=True)
    alternative_predictions_json = Column(Text, default="[]", nullable=False)
    limitations_note = Column(Text, nullable=False)
    requires_urgent_care = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    assessment = relationship("SkinAssessment", back_populates="analysis_result")


class DiseaseInformation(Base):
    __tablename__ = "disease_information"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), unique=True, index=True, nullable=False)
    name = Column(String(160), nullable=False, index=True)
    aliases_json = Column(Text, default="[]", nullable=False)
    category = Column(String(140), nullable=False)
    overview = Column(Text, nullable=False)
    common_symptoms_json = Column(Text, default="[]", nullable=False)
    warning_signs_json = Column(Text, default="[]", nullable=False)
    when_to_consult_json = Column(Text, default="[]", nullable=False)
    is_cancer_or_precancerous = Column(Boolean, default=False, nullable=False)
    source_name = Column(String(120), nullable=False)
    source_url = Column(String(400), nullable=False)
    last_reviewed = Column(String(30), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    treatment_info = relationship("TreatmentInformation", back_populates="disease", uselist=False, cascade="all, delete-orphan")
    natural_remedies = relationship("NaturalRemedy", back_populates="disease", cascade="all, delete-orphan")


class TreatmentInformation(Base):
    __tablename__ = "treatment_information"

    id = Column(Integer, primary_key=True, index=True)
    disease_id = Column(Integer, ForeignKey("disease_information.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    general_treatment_options_json = Column(Text, default="[]", nullable=False)
    basic_skincare_json = Column(Text, default="[]", nullable=False)
    things_to_avoid_json = Column(Text, default="[]", nullable=False)
    when_professional_needed_json = Column(Text, default="[]", nullable=False)
    urgent_warnings_json = Column(Text, default="[]", nullable=False)
    clinical_disclaimer = Column(Text, nullable=False)
    source_name = Column(String(120), nullable=False)
    source_url = Column(String(400), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    disease = relationship("DiseaseInformation", back_populates="treatment_info")


class NaturalRemedy(Base):
    __tablename__ = "natural_remedies"

    id = Column(Integer, primary_key=True, index=True)
    disease_id = Column(Integer, ForeignKey("disease_information.id", ondelete="CASCADE"), nullable=True, index=True)
    remedy_name = Column(String(180), nullable=False)
    helps_with = Column(Text, nullable=False)
    general_usage = Column(Text, nullable=False)
    evidence_level = Column(String(80), nullable=False)
    irritation_allergy_risks = Column(Text, nullable=False)
    who_should_avoid = Column(Text, nullable=False)
    when_to_seek_medical_attention = Column(Text, nullable=False)
    is_appropriate = Column(Boolean, default=True, nullable=False)
    unavailable_reason = Column(Text, nullable=True)
    source_name = Column(String(120), nullable=False)
    source_url = Column(String(400), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    disease = relationship("DiseaseInformation", back_populates="natural_remedies")


class WoundRecord(Base):
    __tablename__ = "wound_records"

    id = Column(Integer, primary_key=True, index=True)
    wound_uid = Column(String(64), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(160), nullable=False)
    wound_type = Column(String(100), nullable=False)
    body_location = Column(String(140), nullable=False)
    status = Column(String(50), default="Active Monitoring", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="wounds")
    images = relationship("WoundImage", back_populates="wound", cascade="all, delete-orphan")


class WoundImage(Base):
    __tablename__ = "wound_images"

    id = Column(Integer, primary_key=True, index=True)
    wound_id = Column(Integer, ForeignKey("wound_records.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    image_path = Column(String(500), nullable=False)
    overlay_path = Column(String(500), nullable=True)
    is_baseline = Column(Boolean, default=False, nullable=False)
    captured_date = Column(String(20), nullable=False)
    pain_reported = Column(Boolean, default=False, nullable=False)
    redness_reported = Column(Boolean, default=False, nullable=False)
    swelling_reported = Column(Boolean, default=False, nullable=False)
    discharge_reported = Column(Boolean, default=False, nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    wound = relationship("WoundRecord", back_populates="images")
    measurement = relationship("WoundMeasurement", back_populates="wound_image", uselist=False, cascade="all, delete-orphan")


class WoundMeasurement(Base):
    __tablename__ = "wound_measurements"

    id = Column(Integer, primary_key=True, index=True)
    wound_image_id = Column(Integer, ForeignKey("wound_images.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    wound_id = Column(Integer, ForeignKey("wound_records.id", ondelete="CASCADE"), nullable=False, index=True)
    area_cm2 = Column(Float, nullable=True)
    area_pixels = Column(Integer, nullable=True)
    mask_coverage_pct = Column(Float, nullable=True)
    tissue_breakdown_json = Column(Text, default="[]", nullable=False)
    is_calibrated = Column(Boolean, default=False, nullable=False)
    calibration_note = Column(Text, nullable=True)
    segmentation_model_status = Column(String(50), default="model_unavailable", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    wound_image = relationship("WoundImage", back_populates="measurement")


class Hospital(Base):
    __tablename__ = "hospitals"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String(120), unique=True, index=True, nullable=False)
    name = Column(String(200), nullable=False)
    facility_type = Column(String(80), nullable=False)
    address = Column(Text, nullable=False)
    city = Column(String(120), nullable=True, index=True)
    pin_code = Column(String(20), nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    phone = Column(String(60), nullable=True)
    website = Column(String(300), nullable=True)
    source = Column(String(60), nullable=False)
    cached_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String(120), unique=True, index=True, nullable=False)
    name = Column(String(200), nullable=False)
    specialisation = Column(String(120), nullable=False)
    hospital_id = Column(Integer, ForeignKey("hospitals.id", ondelete="SET NULL"), nullable=True, index=True)
    address = Column(Text, nullable=False)
    city = Column(String(120), nullable=True, index=True)
    pin_code = Column(String(20), nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    phone = Column(String(60), nullable=True)
    website = Column(String(300), nullable=True)
    source = Column(String(60), nullable=False)
    cached_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class PdfReport(Base):
    __tablename__ = "pdf_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_uid = Column(String(64), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("skin_assessments.id", ondelete="SET NULL"), nullable=True, index=True)
    wound_id = Column(Integer, ForeignKey("wound_records.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    file_path = Column(String(500), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="reports")


class UserFeedback(Base):
    __tablename__ = "user_feedback"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id = Column(Integer, ForeignKey("skin_assessments.id", ondelete="SET NULL"), nullable=True, index=True)
    rating = Column(Integer, nullable=False)
    helpful = Column(Boolean, default=True, nullable=False)
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
