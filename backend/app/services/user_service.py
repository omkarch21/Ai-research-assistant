from typing import Optional
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.security import (
    create_reset_token,
    get_password_hash,
    verify_password,
    verify_reset_token,
)
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(func.lower(User.email) == email.lower()).first()


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def create_user(db: Session, user_in: UserCreate) -> User:
    db_user = User(
        full_name=user_in.full_name,
        email=user_in.email.lower(),
        hashed_password=get_password_hash(user_in.password),
        role="Researcher",
        is_active=True,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def authenticate_user(
    db: Session, email: str, password: str
) -> Optional[User]:
    user = get_user_by_email(db, email)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def update_user(db: Session, db_user: User, user_in: UserUpdate) -> User:
    if user_in.full_name is not None:
        db_user.full_name = user_in.full_name
    if user_in.bio is not None:
        db_user.bio = user_in.bio
    if user_in.role is not None:
        db_user.role = user_in.role
    if user_in.password:
        db_user.hashed_password = get_password_hash(user_in.password)

    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def create_user_reset_token(db: Session, email: str) -> Optional[str]:
    user = get_user_by_email(db, email)
    if not user:
        return None
    reset_token = create_reset_token(email.lower())
    user.reset_token = reset_token
    db.add(user)
    db.commit()
    return reset_token


def reset_password_with_token(
    db: Session, token: str, new_password: str
) -> bool:
    email = verify_reset_token(token)
    if not email:
        return False

    user = get_user_by_email(db, email)
    if not user or user.reset_token != token:
        return False

    user.hashed_password = get_password_hash(new_password)
    user.reset_token = None
    db.add(user)
    db.commit()
    return True
