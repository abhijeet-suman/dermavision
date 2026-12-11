from datetime import datetime, timedelta, timezone
import shutil
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..core.config import REPORTS_DIR, UPLOADS_DIR, WOUND_UPLOADS_DIR, settings
from ..core.database import get_db
from ..core.security import (
    create_access_token,
    generate_reset_token,
    get_current_user,
    hash_password,
    hash_reset_token,
    verify_password,
)
from ..models.db_models import User, UserProfile
from ..schemas.schemas import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserOut,
    UserProfileOut,
)

router = APIRouter(prefix="/api", tags=["Auth & Profile"])


def serialize_user(user: User) -> UserOut:
    p = user.profile
    return UserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        phone=user.phone,
        email_verified=user.email_verified,
        phone_verified=user.phone_verified,
        consent_photo_storage=user.consent_photo_storage,
        profile=UserProfileOut(
            age=p.age if p else None,
            date_of_birth=p.date_of_birth if p else None,
            locality=p.locality if p else None,
            city=p.city if p else None,
            state=p.state if p else None,
            pin_code=p.pin_code if p else None,
            allergies=p.allergies if p else None,
            skin_notes=p.skin_notes if p else None,
            onboarding_completed=p.onboarding_completed if p else False,
            first_assessment_completed=p.first_assessment_completed if p else False,
        ),
    )


@router.post("/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )
    if db.query(User).filter(User.phone == payload.phone).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this phone number already exists.",
        )

    user = User(
        full_name=payload.full_name.strip(),
        email=email_norm,
        phone=payload.phone,
        password_hash=hash_password(payload.password),
        consent_photo_storage=payload.consent_photo_storage,
        consent_timestamp=datetime.now(timezone.utc),
    )
    db.add(user)
    db.flush()

    profile = UserProfile(user_id=user.id, onboarding_completed=False, first_assessment_completed=False)
    db.add(profile)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email, user.token_version)
    return AuthResponse(access_token=token, user=serialize_user(user))


@router.post("/auth/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm, User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    token = create_access_token(user.id, user.email, user.token_version)
    return AuthResponse(access_token=token, user=serialize_user(user))


@router.post("/auth/logout")
def logout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_user.token_version += 1
    db.commit()
    return {"message": "Logged out successfully."}


@router.post("/auth/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm, User.is_active.is_(True)).first()
    resp = {
        "message": "If an account exists for this email, a password reset instruction has been issued.",
    }
    if user:
        raw_token = generate_reset_token()
        user.reset_token_hash = hash_reset_token(raw_token)
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(minutes=20)
        db.commit()
        if settings.ENVIRONMENT == "development":
            resp["dev_reset_token"] = raw_token
            resp["note"] = "Local development mode: SMTP provider not configured; reset token returned for local verification."
    return resp


@router.post("/auth/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    email_norm = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm, User.is_active.is_(True)).first()
    if (
        not user
        or not user.reset_token_hash
        or not user.reset_token_expires_at
        or user.reset_token_hash != hash_reset_token(payload.token.strip())
    ):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired reset token.")

    exp = user.reset_token_expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired.")

    user.password_hash = hash_password(payload.new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    user.token_version += 1
    db.commit()
    return {"message": "Password reset successfully. Please log in with your new password."}


@router.get("/profile/me", response_model=UserOut)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@router.put("/profile/me", response_model=UserOut)
def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()

    profile = current_user.profile
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    profile.age = payload.age
    profile.date_of_birth = payload.date_of_birth
    profile.locality = payload.locality.strip()
    profile.city = payload.city.strip()
    profile.state = payload.state.strip()
    profile.pin_code = payload.pin_code.strip()
    profile.allergies = (payload.allergies or "").strip()
    profile.skin_notes = (payload.skin_notes or "").strip()
    profile.onboarding_completed = True

    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)


@router.delete("/profile/me")
def delete_my_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    uid = str(current_user.id)
    for folder in (UPLOADS_DIR / uid, WOUND_UPLOADS_DIR / uid, REPORTS_DIR / uid):
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)
    db.delete(current_user)
    db.commit()
    return {"message": "Your account, personal profile, uploaded images, wounds, and reports have been permanently deleted."}
