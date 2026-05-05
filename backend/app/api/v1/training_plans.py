"""训练计划 API"""

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import settings
from app.models.base import get_db
from app.models.base_model import BaseModel
from app.models.training_plan import TrainingPlan, Trial
from app.models.model_artifact import ModelArtifact
from app.models.model_registration import ModelRegistration
from app.models.training_task import TrainingTask
from app.models.trial_analysis import TrialAnalysis
from app.models.user import User
from app.repositories.training_repo import training_plan_repo, trial_repo
from app.schemas.training_plan import (
    TrainingPlanCreate, TrainingPlanUpdate, TrainingPlanResponse, TrialResponse, LeaderboardEntry,
)
from app.schemas.trial_analysis import TrialAnalysisResponse, TrialAnalysisRecommendation
from app.schemas.common import PaginatedResponse, MessageResponse, to_iso
from app.api.deps import get_current_user
from app.utils.training_mode import build_plan_lineage, normalize_distill_config, normalize_freeze_layers

router = APIRouter(prefix="/training-plans", tags=["训练计划"])
DEFAULT_OOM_POLICY = {
    "enabled": True,
    "max_retries": 3,
    "batch_reduce_factor": 0.5,
    "min_batch": 1,
    "imgsz_reduce_step": 128,
    "min_imgsz": 320,
    "treat_cpu_fallback_as_oom": False,
}
ACTIVE_TRIAL_STATUSES = ("created", "queued", "preparing", "ready", "training", "running", "exporting", "benchmarking", "reporting")
STARTABLE_PLAN_STATUSES = ("draft", "created", "paused", "stopped", "failed")


def _default_gpu_ids() -> list[int]:
    gpu_ids = settings.GPU_IDS
    return gpu_ids[:1] if gpu_ids else [0]


def _normalize_config(config) -> dict:
    if hasattr(config, "model_dump"):
        return config.model_dump(exclude_none=True)
    return {k: v for k, v in (config or {}).items() if v is not None}


def _normalize_oom_policy(config: dict | None) -> dict:
    payload = dict(DEFAULT_OOM_POLICY)
    raw_policy = (config or {}).get("oom_policy")
    if isinstance(raw_policy, dict):
        payload.update({k: v for k, v in raw_policy.items() if v is not None})
    return payload


def _get_task(db: Session, task_id: int, project_id: int) -> TrainingTask:
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")
    if int(task.project_id) != int(project_id):
        raise HTTPException(status_code=400, detail="训练任务不属于当前项目")
    if task.status != "active":
        raise HTTPException(status_code=400, detail="当前训练任务不可用")
    return task


def _project_best_trial(db: Session, project_id: int) -> Trial | None:
    trials = (
        db.query(Trial)
        .join(TrainingPlan, Trial.plan_id == TrainingPlan.id)
        .filter(
            TrainingPlan.project_id == project_id,
            Trial.status == "completed",
        )
        .all()
    )
    ranked = [item for item in trials if item.map50 is not None]
    if ranked:
        ranked.sort(key=lambda item: (float(item.map50 or -1.0), int(item.id or 0)), reverse=True)
        return ranked[0]
    return next((item for item in trials if item.id is not None), None)


def _validate_yolo26_model(db: Session, model_id: int, field_name: str) -> BaseModel:
    model = db.query(BaseModel).filter(BaseModel.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail=f"{field_name} 对应的基础模型不存在")
    if model.architecture != "yolo26":
        raise HTTPException(status_code=400, detail="微调和蒸馏当前仅支持 YOLO26")
    return model


def _validate_trial_source(db: Session, trial_id: int, project_id: int, field_name: str) -> Trial:
    trial = db.query(Trial).filter(Trial.id == trial_id).first()
    if not trial:
        raise HTTPException(status_code=404, detail=f"{field_name} 对应的 Trial 不存在")
    plan = db.query(TrainingPlan).filter(TrainingPlan.id == trial.plan_id).first()
    if not plan or int(plan.project_id) != int(project_id):
        raise HTTPException(status_code=400, detail=f"{field_name} 必须属于当前项目")
    if trial.status != "completed":
        raise HTTPException(status_code=400, detail=f"{field_name} 必须是已完成 Trial")
    return trial


def _normalize_mode_fields(payload: dict[str, Any], db: Session, project_id: int) -> dict[str, Any]:
    training_mode = str(payload.get("training_mode") or "standard")
    payload["training_mode"] = training_mode
    payload["init_source_type"] = str(payload.get("init_source_type") or "base_model")
    payload["freeze_mode"] = str(payload.get("freeze_mode") or "none")
    payload["freeze_layers"] = normalize_freeze_layers(payload.get("freeze_layers"))
    payload["distill_config"] = normalize_distill_config(payload.get("distill_config"))

    base_model_id = int(payload["base_model_id"])
    if training_mode in {"finetune", "distill"}:
        _validate_yolo26_model(db, base_model_id, "base_model_id")

    if payload["init_source_type"] == "trial_artifact":
        source_trial_id = payload.get("init_source_trial_id")
        if source_trial_id:
            _validate_trial_source(db, int(source_trial_id), project_id, "init_source_trial_id")
    else:
        payload["init_source_trial_id"] = None

    if training_mode != "distill":
        payload["teacher_source_type"] = None
        payload["teacher_base_model_id"] = None
        payload["teacher_trial_id"] = None
        payload["distill_config"]["enabled"] = False
        return payload

    teacher_source_type = str(payload.get("teacher_source_type") or "")
    payload["teacher_source_type"] = teacher_source_type
    if teacher_source_type == "base_model":
        teacher_model_id = payload.get("teacher_base_model_id")
        if not teacher_model_id:
            raise HTTPException(status_code=400, detail="蒸馏模式必须选择 teacher 基础模型")
        _validate_yolo26_model(db, int(teacher_model_id), "teacher_base_model_id")
        payload["teacher_trial_id"] = None
    elif teacher_source_type == "trial_artifact":
        teacher_trial_id = payload.get("teacher_trial_id")
        if not teacher_trial_id:
            raise HTTPException(status_code=400, detail="蒸馏模式必须选择 teacher Trial")
        _validate_trial_source(db, int(teacher_trial_id), project_id, "teacher_trial_id")
        payload["teacher_base_model_id"] = None
    elif teacher_source_type == "project_best":
        best_trial = _project_best_trial(db, project_id)
        if not best_trial:
            raise HTTPException(status_code=400, detail="当前项目暂无可用的最佳 Trial 作为 teacher")
        payload["teacher_base_model_id"] = None
        payload["teacher_trial_id"] = None
    else:
        raise HTTPException(status_code=400, detail="蒸馏模式必须选择有效的 teacher 来源")

    payload["distill_config"]["enabled"] = True
    return payload


def _normalize_plan_payload(req: TrainingPlanCreate) -> dict:
    payload = req.model_dump(exclude_none=True)
    payload["gpu_ids"] = req.gpu_ids or _default_gpu_ids()
    payload["config"] = _normalize_config(req.config)
    payload["max_parallel_trials"] = req.max_parallel_trials or (1 if req.strategy == "single" else len(payload["gpu_ids"]))
    payload["freeze_layers"] = normalize_freeze_layers(req.freeze_layers)
    payload["distill_config"] = normalize_distill_config(req.distill_config.model_dump(exclude_none=True))
    if req.strategy == "glm_bayes_search":
        payload["max_parallel_trials"] = 1
        payload["hybrid_state"] = {
            "seed_trial_id": None,
            "base_search_space": payload.get("search_space") or {},
            "effective_search_space": payload.get("search_space") or {},
            "processed_trial_ids": [],
            "last_analysis_id": None,
            "last_adjusted_parameters": [],
            "glm_adjustment_count": 0,
            "last_glm_status": "idle",
            "last_glm_error": "",
            "last_glm_updated_at": None,
        }
    if req.strategy == "single":
        payload["search_space"] = {}
        payload["max_parallel_trials"] = 1
    return payload


def _send_task(task_name: str, args: dict):
    """发送 Celery 任务到 orchestrator。"""
    try:
        from celery import Celery
        from app.config import settings
        broker_url = settings.CELERY_BROKER_URL
        backend_url = settings.CELERY_RESULT_BACKEND
        celery_client = Celery("autotrain-backend", broker=broker_url, backend=backend_url)
        queue = "training"
        if ".export." in task_name:
            queue = "export"
        elif ".report." in task_name:
            queue = "report"
        elif ".qc." in task_name:
            queue = "qc"
        celery_client.send_task(
            task_name,
            kwargs=args,
            queue=queue,
        )
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"发送 Celery 任务失败: {e}")


def _plan_resp(db: Session, p):
    lineage = build_plan_lineage(db, p)
    return TrainingPlanResponse(
        id=p.id, project_id=p.project_id, task_id=p.task_id, name=p.name,
        dataset_version_id=p.dataset_version_id, base_model_id=p.base_model_id,
        strategy=p.strategy, training_mode=p.training_mode or "standard",
        gpu_ids=p.gpu_ids or _default_gpu_ids(),
        max_parallel_trials=p.max_parallel_trials or 1,
        status=p.status, config=p.config or {},
        oom_policy=_normalize_oom_policy(p.config or {}),
        search_space=p.search_space or {}, hybrid_state=p.hybrid_state or {}, max_trials=p.max_trials,
        max_duration_minutes=p.max_duration_minutes, completed_trials=p.completed_trials,
        total_trials=p.total_trials, best_map50=p.best_map50, best_trial_id=p.best_trial_id,
        source_type=p.source_type or "manual",
        source_project_auto_tune_round=p.source_project_auto_tune_round,
        source_plan_id=p.source_plan_id,
        source_trial_id=p.source_trial_id,
        init_source_type=p.init_source_type or "base_model",
        init_source_trial_id=p.init_source_trial_id,
        teacher_source_type=p.teacher_source_type,
        teacher_base_model_id=p.teacher_base_model_id,
        teacher_trial_id=p.teacher_trial_id,
        freeze_mode=p.freeze_mode or "none",
        freeze_layers=p.freeze_layers or [],
        distill_config=normalize_distill_config(p.distill_config),
        init_source_summary=lineage["init_source_summary"],
        teacher_source_summary=lineage["teacher_source_summary"],
        lineage_summary=lineage["lineage_summary"],
        notes=p.notes or "", created_at=to_iso(p.created_at), updated_at=to_iso(p.updated_at),
    )


def _trial_resp(db: Session, t):
    lineage = build_plan_lineage(db, t.plan)
    return TrialResponse(
        id=t.id, plan_id=t.plan_id, project_id=t.plan.project_id, task_id=t.plan.task_id, exp_no=t.exp_no, status=t.status,
        training_mode=t.plan.training_mode or "standard",
        init_source_summary=lineage["init_source_summary"],
        teacher_source_summary=lineage["teacher_source_summary"],
        lineage_summary=lineage["lineage_summary"],
        config=t.config or {}, gpu_id=t.gpu_id, gpu_ids=t.gpu_ids or ([] if t.gpu_id is None else [t.gpu_id]),
        world_size=t.world_size or max(1, len(t.gpu_ids or [])),
        map50=t.map50, map50_95=t.map50_95,
        precision=t.precision, recall=t.recall, f1=t.f1, duration_sec=t.duration_sec,
        error_message=t.error_message, started_at=to_iso(t.started_at),
        finished_at=to_iso(t.finished_at), created_at=to_iso(t.created_at),
    )


def _normalize_recommendations(items) -> list[TrialAnalysisRecommendation]:
    normalized: list[TrialAnalysisRecommendation] = []
    for item in items or []:
        if not isinstance(item, dict):
            continue
        normalized.append(TrialAnalysisRecommendation(
            parameter=str(item.get("parameter") or item.get("key") or ""),
            direction=str(item.get("direction") or ""),
            reason=str(item.get("reason") or ""),
            expected_effect=str(item.get("expected_effect") or ""),
        ))
    return normalized


def _analysis_resp(analysis: TrialAnalysis) -> TrialAnalysisResponse:
    payload = analysis.analysis_json or {}
    return TrialAnalysisResponse(
        id=analysis.id,
        trial_id=analysis.trial_id,
        plan_id=analysis.plan_id,
        project_id=analysis.project_id,
        provider=analysis.provider or "llm",
        model=analysis.model or "",
        status=analysis.status,
        summary=str(payload.get("summary") or ""),
        diagnosis=str(payload.get("diagnosis") or ""),
        confidence=str(payload.get("confidence") or ""),
        recommendations=_normalize_recommendations(payload.get("recommendations")),
        next_config=payload.get("next_config") or {},
        warnings=[str(item) for item in (payload.get("warnings") or [])],
        input_snapshot=analysis.input_snapshot or {},
        prompt_tokens=analysis.prompt_tokens or 0,
        completion_tokens=analysis.completion_tokens or 0,
        estimated_cost=float(analysis.estimated_cost or 0.0),
        error_message=analysis.error_message,
        created_at=to_iso(analysis.created_at),
        finished_at=to_iso(analysis.finished_at),
    )


@router.get("", response_model=PaginatedResponse[TrainingPlanResponse])
def list_plans(
    project_id: Optional[int] = None, task_id: Optional[int] = None, status: Optional[str] = None,
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    filters = {}
    if project_id: filters["project_id"] = project_id
    if task_id: filters["task_id"] = task_id
    if status: filters["status"] = status
    items = training_plan_repo.get_list(db, skip=skip, limit=page_size, filters=filters)
    total = training_plan_repo.count(db, filters=filters)
    return PaginatedResponse(total=total, page=page, page_size=page_size, items=[_plan_resp(db, p) for p in items])


@router.post("", response_model=TrainingPlanResponse, status_code=201)
def create_plan(req: TrainingPlanCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    payload = _normalize_plan_payload(req)
    task = _get_task(db, int(req.task_id), int(req.project_id))
    payload["project_id"] = int(task.project_id)
    payload["task_id"] = int(task.id)
    payload["dataset_version_id"] = int(task.dataset_version_id)
    payload["base_model_id"] = int(task.base_model_id)
    payload = _normalize_mode_fields(payload, db, int(req.project_id))
    p = TrainingPlan(**payload)
    db.add(p); db.commit(); db.refresh(p)
    return _plan_resp(db, p)


@router.get("/{plan_id}", response_model=TrainingPlanResponse)
def get_plan(plan_id: int, db: Session = Depends(get_db)):
    p = training_plan_repo.get_by_id(db, plan_id)
    if not p: raise HTTPException(status_code=404, detail="训练计划不存在")
    return _plan_resp(db, p)


@router.put("/{plan_id}", response_model=TrainingPlanResponse)
def update_plan(
    plan_id: int,
    req: TrainingPlanUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    p = training_plan_repo.get_by_id(db, plan_id)
    if not p:
        raise HTTPException(status_code=404, detail="训练计划不存在")
    if p.status not in ("draft", "paused", "failed"):
        raise HTTPException(status_code=400, detail="当前状态仅支持查看配置")

    updates = req.model_dump(exclude_none=True)
    if "name" in updates:
        updates["name"] = updates["name"].strip()
        if not updates["name"]:
            raise HTTPException(status_code=400, detail="计划名称不能为空")
    if "config" in updates:
        updates["config"] = _normalize_config(req.config)
    if "distill_config" in updates:
        updates["distill_config"] = normalize_distill_config(req.distill_config.model_dump(exclude_none=True))
    if "freeze_layers" in updates:
        updates["freeze_layers"] = normalize_freeze_layers(req.freeze_layers)

    merged = {
        "project_id": int(p.project_id),
        "base_model_id": int(p.base_model_id),
        "training_mode": updates.get("training_mode", p.training_mode),
        "init_source_type": updates.get("init_source_type", p.init_source_type),
        "init_source_trial_id": updates.get("init_source_trial_id", p.init_source_trial_id),
        "teacher_source_type": updates.get("teacher_source_type", p.teacher_source_type),
        "teacher_base_model_id": updates.get("teacher_base_model_id", p.teacher_base_model_id),
        "teacher_trial_id": updates.get("teacher_trial_id", p.teacher_trial_id),
        "freeze_mode": updates.get("freeze_mode", p.freeze_mode),
        "freeze_layers": updates.get("freeze_layers", p.freeze_layers),
        "distill_config": updates.get("distill_config", p.distill_config),
    }
    updates.update(_normalize_mode_fields(merged, db, int(p.project_id)))
    updates.pop("project_id", None)
    updates.pop("base_model_id", None)

    training_plan_repo.update(db, p, **updates)
    db.commit()
    db.refresh(p)
    return _plan_resp(db, p)


@router.delete("/{plan_id}", response_model=MessageResponse)
def delete_plan(plan_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = training_plan_repo.get_by_id(db, plan_id)
    if not p:
        raise HTTPException(status_code=404, detail="训练计划不存在")
    if p.status == "running":
        raise HTTPException(status_code=400, detail="运行中的训练计划不能删除，请先暂停训练")

    active_trial_count = (
        db.query(Trial)
        .filter(Trial.plan_id == plan_id, Trial.status.in_(ACTIVE_TRIAL_STATUSES))
        .count()
    )
    if active_trial_count:
        raise HTTPException(status_code=400, detail=f"该计划仍有 {active_trial_count} 个活动 Trial，请先停止后再删除")

    registered_artifact_count = (
        db.query(ModelRegistration)
        .join(ModelArtifact, ModelRegistration.artifact_id == ModelArtifact.id)
        .join(Trial, ModelArtifact.trial_id == Trial.id)
        .filter(Trial.plan_id == plan_id)
        .count()
    )
    if registered_artifact_count:
        raise HTTPException(status_code=400, detail=f"该计划已有 {registered_artifact_count} 个注册模型引用，不能删除")

    db.delete(p)
    db.commit()
    return MessageResponse(message="训练计划已删除", id=plan_id)


@router.post("/{plan_id}/clone-start", response_model=MessageResponse)
def clone_start_plan(
    plan_id: int,
    source_trial_id: Optional[int] = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    source_plan = training_plan_repo.get_by_id(db, plan_id)
    if not source_plan:
        raise HTTPException(status_code=404, detail="训练计划不存在")

    source_trial = None
    if source_trial_id:
        source_trial = db.query(Trial).filter(Trial.id == source_trial_id).first()
        if not source_trial or int(source_trial.plan_id) != int(source_plan.id):
            raise HTTPException(status_code=400, detail="来源 Trial 不属于当前计划")
        if source_trial.status in ACTIVE_TRIAL_STATUSES:
            raise HTTPException(status_code=400, detail="运行中的任务不能重试，请先停止")

    created_at = datetime.now(timezone.utc)
    cloned_plan = TrainingPlan(
        project_id=source_plan.project_id,
        task_id=source_plan.task_id,
        name=f"{source_plan.name} · 重试 {created_at.strftime('%Y%m%d-%H%M')}",
        dataset_version_id=source_plan.dataset_version_id,
        base_model_id=source_plan.base_model_id,
        strategy="single",
        status="running",
        config=deepcopy((source_trial.config if source_trial else source_plan.config) or {}),
        search_space={},
        hybrid_state={},
        gpu_ids=deepcopy((source_trial.gpu_ids if source_trial and source_trial.gpu_ids else source_plan.gpu_ids) or _default_gpu_ids()),
        max_parallel_trials=1,
        max_trials=1,
        max_duration_minutes=source_plan.max_duration_minutes,
        completed_trials=0,
        total_trials=1,
        best_map50=None,
        best_trial_id=None,
        source_type="retry",
        source_plan_id=source_plan.id,
        source_trial_id=source_trial.id if source_trial else None,
        source_project_auto_tune_round=None,
        training_mode=source_plan.training_mode or "standard",
        init_source_type=source_plan.init_source_type or "base_model",
        init_source_trial_id=source_plan.init_source_trial_id,
        teacher_source_type=source_plan.teacher_source_type,
        teacher_base_model_id=source_plan.teacher_base_model_id,
        teacher_trial_id=source_plan.teacher_trial_id,
        freeze_mode=source_plan.freeze_mode or "none",
        freeze_layers=deepcopy(source_plan.freeze_layers or []),
        distill_config=normalize_distill_config(deepcopy(source_plan.distill_config or {})),
        notes=f"来源计划 {source_plan.id}" + (f" / Trial {source_trial.id}" if source_trial else ""),
        started_at=created_at,
        finished_at=None,
    )
    db.add(cloned_plan)
    db.commit()
    db.refresh(cloned_plan)

    _send_task("app.tasks.training.start_plan", {"plan_id": cloned_plan.id})
    return MessageResponse(message="独立训练计划已创建并启动", id=cloned_plan.id)


@router.get("/{plan_id}/leaderboard", response_model=list[LeaderboardEntry])
def get_plan_leaderboard(plan_id: int, db: Session = Depends(get_db)):
    plan = training_plan_repo.get_by_id(db, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="训练计划不存在")

    trials = db.query(Trial).filter(Trial.plan_id == plan_id).all()
    trials.sort(
        key=lambda t: (
            t.map50 is None,
            -(t.map50 or -1.0),
            -(t.id or 0),
        )
    )
    items = []
    for index, trial in enumerate(trials, start=1):
        lineage = build_plan_lineage(db, plan)
        items.append(LeaderboardEntry(
            rank=index,
            trial_id=trial.id,
            exp_no=trial.exp_no,
            status=trial.status,
            training_mode=plan.training_mode or "standard",
            lineage_summary=lineage["lineage_summary"],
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
        ))
    return items


@router.get("/{plan_id}/analysis-history", response_model=list[TrialAnalysisResponse])
def get_plan_analysis_history(plan_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    plan = training_plan_repo.get_by_id(db, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="训练计划不存在")

    analyses = (
        db.query(TrialAnalysis)
        .filter(TrialAnalysis.plan_id == plan_id)
        .order_by(TrialAnalysis.created_at.desc(), TrialAnalysis.id.desc())
        .limit(100)
        .all()
    )
    return [_analysis_resp(item) for item in analyses]


@router.post("/{plan_id}/start", response_model=MessageResponse)
def start_plan(plan_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = training_plan_repo.get_by_id(db, plan_id)
    if not p: raise HTTPException(status_code=404, detail="训练计划不存在")
    if p.status not in STARTABLE_PLAN_STATUSES:
        if p.status == "running":
            active_trial_count = (
                db.query(Trial)
                .filter(Trial.plan_id == plan_id, Trial.status.in_(ACTIVE_TRIAL_STATUSES))
                .count()
            )
            if active_trial_count > 0:
                raise HTTPException(status_code=400, detail="当前状态不可启动")
        else:
            raise HTTPException(status_code=400, detail="当前状态不可启动")
    p.status = "running"
    p.finished_at = None
    db.commit()
    # 发送 Celery 任务到 orchestrator
    _send_task("app.tasks.training.start_plan", {"plan_id": plan_id})
    return MessageResponse(message="训练计划已启动", id=p.id)


@router.post("/{plan_id}/stop", response_model=MessageResponse)
def stop_plan(plan_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    p = training_plan_repo.get_by_id(db, plan_id)
    if not p: raise HTTPException(status_code=404, detail="训练计划不存在")
    if p.status != "running":
        raise HTTPException(status_code=400, detail="当前状态不可停止")
    p.status = "paused"
    db.commit()
    # 通知 orchestrator 停止
    _send_task("app.tasks.training.stop_plan", {"plan_id": plan_id})
    return MessageResponse(message="训练计划已暂停", id=p.id)


@router.post("/{plan_id}/pause", response_model=MessageResponse)
def pause_plan(plan_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return stop_plan(plan_id, db, user)
