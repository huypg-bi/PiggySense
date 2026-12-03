from pydantic import BaseModel, ConfigDict, computed_field

from app.models.enums import CategoryType
from app.schemas.common import Color, Icon, Name, ORMModel, PatchModel


class CategoryCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    type: CategoryType
    icon: Icon = "tag"
    color: Color = "#8B8B8B"


class CategoryUpdate(PatchModel):
    # `type` is deliberately absent: changing it would corrupt existing transactions.
    name: Name | None = None
    icon: Icon | None = None
    color: Color | None = None


class CategoryOut(ORMModel):
    id: int
    user_id: int | None
    name: str
    type: CategoryType
    icon: str
    color: str

    @computed_field
    @property
    def is_system(self) -> bool:
        return self.user_id is None
