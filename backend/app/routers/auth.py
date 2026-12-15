"""SS-1 Register and SS-2 Log in / log out."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import TailorProfile, User
from ..schemas import LoginIn, RefreshIn, RegisterIn, TokenOut
from ..security import (create_refresh_token, create_token, current_user, decode_token, hash_password,
                        verify_password)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already in use")
    user = User(name=data.name, email=data.email.lower(), password_hash=hash_password(data.password), role=data.role)
    db.add(user)
    db.flush()
    if user.role == "tailor":
        db.add(TailorProfile(user_id=user.id))
    db.commit()
    return {"id": user.id, "name": user.name, "role": user.role}


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email.lower()).first()
    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenOut(access_token=create_token(user), refresh_token=create_refresh_token(user), role=user.role,
                    name=user.name)


@router.post("/refresh", response_model=TokenOut)
def refresh(data: RefreshIn, db: Session = Depends(get_db)):
    """SS-11: swap a valid refresh token for a new access token."""
    payload = decode_token(data.refresh_token, "refresh")
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return TokenOut(access_token=create_token(user), refresh_token=create_refresh_token(user), role=user.role,
                    name=user.name)


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email, "role": user.role}


@router.post("/logout")
def logout(user: User = Depends(current_user)):
    # v1.0: the client deletes its token; the server keeps no session state.
    return {"detail": "Logged out"}
