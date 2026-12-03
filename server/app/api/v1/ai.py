from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile

from app.api.deps import DB, CurrentUser
from app.schemas.ai import CoachTone, QuickLogResult, WeeklyCoach
from app.services import ai_coach, quick_log

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/quick-log", response_model=QuickLogResult)
def quick_log_endpoint(
    user: CurrentUser,
    db: DB,
    text: Annotated[str | None, Form()] = None,
    image: Annotated[UploadFile | None, File()] = None,
):
    """Read a Vietnamese sentence or a receipt photo into a pre-filled draft. Saves nothing."""
    data = image.file.read(quick_log.MAX_IMAGE_BYTES + 1) if image else None
    return quick_log.quick_log(db, user.id, text, data)


@router.get("/weekly-coach", response_model=WeeklyCoach)
def weekly_coach(user: CurrentUser, db: DB, tone: CoachTone = CoachTone.PROFESSIONAL):
    return ai_coach.weekly_coach(db, user.id, tone)
