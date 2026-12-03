from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError

from app.api.deps import DB
from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.errors import AppError

app = FastAPI(title="PiggySense API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)


def _error(status_code: int, detail: str) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if status_code == 401 else None
    return JSONResponse({"detail": detail}, status_code=status_code, headers=headers)


@app.exception_handler(AppError)
def handle_app_error(_: Request, error: AppError):
    return _error(error.status_code, error.detail)


@app.exception_handler(IntegrityError)
def handle_integrity_error(_: Request, __: IntegrityError):
    return _error(409, "Dữ liệu bị xung đột, vui lòng thử lại")


@app.exception_handler(DataError)
def handle_data_error(_: Request, __: DataError):
    return _error(422, "Giá trị vượt quá giới hạn cho phép")


@app.get("/health", tags=["health"])
def health(db: DB):
    with db.begin():
        db.execute(text("SELECT 1"))
    return {"status": "ok"}


app.include_router(api_router, prefix="/api/v1")
