from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import DB, CurrentUser
from app.schemas.auth import RegisterRequest, TokenOut, UserOut, UserUpdate
from app.services import auth as service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(data: RegisterRequest, db: DB):
    return service.register(db, data)


@router.post("/login", response_model=TokenOut)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DB):
    """OAuth2 password form: `username` is the email."""
    return TokenOut(access_token=service.login(db, form.username, form.password))


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(patch: UserUpdate, user: CurrentUser, db: DB):
    return service.update_profile(db, user.id, patch)
