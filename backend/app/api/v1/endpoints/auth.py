from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.logging_config import logger
from app.core.security import create_access_token
from app.schemas.user import (
    ForgotPasswordRequest,
    MessageResponse,
    ResetPasswordRequest,
    Token,
    UserCreate,
    UserLogin,
    UserResponse,
)
from app.services.user_service import (
    authenticate_user,
    create_user,
    create_user_reset_token,
    get_user_by_email,
    reset_password_with_token,
)

router = APIRouter()


@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    logger.info(f"Registration attempt for email: {user_in.email}")
    existing_user = get_user_by_email(db, user_in.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists.",
        )

    new_user = create_user(db, user_in)
    access_token = create_access_token(subject=new_user.id)
    logger.info(f"User registered successfully: {new_user.email}")
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse.model_validate(new_user),
    }


@router.post(
    "/login",
    response_model=Token,
    summary="Authenticate user and issue JWT access token",
)
def login(login_in: UserLogin, db: Session = Depends(get_db)):
    logger.info(f"Login attempt for email: {login_in.email}")
    user = authenticate_user(db, login_in.email, login_in.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email credentials or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated.",
        )

    access_token = create_access_token(subject=user.id)
    logger.info(f"User logged in successfully: {user.email}")
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse.model_validate(user),
    }


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Logout user and clear session",
)
def logout():
    return {"message": "Logged out successfully."}


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    summary="Request password reset token",
)
def forgot_password(
    req: ForgotPasswordRequest, db: Session = Depends(get_db)
):
    token = create_user_reset_token(db, req.email)
    # In production, send email with reset link. For demo/dev, we log token.
    if token:
        logger.info(f"Reset token generated for {req.email}: {token}")

    # Always return success message for security to prevent user enumeration
    return {
        "message": "If an account with that email exists, password reset instructions have been issued."
    }


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    summary="Reset user password using token",
)
def reset_password(req: ResetPasswordRequest, db: Session = Depends(get_db)):
    success = reset_password_with_token(db, req.token, req.new_password)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token.",
        )
    return {"message": "Password updated successfully. You can now log in."}
