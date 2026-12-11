-- DermaVision Relational Database Schema (PostgreSQL / SQLite compatible reference DDL)
-- All 16 required tables with primary keys, foreign keys, timestamps, and indexes.

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    phone VARCHAR(32) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    email_verified BOOLEAN NOT NULL DEFAULT 0,
    phone_verified BOOLEAN NOT NULL DEFAULT 0,
    consent_photo_storage BOOLEAN NOT NULL DEFAULT 0,
    consent_timestamp DATETIME,
    token_version INTEGER NOT NULL DEFAULT 1,
    reset_token_hash VARCHAR(128),
    reset_token_expires_at DATETIME,
    is_active BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS user_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    age INTEGER,
    date_of_birth VARCHAR(20),
    locality VARCHAR(150),
    city VARCHAR(120),
    state VARCHAR(120),
    pin_code VARCHAR(20),
    allergies TEXT,
    skin_notes TEXT,
    onboarding_completed BOOLEAN NOT NULL DEFAULT 0,
    first_assessment_completed BOOLEAN NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS skin_assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    concern_category VARCHAR(120) NOT NULL,
    body_part VARCHAR(120),
    duration VARCHAR(80),
    is_first_assessment BOOLEAN NOT NULL DEFAULT 0,
    status VARCHAR(40) NOT NULL DEFAULT 'completed',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_skin_assessments_user_id ON skin_assessments(user_id);

CREATE TABLE IF NOT EXISTS uploaded_images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    assessment_id INTEGER REFERENCES skin_assessments(id) ON DELETE CASCADE,
    file_path VARCHAR(500) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    mime_type VARCHAR(64) NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    width_px INTEGER,
    height_px INTEGER,
    sha256_hash VARCHAR(64) NOT NULL,
    consent_granted BOOLEAN NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_uploaded_images_user_id ON uploaded_images(user_id);

CREATE TABLE IF NOT EXISTS symptoms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id INTEGER NOT NULL UNIQUE REFERENCES skin_assessments(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    itching VARCHAR(30),
    pain VARCHAR(30),
    redness_swelling VARCHAR(30),
    discharge VARCHAR(30),
    dry_scaly VARCHAR(30),
    blisters VARCHAR(30),
    size_increase VARCHAR(30),
    colour_change VARCHAR(30),
    recurrent VARCHAR(30),
    triggers VARCHAR(30),
    other_symptoms TEXT,
    conditional_answers_json TEXT NOT NULL DEFAULT '{}',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_id INTEGER NOT NULL UNIQUE REFERENCES skin_assessments(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    image_id INTEGER REFERENCES uploaded_images(id) ON DELETE SET NULL,
    model_name VARCHAR(100) NOT NULL DEFAULT 'DenseNet121',
    model_status VARCHAR(40) NOT NULL,
    predicted_category VARCHAR(120),
    predicted_condition VARCHAR(160),
    confidence_score FLOAT,
    alternative_predictions_json TEXT NOT NULL DEFAULT '[]',
    limitations_note TEXT NOT NULL,
    requires_urgent_care BOOLEAN NOT NULL DEFAULT 0,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS disease_information (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug VARCHAR(120) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    aliases_json TEXT NOT NULL DEFAULT '[]',
    category VARCHAR(140) NOT NULL,
    overview TEXT NOT NULL,
    common_symptoms_json TEXT NOT NULL DEFAULT '[]',
    warning_signs_json TEXT NOT NULL DEFAULT '[]',
    when_to_consult_json TEXT NOT NULL DEFAULT '[]',
    is_cancer_or_precancerous BOOLEAN NOT NULL DEFAULT 0,
    source_name VARCHAR(120) NOT NULL,
    source_url VARCHAR(400) NOT NULL,
    last_reviewed VARCHAR(30) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS treatment_information (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    disease_id INTEGER NOT NULL UNIQUE REFERENCES disease_information(id) ON DELETE CASCADE,
    general_treatment_options_json TEXT NOT NULL DEFAULT '[]',
    basic_skincare_json TEXT NOT NULL DEFAULT '[]',
    things_to_avoid_json TEXT NOT NULL DEFAULT '[]',
    when_professional_needed_json TEXT NOT NULL DEFAULT '[]',
    urgent_warnings_json TEXT NOT NULL DEFAULT '[]',
    clinical_disclaimer TEXT NOT NULL,
    source_name VARCHAR(120) NOT NULL,
    source_url VARCHAR(400) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS natural_remedies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    disease_id INTEGER REFERENCES disease_information(id) ON DELETE CASCADE,
    remedy_name VARCHAR(180) NOT NULL,
    helps_with TEXT NOT NULL,
    general_usage TEXT NOT NULL,
    evidence_level VARCHAR(80) NOT NULL,
    irritation_allergy_risks TEXT NOT NULL,
    who_should_avoid TEXT NOT NULL,
    when_to_seek_medical_attention TEXT NOT NULL,
    is_appropriate BOOLEAN NOT NULL DEFAULT 1,
    unavailable_reason TEXT,
    source_name VARCHAR(120) NOT NULL,
    source_url VARCHAR(400) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS wound_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wound_uid VARCHAR(64) NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(160) NOT NULL,
    wound_type VARCHAR(100) NOT NULL,
    body_location VARCHAR(140) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'Active Monitoring',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_wound_records_user_id ON wound_records(user_id);

CREATE TABLE IF NOT EXISTS wound_images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wound_id INTEGER NOT NULL REFERENCES wound_records(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    image_path VARCHAR(500) NOT NULL,
    overlay_path VARCHAR(500),
    is_baseline BOOLEAN NOT NULL DEFAULT 0,
    captured_date VARCHAR(20) NOT NULL,
    pain_reported BOOLEAN NOT NULL DEFAULT 0,
    redness_reported BOOLEAN NOT NULL DEFAULT 0,
    swelling_reported BOOLEAN NOT NULL DEFAULT 0,
    discharge_reported BOOLEAN NOT NULL DEFAULT 0,
    notes TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS wound_measurements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    wound_image_id INTEGER NOT NULL UNIQUE REFERENCES wound_images(id) ON DELETE CASCADE,
    wound_id INTEGER NOT NULL REFERENCES wound_records(id) ON DELETE CASCADE,
    area_cm2 FLOAT,
    area_pixels INTEGER,
    mask_coverage_pct FLOAT,
    is_calibrated BOOLEAN NOT NULL DEFAULT 0,
    calibration_note TEXT,
    segmentation_model_status VARCHAR(50) NOT NULL DEFAULT 'model_unavailable',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS hospitals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id VARCHAR(120) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    facility_type VARCHAR(80) NOT NULL,
    address TEXT NOT NULL,
    city VARCHAR(120),
    pin_code VARCHAR(20),
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    phone VARCHAR(60),
    website VARCHAR(300),
    source VARCHAR(60) NOT NULL,
    cached_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS doctors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    external_id VARCHAR(120) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    specialisation VARCHAR(120) NOT NULL,
    hospital_id INTEGER REFERENCES hospitals(id) ON DELETE SET NULL,
    address TEXT NOT NULL,
    city VARCHAR(120),
    pin_code VARCHAR(20),
    latitude FLOAT NOT NULL,
    longitude FLOAT NOT NULL,
    phone VARCHAR(60),
    website VARCHAR(300),
    source VARCHAR(60) NOT NULL,
    cached_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pdf_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_uid VARCHAR(64) NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    assessment_id INTEGER REFERENCES skin_assessments(id) ON DELETE SET NULL,
    wound_id INTEGER REFERENCES wound_records(id) ON DELETE SET NULL,
    title VARCHAR(200) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_pdf_reports_user_id ON pdf_reports(user_id);

CREATE TABLE IF NOT EXISTS user_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    assessment_id INTEGER REFERENCES skin_assessments(id) ON DELETE SET NULL,
    rating INTEGER NOT NULL,
    helpful BOOLEAN NOT NULL DEFAULT 1,
    comments TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
