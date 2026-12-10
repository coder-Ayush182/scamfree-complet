from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, extract
from typing import List
from datetime import datetime, timezone

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.scan import Scan, RiskLabel
from app.models.user import User
from app.schemas.schemas import DashboardStats, MonthlyTrend, RecentScan

router = APIRouter()
SCAM_LABELS = (RiskLabel.high, RiskLabel.critical, RiskLabel.medium)


@router.get("/stats", response_model=DashboardStats)
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    base_query = db.query(Scan).filter(Scan.user_id == current_user.id)

    total = base_query.count()
    scam_query = base_query.filter(Scan.risk_label.in_(SCAM_LABELS))
    scam_count = scam_query.count()
    safe_count = base_query.filter(
        Scan.risk_label.in_([RiskLabel.safe, RiskLabel.low])
    ).count()

    # By type
    type_counts = (
        base_query
        .with_entities(Scan.input_type, func.count(Scan.id))
        .group_by(Scan.input_type)
        .all()
    )
    by_type = {t.value: c for t, c in type_counts}

    # Most common scam type (among high-risk scans)
    scam_type_count = func.count(Scan.id)
    most_common = (
        scam_query.with_entities(Scan.input_type)
        .group_by(Scan.input_type)
        .order_by(scam_type_count.desc(), Scan.input_type)
        .limit(1)
        .scalar()
    )

    return DashboardStats(
        total_scans=total,
        scam_count=scam_count,
        safe_count=safe_count,
        scam_rate=round(scam_count / total * 100, 1) if total > 0 else 0.0,
        by_type=by_type,
        most_common_scam_type=most_common.value if most_common else None,
    )


@router.get("/trend", response_model=List[MonthlyTrend])
def get_trend(
    months: int = Query(default=12, ge=1, le=24),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)
    first_month = now.year * 12 + now.month - months
    year, month = divmod(first_month, 12)
    since = datetime(year, month + 1, 1, tzinfo=timezone.utc)

    rows = (
        db.query(
            extract("year", Scan.created_at).label("year"),
            extract("month", Scan.created_at).label("month"),
            Scan.risk_label,
            func.count(Scan.id).label("cnt"),
        )
        .filter(Scan.user_id == current_user.id, Scan.created_at >= since)
        .group_by("year", "month", Scan.risk_label)
        .order_by("year", "month")
        .all()
    )

    # Aggregate by month
    monthly: dict = {}
    for year, month, label, cnt in rows:
        key = f"{int(year)}-{int(month):02d}"
        if key not in monthly:
            monthly[key] = {"scam_count": 0, "safe_count": 0}
        if label in SCAM_LABELS:
            monthly[key]["scam_count"] += cnt
        else:
            monthly[key]["safe_count"] += cnt

    return [
        MonthlyTrend(month=k, scam_count=v["scam_count"], safe_count=v["safe_count"])
        for k, v in sorted(monthly.items())
    ]


@router.get("/recent", response_model=List[RecentScan])
def get_recent(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    scans = (
        db.query(Scan)
        .filter(Scan.user_id == current_user.id)
        .order_by(Scan.created_at.desc(), Scan.id.desc())
        .limit(limit)
        .all()
    )

    results = []
    for scan in scans:
        preview = (scan.raw_input or "")[:80].replace("\n", " ")
        created_at = scan.created_at
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        results.append(RecentScan(
            id=scan.id,
            input_type=scan.input_type,
            preview=preview,
            risk_score=scan.risk_score,
            risk_label=scan.risk_label,
            created_at=created_at,
        ))
    return results
