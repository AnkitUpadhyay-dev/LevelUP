import logging
import re
import secrets
from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import rate_limit_auth
from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    hash_refresh_token,
    get_current_user,
)
from app.models.models import User, Profile, Streak, RefreshToken, QuestEvent, FatigueLog
from app.schemas.schemas import (
    RegisterRequest,
    LoginRequest,
    Token,
    UserResponse,
    RefreshTokenRequest,
    LogoutRequest,
    DeleteAccountRequest,
)
from app.services.email_service import send_verification_email
import app.research.config as rconfig

logger = logging.getLogger("levelup.auth")

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=Token, dependencies=[Depends(rate_limit_auth)])
async def register(
    req: RegisterRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    email_clean = req.email.strip().lower()

    # Validate basic email format
    if not re.match(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$', email_clean):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="That doesn't look like a valid email address (e.g. hunter@example.com)."
        )

    if len(req.password) < 6:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 6 characters long."
        )

    # Check existing user
    existing = await db.execute(select(User).where(User.email == email_clean))
    if existing.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists. Try logging in instead."
        )

    verification_token = secrets.token_urlsafe(32)

    # Create user
    user = User(
        email=email_clean,
        password_hash=get_password_hash(req.password),
        name=req.name.strip() or "Hunter",
        is_onboarded=False,
        email_verified=False,
        verification_token=verification_token,
    )
    db.add(user)
    await db.flush()

    # Create initial Profile
    profile = Profile(
        user_id=user.id,
        rank="E",
        level=1,
        total_xp=0,
        current_xp=0,
        xp_to_next_level=100,
        recovery_tokens=3,
        str_points=10,
        end_points=10,
        int_points=10,
        foc_points=10,
        dex_points=10,
        disc_points=10,
        soc_points=10,
        cre_points=10,
    )
    db.add(profile)

    # Create default streaks
    for act in ["workout", "study", "reading", "overall"]:
        db.add(Streak(user_id=user.id, activity_type=act, current_length=0, longest_length=0))

    refresh_token = await create_refresh_token(user.id, db)
    await db.commit()

    background_tasks.add_task(send_verification_email, email_clean, user.name, verification_token)

    # Fetch user with profile
    res = await db.execute(
        select(User).options(selectinload(User.profile)).where(User.id == user.id)
    )
    user_loaded = res.scalars().first()

    access_token = create_access_token(subject=user_loaded.id)
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user_loaded)
    )


@router.get("/verify-email/{token}")
async def verify_email(token: str, db: AsyncSession = Depends(get_db)):
    """Verify a user's email address via the token sent on registration."""
    res = await db.execute(select(User).where(User.verification_token == token))
    user = res.scalars().first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification link. Please request a new one."
        )
    user.email_verified = True
    user.verification_token = None
    await db.commit()
    return {"message": "Email verified! You can now use all features.", "email": user.email}


@router.get("/resend-verification", dependencies=[Depends(rate_limit_auth)])
async def resend_verification(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Resend email verification link for the logged-in user."""
    if current_user.email_verified:
        return {"message": "Your email is already verified!"}
    token = secrets.token_urlsafe(32)
    current_user.verification_token = token
    await db.commit()

    background_tasks.add_task(send_verification_email, current_user.email, current_user.name, token)
    return {"message": "A new verification email has been queued for delivery."}


@router.post("/login", response_model=Token, dependencies=[Depends(rate_limit_auth)])
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(User).options(selectinload(User.profile)).where(User.email == req.email.strip().lower())
    )
    user = res.scalars().first()

    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials. System access denied.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=user.id)
    refresh_token = await create_refresh_token(user.id, db)
    await db.commit()

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user)
    )


@router.post("/refresh", response_model=Token, dependencies=[Depends(rate_limit_auth)])
async def refresh_access_token(req: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    """Rotate refresh token and issue a fresh short-lived access token."""
    token_hash = hash_refresh_token(req.refresh_token)
    res = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
    stored = res.scalars().first()

    if not stored or stored.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid or revoked. Please log in again.",
        )

    expires_at = stored.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        stored.revoked = True
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token expired. Please log in again.",
        )

    user_res = await db.execute(
        select(User).options(selectinload(User.profile)).where(User.id == stored.user_id)
    )
    user = user_res.scalars().first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")

    # Rotate refresh token (revoke old, issue new)
    stored.revoked = True
    new_refresh = await create_refresh_token(user.id, db)
    await db.commit()

    new_access = create_access_token(subject=user.id)
    return Token(
        access_token=new_access,
        refresh_token=new_refresh,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout")
async def logout(
    req: LogoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Revoke refresh token(s) on logout."""
    if req.refresh_token:
        token_hash = hash_refresh_token(req.refresh_token)
        res = await db.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.user_id == current_user.id,
            )
        )
        stored = res.scalars().first()
        if stored:
            stored.revoked = True
    else:
        # Revoke all active refresh tokens for this user if no specific token provided
        res = await db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == current_user.id,
                RefreshToken.revoked == False,
            )
        )
        for stored in res.scalars().all():
            stored.revoked = True
    await db.commit()
    return {"message": "Logged out and session token revoked."}


@router.delete("/account")
async def delete_account(
    req: DeleteAccountRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Permanently delete the user's account and all personal & research telemetry data (Play Store compliance)."""
    if not verify_password(req.password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Incorrect password. Account deletion aborted.",
        )

    user_hash = rconfig.pseudonymize_user_id(current_user.id)
    await db.execute(delete(QuestEvent).where(QuestEvent.user_id_hash == user_hash))
    await db.execute(delete(FatigueLog).where(FatigueLog.user_id_hash == user_hash))
    await db.delete(current_user)
    await db.commit()

    logger.info("User account deleted permanently: user_id=%s", current_user.id)
    return {"message": "Account and all associated personal data have been permanently deleted."}


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(
        select(User).options(selectinload(User.profile)).where(User.id == current_user.id)
    )
    user_loaded = res.scalars().first()
    return UserResponse.model_validate(user_loaded)
