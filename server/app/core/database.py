from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

engine = create_engine(
    get_settings().database_url, pool_pre_ping=True, connect_args={"connect_timeout": 10}
)

# autobegin=False: every read or write must sit inside an explicit `with db.begin():`,
# so no code path can silently run outside a transaction boundary.
SessionLocal = sessionmaker(bind=engine, autobegin=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db
