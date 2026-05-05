"""项目 API"""

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.models.base import get_db
from app.models.project import Project
from app.models.training_plan import TrainingPlan, Trial
from app.models.training_task import TrainingTask
from app.models.user import User
from app.repositories.project_repo import project_repo
from app.schemas.project import (
    ProjectAutoTuneConfig,
    ProjectAutoTuneDecision,
    ProjectAutoTuneResponse,
    ProjectAutoTuneState,
    ProjectAutoTuneUpdate,
    ProjectCreate,
    ProjectLeaderboardEntry,
    ProjectResponse,
    ProjectStatsResponse,
    ProjectUpdate,
)
from app.schemas.common import MessageResponse, PaginatedResponse, to_iso
from app.api.deps import get_current_user
from app.utils.training_mode import build_plan_lineage

router = APIRouter(prefix="/projects", tags=["项目"])

VALID_TARGET_METRICS = {"map50", "map50_95", "precision", "recall"}
VALID_DATASET_POLICIES = {"latest", "baseline"}
VALID_BASELINE_MODES = {"best_trial"}
VALID_NAMING_MODES = {"family"}
AUTO_TUNE_ANALYSIS_TASK = "app.tasks.analysis.run_project_auto_tune"


def _trial_rank_key(trial: Trial) -> tuple[float, datetime, int]:
    finished_at = trial.finished_at or trial.started_at or trial.created_at or datetime.min
    return (float(trial.map50 or -1.0), finished_at, int(trial.id or 0))


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _default_auto_tune_config() -> dict[str, Any]:
    return {
        "enabled": False,
        "target_metric": "map50",
        "max_rounds": 10,
        "max_budget_minutes": 1440,
        "no_improve_rounds": 3,
        "improvement_threshold": 0.001,
        "concurrency_limit": 1,
        "baseline_mode": "best_trial",
        "dataset_policy": "latest",
        "naming_mode": "family",
    }


def _default_auto_tune_state() -> dict[str, Any]:
    return {
        "status": "idle",
        "round": 0,
        "started_at": None,
        "last_run_at": None,
        "last_completed_at": None,
        "last_reason": "",
        "last_error": "",
        "active_plan_id": None,
        "latest_generated_plan_id": None,
        "best_trial_id": None,
        "best_map50": None,
        "baseline_plan_id": None,
        "baseline_trial_id": None,
        "latest_dataset_version_id": None,
        "current_family_name": "",
        "no_improve_rounds_count": 0,
        "last_evaluated_plan_id": None,
        "latest_decision": None,
        "history": [],
    }


def _normalize_auto_tune_config(raw: Any) -> dict[str, Any]:
    config = _default_auto_tune_config()
    if isinstance(raw, dict):
        config.update({key: value for key, value in raw.items() if key in config and value is not None})
    if config["target_metric"] not in VALID_TARGET_METRICS:
        config["target_metric"] = "map50"
    if config["dataset_policy"] not in VALID_DATASET_POLICIES:
        config["dataset_policy"] = "latest"
    if config["baseline_mode"] not in VALID_BASELINE_MODES:
        config["baseline_mode"] = "best_trial"
    if config["naming_mode"] not in VALID_NAMING_MODES:
        config["naming_mode"] = "family"
    config["enabled"] = bool(config.get("enabled"))
    config["max_rounds"] = max(1, min(int(config.get("max_rounds") or 10), 200))
    budget = config.get("max_budget_minutes")
    config["max_budget_minutes"] = None if budget in (None, "") else max(1, min(int(budget), 60 * 24 * 365))
    config["no_improve_rounds"] = max(1, min(int(config.get("no_improve_rounds") or 3), 50))
    config["improvement_threshold"] = max(0.0, min(float(config.get("improvement_threshold") or 0.001), 1.0))
    config["concurrency_limit"] = 1
    return config


def _normalize_decision(raw: Any) -> dict[str, Any]:
    payload = {
        "round": 0,
        "status": "",
        "summary": "",
        "expected_gain": "",
        "stop_reason": "",
        "warnings": [],
        "risk_notes": [],
        "recommended_config": {},
        "comparison_rows": [],
        "generated_plan_id": None,
        "baseline_plan_id": None,
        "baseline_trial_id": None,
        "created_at": None,
    }
    if isinstance(raw, dict):
        payload.update({key: raw.get(key) for key in payload.keys() if key in raw})
    payload["round"] = int(payload.get("round") or 0)
    payload["status"] = str(payload.get("status") or "")
    payload["summary"] = str(payload.get("summary") or "")
    payload["expected_gain"] = str(payload.get("expected_gain") or "")
    payload["stop_reason"] = str(payload.get("stop_reason") or "")
    payload["warnings"] = [str(item) for item in (payload.get("warnings") or []) if str(item).strip()]
    payload["risk_notes"] = [str(item) for item in (payload.get("risk_notes") or []) if str(item).strip()]
    payload["recommended_config"] = payload.get("recommended_config") if isinstance(payload.get("recommended_config"), dict) else {}
    payload["comparison_rows"] = payload.get("comparison_rows") if isinstance(payload.get("comparison_rows"), list) else []
    return payload


def _normalize_auto_tune_state(raw: Any) -> dict[str, Any]:
    state = _default_auto_tune_state()
    if isinstance(raw, dict):
        state.update({key: raw.get(key) for key in state.keys() if key in raw})
    state["status"] = str(state.get("status") or "idle")
    state["round"] = int(state.get("round") or 0)
    state["last_reason"] = str(state.get("last_reason") or "")
    state["last_error"] = str(state.get("last_error") or "")
    state["current_family_name"] = str(state.get("current_family_name") or "")
    state["no_improve_rounds_count"] = int(state.get("no_improve_rounds_count") or 0)
    state["latest_decision"] = None if not state.get("latest_decision") else _normalize_decision(state["latest_decision"])
    history_items = state.get("history") if isinstance(state.get("history"), list) else []
    state["history"] = [_normalize_decision(item) for item in history_items][-20:]
    return state


def _auto_tune_resp(project: Project) -> ProjectAutoTuneResponse:
    config = _normalize_auto_tune_config(project.auto_tune_config)
    state = _normalize_auto_tune_state(project.auto_tune_state)
    return ProjectAutoTuneResponse(
        project_id=int(project.id),
        config=ProjectAutoTuneConfig(**config),
        state=ProjectAutoTuneState(
            **{
                **state,
                "latest_decision": ProjectAutoTuneDecision(**state["latest_decision"]) if state.get("latest_decision") else None,
                "history": [ProjectAutoTuneDecision(**item) for item in state.get("history") or []],
            }
        ),
    )


def _send_task(task_name: str, args: dict[str, Any], queue: str = "analysis") -> None:
    try:
        from celery import Celery

        from app.config import settings

        celery_client = Celery(
            "autotrain-backend",
            broker=settings.CELERY_BROKER_URL,
            backend=settings.CELERY_RESULT_BACKEND,
        )
        celery_client.send_task(task_name, kwargs=args, queue=queue)
    except Exception:
        pass


@router.get("", response_model=PaginatedResponse[ProjectResponse])
def list_projects(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    filters = {}
    if status:
        filters["status"] = status

    items = project_repo.get_list(
        db,
        skip=skip,
        limit=page_size,
        filters=filters,
        keyword=keyword,
        keyword_fields=["name", "description"],
    )
    total = project_repo.count(db, filters=filters, keyword=keyword, keyword_fields=["name", "description"])

    return PaginatedResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[
            ProjectResponse(
                id=p.id,
                name=p.name,
                description=p.description or "",
                task_type=p.task_type,
                categories=p.categories or [],
                status=p.status,
                created_at=to_iso(p.created_at),
                updated_at=to_iso(p.updated_at),
            )
            for p in items
        ],
    )


@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(req: ProjectCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    existing = db.query(Project).filter(Project.name == req.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="项目名已存在")
    p = Project(**req.model_dump())
    p.auto_tune_config = _default_auto_tune_config()
    p.auto_tune_state = _default_auto_tune_state()
    db.add(p)
    db.commit()
    db.refresh(p)
    return ProjectResponse(
        id=p.id,
        name=p.name,
        description=p.description or "",
        task_type=p.task_type,
        categories=p.categories or [],
        status=p.status,
        created_at=to_iso(p.created_at),
        updated_at=to_iso(p.updated_at),
    )


@router.get("/{project_id}/leaderboard", response_model=list[ProjectLeaderboardEntry])
def get_project_leaderboard(project_id: int, db: Session = Depends(get_db)):
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    task_rows = db.query(TrainingTask).filter(TrainingTask.project_id == project_id).all()
    plan_rows = db.query(TrainingPlan).filter(TrainingPlan.project_id == project_id).all()
    if not task_rows or not plan_rows:
        return []

    tasks_by_id = {int(task.id): task for task in task_rows}
    plans_by_id = {int(plan.id): plan for plan in plan_rows}
    completed_trials = (
        db.query(Trial)
        .join(TrainingPlan, Trial.plan_id == TrainingPlan.id)
        .filter(
            TrainingPlan.project_id == project_id,
            TrainingPlan.task_id.isnot(None),
            Trial.status == "completed",
            Trial.map50.isnot(None),
        )
        .all()
    )

    best_trials_by_task: dict[int, Trial] = {}
    for trial in completed_trials:
        plan = plans_by_id.get(int(trial.plan_id))
        if not plan or not plan.task_id:
            continue
        task_id = int(plan.task_id)
        current = best_trials_by_task.get(task_id)
        if current is None or _trial_rank_key(trial) > _trial_rank_key(current):
            best_trials_by_task[task_id] = trial

    ranked_trials = sorted(best_trials_by_task.values(), key=_trial_rank_key, reverse=True)
    items: list[ProjectLeaderboardEntry] = []
    for index, trial in enumerate(ranked_trials, start=1):
        plan = plans_by_id.get(int(trial.plan_id))
        if not plan or not plan.task_id:
            continue
        task = tasks_by_id.get(int(plan.task_id))
        if not task:
            continue
        items.append(
            ProjectLeaderboardEntry(
                rank=index,
                project_id=int(project_id),
                task_id=int(task.id),
                task_name=task.name,
                plan_id=int(plan.id),
                plan_name=plan.name,
                strategy=plan.strategy,
                training_mode=plan.training_mode or "standard",
                dataset_version_id=int(plan.dataset_version_id),
                base_model_id=int(plan.base_model_id),
                trial_id=int(trial.id),
                exp_no=trial.exp_no,
                status=trial.status,
                lineage_summary=build_plan_lineage(db, plan)["lineage_summary"],
                gpu_id=trial.gpu_id,
                gpu_ids=trial.gpu_ids or ([] if trial.gpu_id is None else [trial.gpu_id]),
                world_size=trial.world_size or max(1, len(trial.gpu_ids or [])),
                map50=trial.map50,
                map50_95=trial.map50_95,
                precision=trial.precision,
                recall=trial.recall,
                duration_sec=trial.duration_sec,
                config=trial.config or {},
                started_at=to_iso(trial.started_at),
                finished_at=to_iso(trial.finished_at),
            )
        )
    return items


@router.get("/{project_id}/auto-tune", response_model=ProjectAutoTuneResponse)
def get_project_auto_tune(project_id: int, db: Session = Depends(get_db)):
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    return _auto_tune_resp(project)


@router.put("/{project_id}/auto-tune", response_model=ProjectAutoTuneResponse)
def update_project_auto_tune(
    project_id: int,
    req: ProjectAutoTuneUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    config = _normalize_auto_tune_config(project.auto_tune_config)
    config.update({key: value for key, value in req.model_dump(exclude_none=True).items() if value is not None})
    config = _normalize_auto_tune_config(config)

    state = _normalize_auto_tune_state(project.auto_tune_state)
    if not config["enabled"] and state["status"] in {"running", "idle", "failed", "completed"}:
        state["status"] = "stopped"
        state["last_reason"] = "已关闭项目级自动调优"
        state["active_plan_id"] = None
    elif config["enabled"] and state["status"] == "stopped":
        state["status"] = "idle"
        state["last_reason"] = "已更新项目级自动调优配置"

    project.auto_tune_config = config
    project.auto_tune_state = state
    db.commit()
    db.refresh(project)
    return _auto_tune_resp(project)


@router.post("/{project_id}/auto-tune/enable", response_model=ProjectAutoTuneResponse)
def enable_project_auto_tune(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    config = _normalize_auto_tune_config(project.auto_tune_config)
    config["enabled"] = True

    state = _default_auto_tune_state()
    state["status"] = "running"
    state["started_at"] = to_iso(_now())
    state["last_reason"] = "已启用项目级自动调优，系统将按项目历史结果持续生成后续训练"

    project.auto_tune_config = config
    project.auto_tune_state = state
    db.commit()
    db.refresh(project)

    _send_task(AUTO_TUNE_ANALYSIS_TASK, {"project_id": project_id, "force": True})
    return _auto_tune_resp(project)


@router.post("/{project_id}/auto-tune/disable", response_model=ProjectAutoTuneResponse)
def disable_project_auto_tune(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    config = _normalize_auto_tune_config(project.auto_tune_config)
    state = _normalize_auto_tune_state(project.auto_tune_state)
    config["enabled"] = False
    state["status"] = "stopped"
    state["active_plan_id"] = None
    state["last_error"] = ""
    state["last_reason"] = "已手动关闭项目级自动调优，当前运行中的训练不会被强制终止"

    project.auto_tune_config = config
    project.auto_tune_state = state
    db.commit()
    db.refresh(project)
    return _auto_tune_resp(project)


@router.post("/{project_id}/auto-tune/run-next", response_model=MessageResponse)
def run_next_project_auto_tune(
    project_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    config = _normalize_auto_tune_config(project.auto_tune_config)
    if not config["enabled"]:
        raise HTTPException(status_code=400, detail="请先启用项目级自动调优")

    state = _normalize_auto_tune_state(project.auto_tune_state)
    state["status"] = "running"
    state["last_reason"] = "已手动触发生成下一轮优化训练"
    state["last_error"] = ""
    project.auto_tune_state = state
    db.commit()

    _send_task(AUTO_TUNE_ANALYSIS_TASK, {"project_id": project_id, "force": True})
    return MessageResponse(message="已提交项目级自动调优任务", id=project_id)


@router.get("/{project_id}/auto-tune/history", response_model=list[ProjectAutoTuneDecision])
def get_project_auto_tune_history(project_id: int, db: Session = Depends(get_db)):
    project = project_repo.get_by_id(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")
    state = _normalize_auto_tune_state(project.auto_tune_state)
    return [ProjectAutoTuneDecision(**item) for item in state.get("history") or []]


@router.get("/{project_id}", response_model=ProjectStatsResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    p = project_repo.get_by_id(db, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="项目不存在")
    return ProjectStatsResponse(
        id=p.id,
        name=p.name,
        description=p.description or "",
        task_type=p.task_type,
        categories=p.categories or [],
        status=p.status,
        created_at=to_iso(p.created_at),
        updated_at=to_iso(p.updated_at),
        dataset_count=len(p.datasets),
        experiment_count=sum(len(tp.trials) for tp in p.training_plans),
        model_count=len(p.model_registrations),
        best_map50=max((m.map50 for m in p.model_registrations if m.map50), default=None),
    )


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    req: ProjectUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    p = project_repo.get_by_id(db, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="项目不存在")
    updates = req.model_dump(exclude_none=True)
    project_repo.update(db, p, **updates)
    db.commit()
    db.refresh(p)
    return ProjectResponse(
        id=p.id,
        name=p.name,
        description=p.description or "",
        task_type=p.task_type,
        categories=p.categories or [],
        status=p.status,
        created_at=to_iso(p.created_at),
        updated_at=to_iso(p.updated_at),
    )


@router.delete("/{project_id}", response_model=MessageResponse)
def delete_project(project_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = project_repo.get_by_id(db, project_id)
    if not p:
        raise HTTPException(status_code=404, detail="项目不存在")
    p.status = "archived"
    db.commit()
    return MessageResponse(message="项目已归档", id=project_id)
