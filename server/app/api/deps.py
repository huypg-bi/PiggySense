from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import UnauthorizedError
from app.core.security import decode_access_token
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

DB = Annotated[Session, Depends(get_db)]


def get_current_user(db: DB, token: Annotated[str, Depends(oauth2_scheme)]) -> User:
    user_id = decode_access_token(token)
    user = None
    if user_id is not None:
        with db.begin():
            user = db.get(User, user_id)
    if user is None:
        raise UnauthorizedError("Phiên đăng nhập không hợp lệ hoặc đã hết hạn")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
