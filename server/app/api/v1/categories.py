from fastapi import APIRouter

from app.api.deps import DB, CurrentUser
from app.models.enums import CategoryType
from app.schemas.category import CategoryCreate, CategoryOut, CategoryUpdate
from app.services import categories as service

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
def list_categories(user: CurrentUser, db: DB, type: CategoryType | None = None):
    return service.list_categories(db, user.id, type)


@router.post("", response_model=CategoryOut, status_code=201)
def create_category(data: CategoryCreate, user: CurrentUser, db: DB):
    return service.create_category(db, user.id, data)


@router.patch("/{category_id}", response_model=CategoryOut)
def update_category(category_id: int, patch: CategoryUpdate, user: CurrentUser, db: DB):
    return service.update_category(db, user.id, category_id, patch)


@router.delete("/{category_id}", status_code=204)
def delete_category(category_id: int, user: CurrentUser, db: DB):
    service.delete_category(db, user.id, category_id)
