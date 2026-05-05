"""训练任务 API"""

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.models.base import get_db
from app.models.base_model import BaseModel
from app.models.dataset import Dataset, DatasetVersion
from app.models.project import Project
from app.models.training_plan import TrainingPlan, Trial
from app.models.training_task import TrainingTask
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse, to_iso
from app.schemas.training_task import (
    TrainingTaskAutoTuneChannelConfig,
    TrainingTaskAutoTuneChannelState,
    TrainingTaskAutoTuneConfig,
    TrainingTaskAutoTuneDecision,
    TrainingTaskAutoTuneResponse,
    TrainingTaskAutoTuneState,
    TrainingTaskAutoTuneUpdate,
    TrainingCenterProjectDetailResponse,
    TrainingCenterProjectMeta,
    TrainingCenterProjectOverviewItem,
    TrainingCenterProjectSummary,
    TrainingCenterTaskItem,
    TrainingTaskCreate,
    TrainingTaskLeaderboardEntry,
    TrainingTaskResponse,
    TrainingTaskUpdate,
)
from app.utils.training_mode import build_plan_lineage

router = APIRouter(prefix="/training-tasks", tags=["训练任务"])

VALID_TARGET_METRICS = {"map50", "map50_95", "precision", "recall"}
VALID_DATASET_POLICIES = {"latest", "baseline"}
VALID_BASELINE_MODES = {"best_trial"}
VALID_NAMING_MODES = {"family"}
AUTO_TUNE_ANALYSIS_TASK = "app.tasks.analysis.run_training_task_auto_tune"
ACTIVE_TRIAL_STATUSES = {"queued", "preparing", "ready", "training", "running", "exporting", "benchmarking", "reporting"}
AUTO_TUNE_CHANNELS = {"standard", "distill"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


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


def _normalize_auto_tune_channel(channel: str) -> str:
    normalized = str(channel or "standard").strip().lower()
    if normalized not in AUTO_TUNE_CHANNELS:
        raise HTTPException(status_code=400, detail="自动调优通道必须是 standard 或 distill")
    return normalized


def _default_auto_tune_channel_config(channel: str = "standard") -> dict[str, Any]:
    training_mode = "distill" if channel == "distill" else "standard"
    config = {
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
        "training_mode": training_mode,
        "init_source_type": "base_model",
        "init_source_trial_id": None,
        "teacher_source_type": "project_best",
        "teacher_base_model_id": None,
        "teacher_trial_id": None,
        "distill_config": {},
    }
    return config


def _default_auto_tune_config() -> dict[str, Any]:
    return {
        "standard": _default_auto_tune_channel_config("standard"),
        "distill": _default_auto_tune_channel_config("distill"),
    }


def _default_auto_tune_channel_state() -> dict[str, Any]:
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


def _default_auto_tune_state() -> dict[str, Any]:
    return {
        "standard": _default_auto_tune_channel_state(),
        "distill": _default_auto_tune_channel_state(),
    }


def _normalize_auto_tune_channel_config(raw: Any, channel: str = "standard") -> dict[str, Any]:
    config = _default_auto_tune_channel_config(channel)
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
    config["training_mode"] = "distill" if channel == "distill" else "standard"
    config["init_source_type"] = str(config.get("init_source_type") or "base_model")
    if config["init_source_type"] not in {"base_model", "trial_artifact"}:
        config["init_source_type"] = "base_model"
    config["teacher_source_type"] = str(config.get("teacher_source_type") or "project_best")
    if config["teacher_source_type"] not in {"project_best", "trial_artifact", "base_model"}:
        config["teacher_source_type"] = "project_best"
    config["init_source_trial_id"] = None if config.get("init_source_trial_id") in (None, "") else int(config["init_source_trial_id"])
    config["teacher_base_model_id"] = None if config.get("teacher_base_model_id") in (None, "") else int(config["teacher_base_model_id"])
    config["teacher_trial_id"] = None if config.get("teacher_trial_id") in (None, "") else int(config["teacher_trial_id"])
    config["distill_config"] = config.get("distill_config") if isinstance(config.get("distill_config"), dict) else {}
    return config


def _normalize_auto_tune_config(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict) and ("standard" in raw or "distill" in raw):
        return {
            "standard": _normalize_auto_tune_channel_config(raw.get("standard"), "standard"),
            "distill": _normalize_auto_tune_channel_config(raw.get("distill"), "distill"),
        }
    return {
        "standard": _normalize_auto_tune_channel_config(raw, "standard"),
        "distill": _normalize_auto_tune_channel_config(None, "distill"),
    }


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


def _normalize_auto_tune_channel_state(raw: Any) -> dict[str, Any]:
    state = _default_auto_tune_channel_state()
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


def _normalize_auto_tune_state(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict) and ("standard" in raw or "distill" in raw):
        return {
            "standard": _normalize_auto_tune_channel_state(raw.get("standard")),
            "distill": _normalize_auto_tune_channel_state(raw.get("distill")),
        }
    return {
        "standard": _normalize_auto_tune_channel_state(raw),
        "distill": _normalize_auto_tune_channel_state(None),
    }


def _channel_state_model(state: dict[str, Any]) -> TrainingTaskAutoTuneChannelState:
    return TrainingTaskAutoTuneChannelState(
        **{
            **state,
            "latest_decision": TrainingTaskAutoTuneDecision(**state["latest_decision"]) if state.get("latest_decision") else None,
            "history": [TrainingTaskAutoTuneDecision(**item) for item in state.get("history") or []],
        }
    )


def _resp(task: TrainingTask) -> TrainingTaskResponse:
    return TrainingTaskResponse(
        id=int(task.id),
        project_id=int(task.project_id),
        name=task.name,
        description=task.description or "",
        status=task.status,
        dataset_version_id=int(task.dataset_version_id),
        base_model_id=int(task.base_model_id),
        created_at=to_iso(task.created_at),
        updated_at=to_iso(task.updated_at),
    )


def _auto_tune_resp(task: TrainingTask) -> TrainingTaskAutoTuneResponse:
    config = _normalize_auto_tune_config(task.auto_tune_config)
    state = _normalize_auto_tune_state(task.auto_tune_state)
    return TrainingTaskAutoTuneResponse(
        task_id=int(task.id),
        config=TrainingTaskAutoTuneConfig(
            standard=TrainingTaskAutoTuneChannelConfig(**config["standard"]),
            distill=TrainingTaskAutoTuneChannelConfig(**config["distill"]),
        ),
        state=TrainingTaskAutoTuneState(
            standard=_channel_state_model(state["standard"]),
            distill=_channel_state_model(state["distill"]),
        ),
    )


def _validate_dataset_version(db: Session, project_id: int, dataset_version_id: int) -> DatasetVersion:
    dataset_version = (
        db.query(DatasetVersion)
        .join(Dataset, DatasetVersion.dataset_id == Dataset.id)
        .filter(DatasetVersion.id == dataset_version_id, Dataset.project_id == project_id)
        .first()
    )
    if not dataset_version:
        raise HTTPException(status_code=400, detail="数据集版本不存在或不属于当前项目")
    return dataset_version


def _validate_base_model(db: Session, base_model_id: int) -> BaseModel:
    model = db.query(BaseModel).filter(BaseModel.id == base_model_id).first()
    if not model:
        raise HTTPException(status_code=400, detail="基础模型不存在")
    return model


def _trial_rank_key(trial: Trial) -> tuple[float, datetime, int]:
    finished_at = trial.finished_at or trial.started_at or trial.created_at or datetime.min
    return (float(trial.map50 or -1.0), finished_at, int(trial.id or 0))


def _best_completed_trial(trials: list[Trial]) -> Optional[Trial]:
    completed = [trial for trial in trials if trial.status == "completed" and trial.map50 is not None]
    if not completed:
        return None
    return sorted(completed, key=_trial_rank_key, reverse=True)[0]


def _latest_trial(trials: list[Trial]) -> Optional[Trial]:
    if not trials:
        return None
    return sorted(trials, key=lambda item: item.created_at or datetime.min, reverse=True)[0]


def _task_trials(task: TrainingTask) -> list[Trial]:
    return [trial for plan in (task.training_plans or []) for trial in (plan.trials or [])]


def _project_training_summary(db: Session, project: Project) -> tuple[TrainingCenterProjectSummary, list[TrainingCenterTaskItem], list[TrainingTaskLeaderboardEntry]]:
    tasks = list(project.training_tasks or [])
    plans = [plan for task in tasks for plan in (task.training_plans or [])]
    trials = [trial for plan in plans for trial in (plan.trials or [])]
    best_project_trial = _best_completed_trial(trials)
    summary = TrainingCenterProjectSummary(
        task_count=len(tasks),
        plan_count=len(plans),
        trial_count=len(trials),
        running_trial_count=sum(1 for trial in trials if trial.status in ACTIVE_TRIAL_STATUSES),
        completed_trial_count=sum(1 for trial in trials if trial.status == "completed"),
        failed_trial_count=sum(1 for trial in trials if trial.status == "failed"),
        best_map50=best_project_trial.map50 if best_project_trial else None,
        best_map50_95=best_project_trial.map50_95 if best_project_trial else None,
        best_precision=best_project_trial.precision if best_project_trial else None,
        best_recall=best_project_trial.recall if best_project_trial else None,
    )

    task_items: list[TrainingCenterTaskItem] = []
    for task in tasks:
        task_plans = list(task.training_plans or [])
        task_trials = _task_trials(task)
        best_trial = _best_completed_trial(task_trials)
        latest_trial = _latest_trial(task_trials)
        auto_tune_config = _normalize_auto_tune_config(task.auto_tune_config)
        auto_tune_state = _normalize_auto_tune_state(task.auto_tune_state)
        auto_tune_enabled = any(bool(auto_tune_config[channel].get("enabled")) for channel in AUTO_TUNE_CHANNELS)
        active_status = next(
            (
                str(auto_tune_state[channel].get("status") or "")
                for channel in ("distill", "standard")
                if bool(auto_tune_config[channel].get("enabled")) and str(auto_tune_state[channel].get("status") or "") == "running"
            ),
            "",
        )
        auto_tune_status = active_status or "/".join(
            str(auto_tune_state[channel].get("status") or "idle")
            for channel in ("standard", "distill")
            if bool(auto_tune_config[channel].get("enabled"))
        )
        task_items.append(
            TrainingCenterTaskItem(
                id=int(task.id),
                project_id=int(task.project_id),
                name=task.name,
                description=task.description or "",
                status=task.status or "",
                dataset_version_id=int(task.dataset_version_id),
                base_model_id=int(task.base_model_id),
                plan_count=len(task_plans),
                trial_count=len(task_trials),
                running_trial_count=sum(1 for trial in task_trials if trial.status in ACTIVE_TRIAL_STATUSES),
                completed_trial_count=sum(1 for trial in task_trials if trial.status == "completed"),
                failed_trial_count=sum(1 for trial in task_trials if trial.status == "failed"),
                best_trial_id=int(best_trial.id) if best_trial else None,
                best_map50=best_trial.map50 if best_trial else None,
                best_map50_95=best_trial.map50_95 if best_trial else None,
                best_precision=best_trial.precision if best_trial else None,
                best_recall=best_trial.recall if best_trial else None,
                latest_trial_id=int(latest_trial.id) if latest_trial else None,
                latest_trial_status=latest_trial.status if latest_trial else "",
                auto_tune_enabled=auto_tune_enabled,
                auto_tune_status=auto_tune_status,
                updated_at=to_iso(task.updated_at),
            )
        )

    completed_pairs: list[tuple[Trial, TrainingPlan, TrainingTask]] = []
    task_by_id = {int(task.id): task for task in tasks}
    for plan in plans:
        task = task_by_id.get(int(plan.task_id or 0))
        if not task:
            continue
        for trial in plan.trials or []:
            if trial.status == "completed":
                completed_pairs.append((trial, plan, task))
    completed_pairs.sort(key=lambda item: _trial_rank_key(item[0]), reverse=True)

    leaderboard: list[TrainingTaskLeaderboardEntry] = []
    for index, (trial, plan, task) in enumerate(completed_pairs[:10], start=1):
        leaderboard.append(
            TrainingTaskLeaderboardEntry(
                rank=index,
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

    task_items.sort(key=lambda item: item.updated_at or "", reverse=True)
    return summary, task_items, leaderboard


@router.get("", response_model=PaginatedResponse[TrainingTaskResponse])
def list_training_tasks(
    project_id: Optional[int] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(TrainingTask)
    if project_id:
        q = q.filter(TrainingTask.project_id == project_id)
    if status:
        q = q.filter(TrainingTask.status == status)
    total = q.count()
    items = (
        q.order_by(TrainingTask.updated_at.desc(), TrainingTask.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse(total=total, page=page, page_size=page_size, items=[_resp(item) for item in items])


@router.get("/project-overview", response_model=list[TrainingCenterProjectOverviewItem])
def list_training_project_overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    projects = (
        db.query(Project)
        .options(
            selectinload(Project.training_tasks)
            .selectinload(TrainingTask.training_plans)
            .selectinload(TrainingPlan.trials)
        )
        .order_by(Project.updated_at.desc(), Project.id.desc())
        .all()
    )

    items: list[TrainingCenterProjectOverviewItem] = []
    for project in projects:
        tasks = list(project.training_tasks or [])
        plans = [plan for task in tasks for plan in (task.training_plans or [])]
        trials = [trial for plan in plans for trial in (plan.trials or [])]
        best_trial = _best_completed_trial(trials)
        items.append(
            TrainingCenterProjectOverviewItem(
                project_id=int(project.id),
                project_name=project.name,
                task_type=project.task_type or "",
                status=project.status or "",
                task_count=len(tasks),
                plan_count=len(plans),
                trial_count=len(trials),
                running_trial_count=sum(1 for trial in trials if trial.status in ACTIVE_TRIAL_STATUSES),
                completed_trial_count=sum(1 for trial in trials if trial.status == "completed"),
                failed_trial_count=sum(1 for trial in trials if trial.status == "failed"),
                best_map50=best_trial.map50 if best_trial else None,
                updated_at=to_iso(project.updated_at),
            )
        )
    return items


@router.get("/project-detail", response_model=TrainingCenterProjectDetailResponse)
def get_training_project_detail(
    project_id: int = Query(..., ge=1),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = (
        db.query(Project)
        .options(
            selectinload(Project.training_tasks)
            .selectinload(TrainingTask.training_plans)
            .selectinload(TrainingPlan.trials)
        )
        .filter(Project.id == project_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    summary, tasks, leaderboard = _project_training_summary(db, project)
    return TrainingCenterProjectDetailResponse(
        project=TrainingCenterProjectMeta(
            id=int(project.id),
            name=project.name,
            description=project.description or "",
            task_type=project.task_type or "",
            status=project.status or "",
            updated_at=to_iso(project.updated_at),
        ),
        summary=summary,
        tasks=tasks,
        leaderboard=leaderboard,
    )


@router.post("", response_model=TrainingTaskResponse, status_code=201)
def create_training_task(
    req: TrainingTaskCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    duplicate = (
        db.query(TrainingTask)
        .filter(TrainingTask.project_id == req.project_id, TrainingTask.name == req.name.strip(), TrainingTask.status != "archived")
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=400, detail="同一项目下任务名称已存在")
    _validate_dataset_version(db, req.project_id, req.dataset_version_id)
    _validate_base_model(db, req.base_model_id)
    task = TrainingTask(
        project_id=req.project_id,
        name=req.name.strip(),
        description=req.description or "",
        dataset_version_id=req.dataset_version_id,
        base_model_id=req.base_model_id,
        status="active",
        auto_tune_config=_default_auto_tune_config(),
        auto_tune_state=_default_auto_tune_state(),
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _resp(task)


@router.get("/{task_id}", response_model=TrainingTaskResponse)
def get_training_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    return _resp(task)


@router.put("/{task_id}", response_model=TrainingTaskResponse)
def update_training_task(
    task_id: int,
    req: TrainingTaskUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")

    updates = req.model_dump(exclude_none=True)
    if "name" in updates:
        updates["name"] = str(updates["name"]).strip()
        duplicate = (
            db.query(TrainingTask)
            .filter(
                TrainingTask.project_id == task.project_id,
                TrainingTask.name == updates["name"],
                TrainingTask.id != task.id,
                TrainingTask.status != "archived",
            )
            .first()
        )
        if duplicate:
            raise HTTPException(status_code=400, detail="同一项目下任务名称已存在")
    if "dataset_version_id" in updates:
        _validate_dataset_version(db, int(task.project_id), int(updates["dataset_version_id"]))
    if "base_model_id" in updates:
        _validate_base_model(db, int(updates["base_model_id"]))

    for key, value in updates.items():
        setattr(task, key, value)
    db.commit()
    db.refresh(task)
    return _resp(task)


@router.get("/{task_id}/leaderboard", response_model=list[TrainingTaskLeaderboardEntry])
def get_task_leaderboard(task_id: int, db: Session = Depends(get_db)):
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")

    trials = (
        db.query(Trial, TrainingPlan)
        .join(TrainingPlan, Trial.plan_id == TrainingPlan.id)
        .filter(TrainingPlan.task_id == task_id, Trial.status == "completed")
        .all()
    )
    ranked = sorted(
        trials,
        key=lambda item: _trial_rank_key(item[0]),
        reverse=True,
    )
    rows: list[TrainingTaskLeaderboardEntry] = []
    for index, (trial, plan) in enumerate(ranked, start=1):
        rows.append(
            TrainingTaskLeaderboardEntry(
                rank=index,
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
    return rows


@router.get("/{task_id}/auto-tune", response_model=TrainingTaskAutoTuneResponse)
def get_task_auto_tune(task_id: int, db: Session = Depends(get_db)):
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    return _auto_tune_resp(task)


@router.put("/{task_id}/auto-tune", response_model=TrainingTaskAutoTuneResponse)
def update_task_auto_tune(
    task_id: int,
    req: TrainingTaskAutoTuneUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")

    config = _normalize_auto_tune_config(task.auto_tune_config)
    updates = req.model_dump(exclude_none=True)
    legacy_updates = {
        key: value
        for key, value in updates.items()
        if key not in {"standard", "distill"} and value is not None
    }
    if legacy_updates:
        config["standard"].update(legacy_updates)
    for channel in ("standard", "distill"):
        channel_updates = updates.get(channel)
        if isinstance(channel_updates, dict):
            config[channel].update({key: value for key, value in channel_updates.items() if value is not None})
    config = _normalize_auto_tune_config(config)

    state = _normalize_auto_tune_state(task.auto_tune_state)
    for channel in ("standard", "distill"):
        channel_state = state[channel]
        if not config[channel]["enabled"] and channel_state["status"] in {"running", "idle", "failed", "completed"}:
            channel_state["status"] = "stopped"
            channel_state["last_reason"] = "已关闭任务级自动调优"
            channel_state["active_plan_id"] = None
        elif config[channel]["enabled"] and channel_state["status"] == "stopped":
            channel_state["status"] = "idle"
            channel_state["last_reason"] = "已更新任务级自动调优配置"

    task.auto_tune_config = config
    task.auto_tune_state = state
    db.commit()
    db.refresh(task)
    return _auto_tune_resp(task)


@router.post("/{task_id}/auto-tune/enable", response_model=TrainingTaskAutoTuneResponse)
def enable_task_auto_tune(
    task_id: int,
    channel: str = Query("standard"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    channel = _normalize_auto_tune_channel(channel)
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    config = _normalize_auto_tune_config(task.auto_tune_config)
    config[channel]["enabled"] = True
    state = _normalize_auto_tune_state(task.auto_tune_state)
    channel_state = _default_auto_tune_channel_state()
    channel_state["status"] = "running"
    channel_state["started_at"] = to_iso(_now())
    channel_state["last_reason"] = (
        "已启用蒸馏任务自动调优，系统将复用现有蒸馏链路持续生成后续蒸馏计划"
        if channel == "distill"
        else "已启用普通任务自动调优，系统将按当前任务历史结果持续生成后续训练"
    )
    state[channel] = channel_state
    task.auto_tune_config = config
    task.auto_tune_state = state
    db.commit()
    db.refresh(task)
    _send_task(AUTO_TUNE_ANALYSIS_TASK, {"task_id": task_id, "force": True, "channel": channel})
    return _auto_tune_resp(task)


@router.post("/{task_id}/auto-tune/disable", response_model=TrainingTaskAutoTuneResponse)
def disable_task_auto_tune(
    task_id: int,
    channel: str = Query("standard"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    channel = _normalize_auto_tune_channel(channel)
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    config = _normalize_auto_tune_config(task.auto_tune_config)
    state = _normalize_auto_tune_state(task.auto_tune_state)
    config[channel]["enabled"] = False
    state[channel]["status"] = "stopped"
    state[channel]["active_plan_id"] = None
    state[channel]["last_error"] = ""
    state[channel]["last_reason"] = "已手动关闭该通道自动调优，当前运行中的训练不会被强制终止"
    task.auto_tune_config = config
    task.auto_tune_state = state
    db.commit()
    db.refresh(task)
    return _auto_tune_resp(task)


@router.post("/{task_id}/auto-tune/run-next", response_model=MessageResponse)
def run_next_task_auto_tune(
    task_id: int,
    channel: str = Query("standard"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    channel = _normalize_auto_tune_channel(channel)
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    config = _normalize_auto_tune_config(task.auto_tune_config)
    if not config[channel]["enabled"]:
        raise HTTPException(status_code=400, detail="请先启用该通道任务级自动调优")
    state = _normalize_auto_tune_state(task.auto_tune_state)
    state[channel]["status"] = "running"
    state[channel]["last_reason"] = "已手动触发生成下一轮任务优化训练"
    state[channel]["last_error"] = ""
    task.auto_tune_state = state
    db.commit()
    _send_task(AUTO_TUNE_ANALYSIS_TASK, {"task_id": task_id, "force": True, "channel": channel})
    return MessageResponse(message="已提交任务级自动调优任务", id=task_id)


@router.get("/{task_id}/auto-tune/history", response_model=list[TrainingTaskAutoTuneDecision])
def get_task_auto_tune_history(
    task_id: int,
    channel: str = Query("standard"),
    db: Session = Depends(get_db),
):
    channel = _normalize_auto_tune_channel(channel)
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    state = _normalize_auto_tune_state(task.auto_tune_state)
    return [TrainingTaskAutoTuneDecision(**item) for item in state[channel].get("history") or []]
