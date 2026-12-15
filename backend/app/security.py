"""Password hashing and JWT session tokens."""
import os
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import ExpiredSignatureError, JWTError, jwt
from sqlalchemy.orm import Session

from .database import get_db
from .models import User

SECRET_KEY = os.getenv("SEWSMART_SECRET", "dev-secret-change-me")
ALGORITHM = "HS256"
ACCESS_MINUTES = int(os.getenv("SEWSMART_ACCESS_MINUTES", "30"))
REFRESH_DAYS = 7

bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


def _encode(user: User, kind: str, lifetime: timedelta) -> str:
    exp = datetime.now(timezone.utc) + lifetime
    return jwt.encode({"sub": str(user.id), "role": user.role, "type": kind, "exp": exp}, SECRET_KEY,
                      algorithm=ALGORITHM)


def create_token(user: User) -> str:
    # SS-11: access tokens now expire (v1.0 tokens had no "exp" claim).
    return _encode(user, "access", timedelta(minutes=ACCESS_MINUTES))


def create_refresh_token(user: User) -> str:
    return _encode(user, "refresh", timedelta(days=REFRESH_DAYS))


def decode_token(token: str, kind: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={"require_exp": True})
    except ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload.get("type") != kind:
        raise HTTPException(status_code=401, detail="Invalid token")
    return payload


def current_user(creds: HTTPAuthorizationCredentials = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if creds is None:
        raise HTTPException(status_code=401, detail="Not logged in")
    payload = decode_token(creds.credentials, "access")
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def require_role(role: str):
    def checker(user: User = Depends(current_user)) -> User:
        if user.role != role:
            raise HTTPException(status_code=403, detail=f"Only a {role} can do this")
        return user
    return checker
