"""Weekly behavioural coach. PostgreSQL computes every figure; Gemini only narrates them."""

import json
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import clock
from app.core.errors import ServiceUnavailableError
from app.models import Category, Transaction
from app.models.enums import TransactionType
from app.schemas.ai import CategoryWeek, CoachTone, WeeklyCoach, WeeklyStats
from app.services.gemini import generate_structured
from app.services.text import format_vnd

BASELINE_WEEKS = 4
ANOMALY_RATIO = Decimal("1.3")
ANOMALY_MIN_EXTRA = Decimal("100000")
ZERO = Decimal("0")
WHOLE = Decimal("1")


class Narrative(BaseModel):
    headline: str
    feedback: list[str]
    tips: list[str]


TONES = {
    CoachTone.PROFESSIONAL: "Giọng cố vấn tài chính chuyên nghiệp: điềm đạm, cụ thể, khích lệ.",
    CoachTone.ROAST: (
        "Chế độ khịa thực tế: hài hước, châm chọc thói quen chi tiêu như bạn thân, dùng tiếng "
        "Việt đời thường. Không chửi tục, không miệt thị ngoại hình, giới tính hay hoàn cảnh."
    ),
}


def _is_anomaly(this_week: Decimal, average: Decimal) -> bool:
    return this_week >= average * ANOMALY_RATIO and this_week - average >= ANOMALY_MIN_EXTRA


def weekly_stats(db: Session, user_id: int, today: date) -> WeeklyStats:
    """Last 7 days against the weekly average of the 4 weeks before. Bill payments excluded."""
    week_start = today - timedelta(days=6)
    history_start = week_start - timedelta(weeks=BASELINE_WEEKS)

    def spending(first: date, last: date) -> dict[str, tuple[Decimal, int]]:
        rows = db.execute(
            select(Category.name, func.sum(Transaction.amount), func.count())
            .join(Category, Category.id == Transaction.category_id)
            .where(
                Transaction.user_id == user_id,
                Transaction.type == TransactionType.EXPENSE,
                Transaction.recurring_bill_id.is_(None),
                Transaction.transaction_date.between(first, last),
            )
            .group_by(Category.name)
        )
        return {name: (total, count) for name, total, count in rows}

    with db.begin():
        current = spending(week_start, today)
        history = spending(history_start, week_start - timedelta(days=1))
        income = db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), ZERO)).where(
                Transaction.user_id == user_id,
                Transaction.type == TransactionType.INCOME,
                Transaction.transaction_date.between(week_start, today),
            )
        )
        first_date = db.scalar(
            select(func.min(Transaction.transaction_date)).where(Transaction.user_id == user_id)
        )

    # New users have fewer than 4 weeks of history: average over what exists.
    covered_days = (week_start - max(history_start, first_date or week_start)).days
    weeks = max(Decimal(covered_days) / 7, Decimal(1)) if covered_days > 0 else None

    categories = []
    for name in sorted(set(current) | set(history)):
        this_week = current.get(name, (ZERO, 0))[0]
        average = (
            (history.get(name, (ZERO, 0))[0] / weeks).quantize(WHOLE, ROUND_HALF_UP)
            if weeks
            else ZERO
        )
        categories.append(
            CategoryWeek(
                category_name=name,
                this_week=this_week,
                weekly_average=average,
                is_anomaly=bool(weeks) and _is_anomaly(this_week, average),
            )
        )
    categories.sort(key=lambda c: c.this_week, reverse=True)

    week_total = sum((c.this_week for c in categories), ZERO)
    average_total = sum((c.weekly_average for c in categories), ZERO)
    change = (
        ((week_total - average_total) * 100 / average_total).quantize(WHOLE, ROUND_HALF_UP)
        if average_total > 0
        else None
    )
    return WeeklyStats(
        period_start=week_start,
        period_end=today,
        week_expense=week_total,
        weekly_average_expense=average_total,
        change_percent=change,
        week_income=income,
        transaction_count=sum(count for _, count in current.values()),
        categories=categories,
    )


def _facts(stats: WeeklyStats) -> dict:
    """Pre-formatted figures, so the model copies numbers instead of calculating them."""
    return {
        "ky": f"{stats.period_start:%d/%m} - {stats.period_end:%d/%m}",
        "tong_chi_tuan": format_vnd(stats.week_expense),
        "trung_binh_tuan_truoc_do": format_vnd(stats.weekly_average_expense),
        "thay_doi_phan_tram": None if stats.change_percent is None else str(stats.change_percent),
        "thu_trong_tuan": format_vnd(stats.week_income),
        "so_giao_dich": stats.transaction_count,
        "danh_muc": [
            {
                "ten": c.category_name,
                "tuan_nay": format_vnd(c.this_week),
                "trung_binh": format_vnd(c.weekly_average),
                "bat_thuong": c.is_anomaly,
            }
            for c in stats.categories[:8]
        ],
    }


def _fallback(stats: WeeklyStats, tone: CoachTone) -> Narrative:
    """Plain templates for when the AI is unavailable."""
    roast = tone == CoachTone.ROAST
    total = format_vnd(stats.week_expense)
    headline = f"7 ngày bay mất {total}, ví khóc thét!" if roast else f"7 ngày qua bạn chi {total}"
    feedback = []
    if stats.change_percent is not None:
        direction = "cao hơn" if stats.change_percent > 0 else "thấp hơn"
        feedback.append(
            f"Mức này {direction} trung bình tuần trước đó {abs(stats.change_percent)}%."
        )
    for item in [c for c in stats.categories if c.is_anomaly][:3]:
        prefix = "Lại là" if roast else "Đáng chú ý:"
        feedback.append(
            f"{prefix} {item.category_name} với {format_vnd(item.this_week)} "
            f"(thường là {format_vnd(item.weekly_average)})."
        )
    if not feedback:
        feedback.append("Chưa thấy khoản nào bất thường so với thói quen của bạn.")
    top = stats.categories[0].category_name if stats.categories else None
    tips = [f"Đặt ngân sách tuần cho {top} và theo dõi mỗi tối."] if top else []
    tips.append("Ghi lại giao dịch ngay khi chi để số liệu chính xác.")
    return Narrative(headline=headline, feedback=feedback, tips=tips)


def weekly_coach(db: Session, user_id: int, tone: CoachTone) -> WeeklyCoach:
    stats = weekly_stats(db, user_id, clock.today())
    ai_generated = False
    narrative = _fallback(stats, tone)
    if stats.transaction_count:
        instruction = (
            "Bạn nhận xét chi tiêu 7 ngày của một người dùng bằng tiếng Việt. "
            f"{TONES[tone]} Chỉ dùng đúng các con số đã cho, tuyệt đối không tự tính hay bịa số. "
            "headline: 1 câu ngắn. feedback: 2-4 câu về điểm bất thường. tips: 2-3 hành động cụ thể."
        )
        try:
            narrative = generate_structured(
                instruction,
                [json.dumps(_facts(stats), ensure_ascii=False)],
                Narrative,
                temperature=0.9 if tone == CoachTone.ROAST else 0.3,
            )
            ai_generated = True
        except ServiceUnavailableError:
            pass
    return WeeklyCoach(
        tone=tone,
        ai_generated=ai_generated,
        headline=narrative.headline,
        feedback=narrative.feedback[:4],
        tips=narrative.tips[:3],
        stats=stats,
    )
