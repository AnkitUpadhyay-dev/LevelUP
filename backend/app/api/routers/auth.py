from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import verify_password, get_password_hash, create_access_token, get_current_user
from app.models.models import User, Profile, Streak
from app.schemas.schemas import RegisterRequest, LoginRequest, Token, UserResponse, ProfileResponse
from app.services.progression_engine import init_default_achievements

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=Token)
async def register(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    email_clean = req.email.strip().lower()

    # Validate basic email format
    import re
    if not re.match(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$', email_clean):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="That doesn't look like a valid email address (e.g. hunter@example.com)."
        )

    # Check existing user
    existing = await db.execute(select(User).where(User.email == email_clean))
    if existing.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists. Try logging in instead."
        )

    # Generate email verification token
    import secrets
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

    await db.commit()

    # Log verification link to console (until email service is connected)
    print(f"\n[EMAIL VERIFY] Verify {email_clean}: http://localhost:5173/verify-email?token={verification_token}\n")

    # Fetch user with profile
    res = await db.execute(
        select(User).options(selectinload(User.profile)).where(User.id == user.id)
    )
    user_loaded = res.scalars().first()

    access_token = create_access_token(subject=user_loaded.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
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


@router.get("/resend-verification")
async def resend_verification(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Resend email verification link for the logged-in user."""
    if current_user.email_verified:
        return {"message": "Your email is already verified!"}
    import secrets
    token = secrets.token_urlsafe(32)
    current_user.verification_token = token
    await db.commit()
    print(f"\n[EMAIL VERIFY] Resent link for {current_user.email}: http://localhost:5173/verify-email?token={token}\n")
    return {"message": "A new verification link has been generated. Check the server console (email service coming soon)."}


@router.post("/login", response_model=Token)
async def login(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    res = await db.execute(
        select(User).options(selectinload(User.profile)).where(User.email == req.email.lower())
    )
    user = res.scalars().first()

    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials. System access denied.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=user.id)
    return Token(
        access_token=access_token,
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )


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
