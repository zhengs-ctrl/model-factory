"""训练实验对比 API"""

from datetime import datetime
from typing import Any, Iterable, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.models.base import get_db
from app.models.base_model import BaseModel
from app.models.dataset import Dataset, DatasetVersion
from app.models.project import Project
from app.models.training_plan import TrainingPlan, Trial
from app.models.training_task import TrainingTask
from app.schemas.common import to_iso
from app.schemas.experiment_comparison import (
    CompareProjectTasksRequest,
    CompareTaskTrialsRequest,
    ExperimentComparisonProjectTaskItem,
    ExperimentComparisonResponse,
    ExperimentComparisonRuntimeRow,
    ExperimentComparisonMetricRow,
    ExperimentComparisonParameterRow,
    ExperimentComparisonSummaryCard,
    ExperimentComparisonTaskTrialItem,
    TaskSelectionMode,
)
from app.utils.training_mode import build_plan_lineage

router = APIRouter(prefix="/experiment-comparison", tags=["实验对比"])

BASIC_PARAMS = ("epochs", "imgsz", "batch")
METRIC_FIELDS = (
    ("map50_95", "mAP50-95"),
    ("map50", "mAP50"),
    ("precision", "Precision"),
    ("recall", "Recall"),
    ("f1", "F1"),
)
RUNTIME_FIELDS = (
    ("project_name", "项目"),
    ("task_name", "任务"),
    ("plan_name", "计划"),
    ("exp_no", "Trial"),
    ("training_mode", "训练类型"),
    ("base_model_name", "基础模型"),
    ("dataset_version_label", "数据集版本"),
    ("world_size", "卡数"),
    ("gpu_ids", "GPU"),
    ("duration_sec", "训练时长"),
    ("finished_at", "完成时间"),
    ("lineage_summary", "来源"),
)


def _safe_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _trial_rank_key(trial: Trial) -> tuple[float, float, float, float, datetime, int]:
    finished_at = trial.finished_at or trial.started_at or trial.created_at or datetime.min
    return (
        float(trial.map50_95 if trial.map50_95 is not None else -1.0),
        float(trial.map50 if trial.map50 is not None else -1.0),
        float(trial.precision if trial.precision is not None else -1.0),
        float(trial.recall if trial.recall is not None else -1.0),
        finished_at,
        int(trial.id or 0),
    )


def _format_duration(seconds: Any) -> str:
    raw = _safe_float(seconds)
    if raw is None:
        return "-"
    total = int(round(raw))
    if total < 60:
        return f"{total}s"
    minutes, sec = divmod(total, 60)
    if minutes < 60:
        return f"{minutes}m {sec}s"
    hours, minute = divmod(minutes, 60)
    return f"{hours}h {minute}m"


def _format_value(value: Any) -> str:
    if value is None:
        return "-"
    if value == "":
        return "-"
    if isinstance(value, float):
        return f"{value:.4f}".rstrip("0").rstrip(".")
    if isinstance(value, list):
        return ", ".join(str(item) for item in value) if value else "-"
    if isinstance(value, dict):
        return str(value)
    return str(value)


def _dataset_version_label(version: DatasetVersion | None) -> str:
    if version is None or version.dataset is None:
        return "-"
    return f"{version.dataset.name} / {version.version}"


def _candidate_payload(
    db: Session,
    trial: Trial,
    plan: TrainingPlan,
    task: TrainingTask,
    project: Project,
    dataset_version: DatasetVersion | None,
    base_model: BaseModel | None,
) -> dict[str, Any]:
    config = dict(plan.config or {})
    config.update(trial.config or {})
    return {
        "trial_id": int(trial.id),
        "plan_id": int(plan.id),
        "task_id": int(task.id),
        "project_id": int(project.id),
        "project_name": project.name,
        "task_name": task.name,
        "plan_name": plan.name,
        "exp_no": trial.exp_no,
        "status": trial.status,
        "training_mode": plan.training_mode or "standard",
        "base_model_id": int(plan.base_model_id),
        "base_model_name": (base_model.display_name if base_model else ""),
        "dataset_version_id": int(plan.dataset_version_id),
        "dataset_version_label": _dataset_version_label(dataset_version),
        "map50": trial.map50,
        "map50_95": trial.map50_95,
        "precision": trial.precision,
        "recall": trial.recall,
        "f1": trial.f1,
        "duration_sec": trial.duration_sec,
        "gpu_ids": trial.gpu_ids or ([] if trial.gpu_id is None else [trial.gpu_id]),
        "world_size": trial.world_size or max(1, len(trial.gpu_ids or [])),
        "lineage_summary": build_plan_lineage(db, plan)["lineage_summary"],
        "config": config,
        "started_at": to_iso(trial.started_at),
        "finished_at": to_iso(trial.finished_at),
    }


def _build_selection_rows(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in items:
        rows.append(
            {
                "selection_key": item["selection_key"],
                "title": item.get("task_name") or item.get("plan_name") or item.get("exp_no") or item["selection_key"],
                "subtitle": " / ".join(
                    part for part in [item.get("plan_name"), item.get("exp_no")] if part
                ),
                "project_name": item.get("project_name", ""),
                "task_name": item.get("task_name", ""),
                "plan_name": item.get("plan_name", ""),
                "trial_id": item.get("trial_id"),
                "exp_no": item.get("exp_no", ""),
                "training_mode": item.get("training_mode", "standard"),
                "base_model_name": item.get("base_model_name", ""),
                "dataset_version_label": item.get("dataset_version_label", ""),
                "map50": item.get("map50"),
                "map50_95": item.get("map50_95"),
                "precision": item.get("precision"),
                "recall": item.get("recall"),
                "f1": item.get("f1"),
            }
        )
    return rows


def _build_metric_rows(items: list[dict[str, Any]]) -> list[ExperimentComparisonMetricRow]:
    rows: list[ExperimentComparisonMetricRow] = []
    for field, label in METRIC_FIELDS:
        values = {item["selection_key"]: item.get(field) for item in items}
        best_key: Optional[str] = None
        best_value: Optional[float] = None
        for item in items:
            current = _safe_float(item.get(field))
            if current is None:
                continue
            if best_value is None or current > best_value:
                best_value = current
                best_key = item["selection_key"]
        rows.append(ExperimentComparisonMetricRow(metric=field, label=label, values=values, best_key=best_key))
    return rows


def _parameter_keys(items: Iterable[dict[str, Any]]) -> list[str]:
    keys: list[str] = []
    seen: set[str] = set()
    for key in BASIC_PARAMS:
        seen.add(key)
        keys.append(key)
    for item in items:
        for key in (item.get("config") or {}).keys():
            if key not in seen:
                seen.add(key)
                keys.append(str(key))
    return keys


def _build_parameter_rows(items: list[dict[str, Any]]) -> list[ExperimentComparisonParameterRow]:
    rows: list[ExperimentComparisonParameterRow] = []
    for parameter in _parameter_keys(items):
        values = {
            item["selection_key"]: (item.get("config") or {}).get(parameter)
            for item in items
        }
        normalized = {_format_value(value) for value in values.values()}
        has_difference = len(normalized) > 1
        if parameter not in BASIC_PARAMS and len(items) > 1 and not has_difference:
            continue
        rows.append(
            ExperimentComparisonParameterRow(
                parameter=parameter,
                label=parameter,
                category="basic" if parameter in BASIC_PARAMS else "advanced",
                values=values,
                has_difference=has_difference,
            )
        )
    return rows


def _build_runtime_rows(items: list[dict[str, Any]]) -> list[ExperimentComparisonRuntimeRow]:
    rows: list[ExperimentComparisonRuntimeRow] = []
    for field, label in RUNTIME_FIELDS:
        values = {}
        for item in items:
            raw = item.get(field)
            if field == "duration_sec":
                values[item["selection_key"]] = _format_duration(raw)
            else:
                values[item["selection_key"]] = _format_value(raw)
        rows.append(ExperimentComparisonRuntimeRow(field=field, label=label, values=values))
    return rows


def _build_summary_cards(compare_mode: str, items: list[dict[str, Any]]) -> list[ExperimentComparisonSummaryCard]:
    if not items:
        return []
    best_map_item = max(items, key=lambda item: _safe_float(item.get("map50")) or -1.0)
    best_map95_item = max(items, key=lambda item: _safe_float(item.get("map50_95")) or -1.0)
    fastest_item = min(
        items,
        key=lambda item: (_safe_float(item.get("duration_sec")) if item.get("duration_sec") is not None else float("inf")),
    )
    mode_label = "任务内 Trial 对比" if compare_mode == "task_trials" else "项目内任务对比"
    return [
        ExperimentComparisonSummaryCard(key="mode", label="对比模式", value=mode_label, tone="info"),
        ExperimentComparisonSummaryCard(key="selected", label="已选数量", value=str(len(items)), tone="info"),
        ExperimentComparisonSummaryCard(
            key="best_map50",
            label="最高 mAP50",
            value=f"{best_map_item.get('task_name', '')} {best_map_item.get('exp_no', '')} / {_format_value(best_map_item.get('map50'))}".strip(),
            tone="success",
        ),
        ExperimentComparisonSummaryCard(
            key="best_map50_95",
            label="最高 mAP50-95",
            value=f"{best_map95_item.get('task_name', '')} {best_map95_item.get('exp_no', '')} / {_format_value(best_map95_item.get('map50_95'))}".strip(),
            tone="success",
        ),
        ExperimentComparisonSummaryCard(
            key="fastest",
            label="最快完成",
            value=f"{fastest_item.get('task_name', '')} {fastest_item.get('exp_no', '')} / {_format_duration(fastest_item.get('duration_sec'))}".strip(),
            tone="warning",
        ),
    ]


def _build_compare_response(compare_mode: str, items: list[dict[str, Any]]) -> ExperimentComparisonResponse:
    return ExperimentComparisonResponse(
        compare_mode=compare_mode,  # type: ignore[arg-type]
        total_selected=len(items),
        selection_rows=_build_selection_rows(items),
        summary_cards=_build_summary_cards(compare_mode, items),
        metric_rows=_build_metric_rows(items),
        parameter_rows=_build_parameter_rows(items),
        runtime_rows=_build_runtime_rows(items),
    )


def _load_trial_context_rows(db: Session, trials: list[Trial]) -> tuple[dict[int, TrainingPlan], dict[int, TrainingTask], dict[int, Project], dict[int, DatasetVersion], dict[int, BaseModel]]:
    plan_ids = sorted({int(trial.plan_id) for trial in trials if trial.plan_id is not None})
    plans = db.query(TrainingPlan).filter(TrainingPlan.id.in_(plan_ids)).all() if plan_ids else []
    plans_by_id = {int(plan.id): plan for plan in plans}

    task_ids = sorted({int(plan.task_id) for plan in plans if plan.task_id is not None})
    tasks = db.query(TrainingTask).filter(TrainingTask.id.in_(task_ids)).all() if task_ids else []
    tasks_by_id = {int(task.id): task for task in tasks}

    project_ids = sorted({int(plan.project_id) for plan in plans if plan.project_id is not None})
    projects = db.query(Project).filter(Project.id.in_(project_ids)).all() if project_ids else []
    projects_by_id = {int(project.id): project for project in projects}

    dataset_version_ids = sorted({int(plan.dataset_version_id) for plan in plans if plan.dataset_version_id is not None})
    dataset_versions = (
        db.query(DatasetVersion)
        .join(Dataset, DatasetVersion.dataset_id == Dataset.id)
        .filter(DatasetVersion.id.in_(dataset_version_ids))
        .all()
        if dataset_version_ids
        else []
    )
    dataset_versions_by_id = {int(version.id): version for version in dataset_versions}

    base_model_ids = sorted({int(plan.base_model_id) for plan in plans if plan.base_model_id is not None})
    base_models = db.query(BaseModel).filter(BaseModel.id.in_(base_model_ids)).all() if base_model_ids else []
    base_models_by_id = {int(model.id): model for model in base_models}

    return plans_by_id, tasks_by_id, projects_by_id, dataset_versions_by_id, base_models_by_id


def _merge_task_context(
    db: Session,
    tasks: list[TrainingTask],
    dataset_versions_by_id: dict[int, DatasetVersion],
    base_models_by_id: dict[int, BaseModel],
) -> tuple[dict[int, DatasetVersion], dict[int, BaseModel]]:
    missing_dataset_version_ids = sorted(
        {
            int(task.dataset_version_id)
            for task in tasks
            if task.dataset_version_id is not None and int(task.dataset_version_id) not in dataset_versions_by_id
        }
    )
    if missing_dataset_version_ids:
        dataset_versions = (
            db.query(DatasetVersion)
            .join(Dataset, DatasetVersion.dataset_id == Dataset.id)
            .filter(DatasetVersion.id.in_(missing_dataset_version_ids))
            .all()
        )
        for version in dataset_versions:
            dataset_versions_by_id[int(version.id)] = version

    missing_base_model_ids = sorted(
        {
            int(task.base_model_id)
            for task in tasks
            if task.base_model_id is not None and int(task.base_model_id) not in base_models_by_id
        }
    )
    if missing_base_model_ids:
        base_models = db.query(BaseModel).filter(BaseModel.id.in_(missing_base_model_ids)).all()
        for model in base_models:
            base_models_by_id[int(model.id)] = model

    return dataset_versions_by_id, base_models_by_id


def _trial_to_item(
    db: Session,
    trial: Trial,
    plans_by_id: dict[int, TrainingPlan],
    tasks_by_id: dict[int, TrainingTask],
    projects_by_id: dict[int, Project],
    dataset_versions_by_id: dict[int, DatasetVersion],
    base_models_by_id: dict[int, BaseModel],
) -> Optional[dict[str, Any]]:
    plan = plans_by_id.get(int(trial.plan_id))
    if not plan or not plan.task_id:
        return None
    task = tasks_by_id.get(int(plan.task_id))
    project = projects_by_id.get(int(plan.project_id))
    if not task or not project:
        return None
    dataset_version = dataset_versions_by_id.get(int(plan.dataset_version_id))
    base_model = base_models_by_id.get(int(plan.base_model_id))
    payload = _candidate_payload(db, trial, plan, task, project, dataset_version, base_model)
    payload["selection_key"] = f"trial:{int(trial.id)}"
    return payload


def _resolve_representative_trial(task: TrainingTask, plans: list[TrainingPlan], selection_mode: TaskSelectionMode, plan_trials: dict[int, list[Trial]]) -> Trial | None:
    completed_trials: list[Trial] = []
    for plan in plans:
        for trial in plan_trials.get(int(plan.id), []):
            if trial.status == "completed":
                completed_trials.append(trial)
    if not completed_trials:
        return None
    if selection_mode == "latest_completed":
        return max(
            completed_trials,
            key=lambda trial: (trial.finished_at or trial.started_at or trial.created_at or datetime.min, int(trial.id or 0)),
        )
    return max(completed_trials, key=_trial_rank_key)


@router.get("/task-trials", response_model=list[ExperimentComparisonTaskTrialItem])
def list_task_trials(
    task_id: int = Query(..., ge=1),
    status: str = Query("completed"),
    db: Session = Depends(get_db),
):
    task = db.query(TrainingTask).filter(TrainingTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="训练任务不存在")

    query = (
        db.query(Trial)
        .join(TrainingPlan, Trial.plan_id == TrainingPlan.id)
        .filter(TrainingPlan.task_id == task_id)
    )
    if status:
        query = query.filter(Trial.status == status)
    trials = query.order_by(Trial.finished_at.desc().nullslast(), Trial.created_at.desc(), Trial.id.desc()).all()
    plans_by_id, tasks_by_id, projects_by_id, dataset_versions_by_id, base_models_by_id = _load_trial_context_rows(db, trials)
    dataset_versions_by_id, base_models_by_id = _merge_task_context(db, [task], dataset_versions_by_id, base_models_by_id)

    items: list[ExperimentComparisonTaskTrialItem] = []
    for trial in trials:
        payload = _trial_to_item(db, trial, plans_by_id, tasks_by_id, projects_by_id, dataset_versions_by_id, base_models_by_id)
        if payload is None:
            continue
        items.append(ExperimentComparisonTaskTrialItem(**payload))
    return items


@router.post("/task-trials/compare", response_model=ExperimentComparisonResponse)
def compare_task_trials(req: CompareTaskTrialsRequest, db: Session = Depends(get_db)):
    trials = db.query(Trial).filter(Trial.id.in_(req.trial_ids)).all()
    if len(trials) != len(set(req.trial_ids)):
        raise HTTPException(status_code=404, detail="存在无效 Trial")
    plans_by_id, tasks_by_id, projects_by_id, dataset_versions_by_id, base_models_by_id = _load_trial_context_rows(db, trials)
    dataset_versions_by_id, base_models_by_id = _merge_task_context(db, list(tasks_by_id.values()), dataset_versions_by_id, base_models_by_id)

    task_ids = {
        int(plan.task_id)
        for plan in plans_by_id.values()
        if plan.task_id is not None and int(plan.id) in {int(trial.plan_id) for trial in trials}
    }
    if len(task_ids) != 1:
        raise HTTPException(status_code=400, detail="任务内 Trial 对比必须选择同一训练任务下的 Trial")

    payloads: list[dict[str, Any]] = []
    for trial in sorted(trials, key=lambda item: req.trial_ids.index(int(item.id))):
        payload = _trial_to_item(db, trial, plans_by_id, tasks_by_id, projects_by_id, dataset_versions_by_id, base_models_by_id)
        if payload is None:
            continue
        payloads.append(payload)
    return _build_compare_response("task_trials", payloads)


@router.get("/project-tasks", response_model=list[ExperimentComparisonProjectTaskItem])
def list_project_tasks(
    project_id: int = Query(..., ge=1),
    selection_mode: TaskSelectionMode = Query("best_trial"),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    tasks = (
        db.query(TrainingTask)
        .filter(TrainingTask.project_id == project_id)
        .order_by(TrainingTask.updated_at.desc(), TrainingTask.id.desc())
        .all()
    )
    if not tasks:
        return []

    task_ids = [int(task.id) for task in tasks]
    plans = db.query(TrainingPlan).filter(TrainingPlan.task_id.in_(task_ids)).all()
    plans_by_task: dict[int, list[TrainingPlan]] = {}
    for plan in plans:
        if plan.task_id is None:
            continue
        plans_by_task.setdefault(int(plan.task_id), []).append(plan)

    plan_ids = [int(plan.id) for plan in plans]
    trials = db.query(Trial).filter(Trial.plan_id.in_(plan_ids)).all() if plan_ids else []
    plan_trials: dict[int, list[Trial]] = {}
    for trial in trials:
        plan_trials.setdefault(int(trial.plan_id), []).append(trial)

    plans_by_id, tasks_by_id, projects_by_id, dataset_versions_by_id, base_models_by_id = _load_trial_context_rows(db, trials)

    items: list[ExperimentComparisonProjectTaskItem] = []
    for task in tasks:
        representative = _resolve_representative_trial(task, plans_by_task.get(int(task.id), []), selection_mode, plan_trials)
        base_model = base_models_by_id.get(int(task.base_model_id))
        dataset_version = dataset_versions_by_id.get(int(task.dataset_version_id))
        payload: dict[str, Any] = {
            "selection_key": f"task:{int(task.id)}",
            "task_id": int(task.id),
            "project_id": int(project.id),
            "project_name": project.name,
            "task_name": task.name,
            "task_status": task.status,
            "selection_mode": selection_mode,
            "base_model_id": int(task.base_model_id),
            "base_model_name": base_model.display_name if base_model else "",
            "dataset_version_id": int(task.dataset_version_id),
            "dataset_version_label": _dataset_version_label(dataset_version),
        }
        if representative is not None:
            trial_payload = _trial_to_item(db, representative, plans_by_id, tasks_by_id, projects_by_id, dataset_versions_by_id, base_models_by_id) or {}
            payload.update(trial_payload)
            payload["selection_key"] = f"task:{int(task.id)}"
        items.append(ExperimentComparisonProjectTaskItem(**payload))
    return items


@router.post("/project-tasks/compare", response_model=ExperimentComparisonResponse)
def compare_project_tasks(req: CompareProjectTasksRequest, db: Session = Depends(get_db)):
    tasks = db.query(TrainingTask).filter(TrainingTask.id.in_(req.task_ids)).all()
    if len(tasks) != len(set(req.task_ids)):
        raise HTTPException(status_code=404, detail="存在无效训练任务")
    project_ids = {int(task.project_id) for task in tasks}
    if len(project_ids) != 1:
        raise HTTPException(status_code=400, detail="项目内任务对比必须选择同一项目下的训练任务")

    task_ids = [int(task.id) for task in tasks]
    plans = db.query(TrainingPlan).filter(TrainingPlan.task_id.in_(task_ids)).all()
    plans_by_task: dict[int, list[TrainingPlan]] = {}
    for plan in plans:
        if plan.task_id is None:
            continue
        plans_by_task.setdefault(int(plan.task_id), []).append(plan)

    plan_ids = [int(plan.id) for plan in plans]
    trials = db.query(Trial).filter(Trial.plan_id.in_(plan_ids)).all() if plan_ids else []
    plan_trials: dict[int, list[Trial]] = {}
    for trial in trials:
        plan_trials.setdefault(int(trial.plan_id), []).append(trial)

    plans_by_id, tasks_by_id, projects_by_id, dataset_versions_by_id, base_models_by_id = _load_trial_context_rows(db, trials)
    project = db.query(Project).filter(Project.id == next(iter(project_ids))).first()
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    payloads: list[dict[str, Any]] = []
    for task_id in req.task_ids:
        task = next((item for item in tasks if int(item.id) == int(task_id)), None)
        if task is None:
            continue
        representative = _resolve_representative_trial(task, plans_by_task.get(int(task.id), []), req.selection_mode, plan_trials)
        base_model = base_models_by_id.get(int(task.base_model_id))
        dataset_version = dataset_versions_by_id.get(int(task.dataset_version_id))
        if representative is None:
            payloads.append(
                {
                    "selection_key": f"task:{int(task.id)}",
                    "project_name": project.name,
                    "task_name": task.name,
                    "plan_name": "-",
                    "exp_no": "-",
                    "training_mode": "-",
                    "base_model_name": base_model.display_name if base_model else "",
                    "dataset_version_label": _dataset_version_label(dataset_version),
                    "world_size": 0,
                    "gpu_ids": [],
                    "duration_sec": None,
                    "lineage_summary": "暂无 completed Trial",
                    "config": {},
                }
            )
            continue
        payload = _trial_to_item(db, representative, plans_by_id, tasks_by_id, projects_by_id, dataset_versions_by_id, base_models_by_id)
        if payload is None:
            continue
        payload["selection_key"] = f"task:{int(task.id)}"
        payloads.append(payload)
    return _build_compare_response("project_tasks", payloads)
