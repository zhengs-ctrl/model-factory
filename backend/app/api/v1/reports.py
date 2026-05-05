"""报告 API"""

import logging
from pathlib import Path

from celery import Celery
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from typing import Optional

from app.config import settings
from app.api.deps import get_current_user
from app.models.base import get_db
from app.models.report import Report
from app.models.training_plan import TrainingPlan, Trial
from app.models.training_task import TrainingTask
from app.models.user import User
from app.repositories.report_repo import report_repo
from app.schemas.release import ReportCreate, ReportResponse
from app.schemas.common import PaginatedResponse, to_iso

router = APIRouter(prefix="/reports", tags=["报告"])
logger = logging.getLogger(__name__)


def _send_task(task_name: str, args: dict) -> bool:
    try:
        celery_client = Celery(
            "autotrain-backend",
            broker=settings.CELERY_BROKER_URL,
            backend=settings.CELERY_RESULT_BACKEND,
        )
        celery_client.send_task(task_name, kwargs=args, queue="report")
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("发送报告 Celery 任务失败: %s", exc)
        return False


def _resp(r: Report) -> ReportResponse:
    return ReportResponse(
        id=r.id,
        project_id=r.project_id,
        task_id=r.task_id,
        name=r.name,
        task_name_snapshot=r.task_name_snapshot or "",
        status=r.status,
        trial_ids=r.trial_ids or [],
        summary_json=r.summary_json or {},
        html_path=r.html_path,
        pdf_path=r.pdf_path,
        error_message=r.error_message,
        created_at=to_iso(r.created_at),
        updated_at=to_iso(r.updated_at),
        finished_at=to_iso(r.finished_at),
    )


@router.get("", response_model=PaginatedResponse[ReportResponse])
def list_reports(
    project_id: Optional[int] = None,
    task_id: Optional[int] = None,
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    q = db.query(Report)
    if project_id:
        q = q.filter(Report.project_id == project_id)
    if task_id:
        q = q.filter(Report.task_id == task_id)
    total = q.count()
    items = q.order_by(Report.created_at.desc()).offset(skip).limit(page_size).all()
    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        items=[_resp(r) for r in items]
    )


@router.post("", response_model=ReportResponse, status_code=201)
def create_report(req: ReportCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.query(TrainingTask).filter(TrainingTask.id == req.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    if int(task.project_id) != int(req.project_id):
        raise HTTPException(status_code=400, detail="训练任务不属于当前项目")

    trial_ids = sorted({int(item) for item in (req.trial_ids or [])})
    if not trial_ids:
        raise HTTPException(status_code=400, detail="请至少选择一个 Trial")

    trial_rows = (
        db.query(Trial)
        .join(TrainingPlan, Trial.plan_id == TrainingPlan.id)
        .filter(Trial.id.in_(trial_ids))
        .all()
    )
    if len(trial_rows) != len(trial_ids):
        raise HTTPException(status_code=400, detail="存在无效 Trial，无法生成报告")

    invalid_rows = [
        trial for trial in trial_rows
        if int(trial.plan.project_id) != int(req.project_id)
        or int(trial.plan.task_id or 0) != int(req.task_id)
    ]
    if invalid_rows:
        raise HTTPException(status_code=400, detail="报告仅支持同一训练任务下的 Trial")

    non_completed_rows = [trial for trial in trial_rows if trial.status != "completed"]
    if non_completed_rows:
        raise HTTPException(status_code=400, detail="仅支持已完成的 Trial 生成报告")

    payload = req.model_dump()
    payload["trial_ids"] = trial_ids
    payload["task_name_snapshot"] = task.name
    payload["summary_json"] = {}
    r = Report(**payload)
    r.status = "pending"
    db.add(r)
    db.commit()
    db.refresh(r)
    if not _send_task("app.tasks.report.generate_report", {"report_id": r.id}):
        r.status = "failed"
        r.error_message = "报告任务下发失败，请检查 orchestrator / Redis 服务"
        db.commit()
        db.refresh(r)
    return _resp(r)


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(report_id: int, db: Session = Depends(get_db)):
    r = report_repo.get_by_id(db, report_id)
    if not r:
        raise HTTPException(status_code=404, detail="报告不存在")
    return _resp(r)


@router.get("/{report_id}/html", response_class=HTMLResponse)
def get_report_html(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = report_repo.get_by_id(db, report_id)
    if not r:
        raise HTTPException(status_code=404, detail="报告不存在")
    if r.status != "completed" or not r.html_path:
        raise HTTPException(status_code=409, detail="报告尚未生成完成")

    path = Path(r.html_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="报告文件不存在")
    return HTMLResponse(path.read_text(encoding="utf-8"))
