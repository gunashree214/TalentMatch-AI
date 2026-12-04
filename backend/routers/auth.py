
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException, Header, status
from sqlalchemy.orm import Session

from database.connection import get_db
from database.models import User
from schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse

logger = logging.getLogger("talentmatch.auth")


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


def get_jwt_secret():
    secret = os.getenv("JWT_SECRET")

    if not secret:
        raise RuntimeError("JWT_SECRET is missing in .env")

    return secret


def get_jwt_algorithm():
    return os.getenv("JWT_ALGORITHM", "HS256")


# --------------------------------
# PASSWORD FUNCTIONS
# --------------------------------

def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise HTTPException(
            status_code=400,
            detail="Password must not exceed 72 UTF-8 bytes"
        )

    hashed = bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    )

    return hashed.decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        password_bytes = password.encode("utf-8")

        if len(password_bytes) > 72:
            return False

        return bcrypt.checkpw(
            password_bytes,
            hashed_password.encode("utf-8")
        )

    except (ValueError, TypeError):
        return False


# --------------------------------
# JWT TOKEN
# --------------------------------

def create_access_token(user: User) -> str:

    payload = {
        "sub": str(user.user_id),
        "role": user.role,
        "email": user.email,
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(
            minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
        ),
    }

    return jwt.encode(
        payload,
        get_jwt_secret(),
        algorithm=get_jwt_algorithm()
    )


# --------------------------------
# REGISTER API
# --------------------------------

@router.post("/register", status_code=201)
def register(
    data: RegisterRequest,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        User.email == data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        role=data.role,
        is_active=True
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Registration failed"
        )

    return {
        "message": "Recruiter registered successfully",
        "user_id": new_user.user_id,
        "name": new_user.name,
        "email": new_user.email
    }


# --------------------------------
# LOGIN API
# --------------------------------

@router.post("/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.email == data.email
    ).first()

    if not user or not verify_password(
        data.password,
        user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    token = create_access_token(user)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "message": "Login successful",
        "access_token": token,
        "token_type": "bearer",
        "expires_in": int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")) * 60,
        "user_id": user.user_id,
        "name": user.name,
        "role": user.role
    }


# --------------------------------
# CURRENT USER AUTHENTICATION
# --------------------------------

def get_current_user(
    authorization: Optional[str] = Header(
        default=None,
        alias="Authorization"
    ),
    db: Session = Depends(get_db)
):

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authentication required"
        )

    token = authorization.split(" ", 1)[1]

    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=[get_jwt_algorithm()]
        )

        user_id = int(payload["sub"])

    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )

    user = db.query(User).filter(
        User.user_id == user_id
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    return user


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
