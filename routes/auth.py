"""Authentication endpoints — OAuth2 password flow with JWT."""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.orm import Session

from auth.dependencies import get_current_user, oauth2_scheme
from auth.jwt import create_access_token, decode_token
from auth.password import verify_password
from auth.redis_client import revoke_token, store_token
from core.config import get_config
from db.models import User
from db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


class Token(BaseModel):
    access_token: str
    token_type: str


@router.post("/token", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """OAuth2 password flow — exchange credentials for a JWT access token.

    The token must be sent as ``Authorization: Bearer <token>`` on all
    protected endpoints.  It is stored in Redis for the duration of its
    lifetime, so logout invalidates it immediately.
    """
    user: User | None = db.query(User).filter(User.username == form_data.username).first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        logger.warning("Failed login attempt", extra={"username": form_data.username})
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        logger.warning("Login attempt for inactive account", extra={"username": user.username})
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")

    settings = get_config()
    token, jti = create_access_token(user.username)
    store_token(jti, user.username, ttl_seconds=settings.access_token_expire_minutes * 60)

    logger.info("User logged in", extra={"username": user.username})
    return Token(access_token=token, token_type="bearer")


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    token: str = Depends(oauth2_scheme),
    _current_user: User = Depends(get_current_user),
):
    """Revoke the current access token.

    The JTI is deleted from Redis, making the token immediately invalid
    even though its JWT signature would still pass cryptographic verification.
    """
    payload = decode_token(token)
    if payload and (jti := payload.get("jti")):
        revoke_token(jti)
    logger.info("User logged out", extra={"username": _current_user.username})
