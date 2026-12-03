from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.schemas.auth import RegisterRequest, UserUpdate


def add_user(db: Session, data: RegisterRequest) -> User:
    """Caller holds the transaction."""
    email = data.email.lower()
    if db.scalar(select(User.id).where(User.email == email)):
        raise ConflictError("Email này đã được đăng ký")
    user = User(
        email=email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        monthly_savings_target=data.monthly_savings_target,
    )
    db.add(user)
    db.flush()
    return user


def register(db: Session, data: RegisterRequest) -> User:
    with db.begin():
        return add_user(db, data)


def login(db: Session, email: str, password: str) -> str:
    with db.begin():
        user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None or not verify_password(password, user.hashed_password):
        raise UnauthorizedError("Email hoặc mật khẩu không đúng")
    return create_access_token(user.id)


def update_profile(db: Session, user_id: int, patch: UserUpdate) -> User:
    with db.begin():
        user = db.get(User, user_id, with_for_update=True, populate_existing=True)
        for name, value in patch.changes().items():
            setattr(user, name, value)
        db.flush()
        return user
