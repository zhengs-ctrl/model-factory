"""FastAPI 入口"""

import urllib3
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from minio import Minio
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.config import settings
from app.api.v1.router import api_router

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# CORS
origins = [o.strip() for o in settings.ALLOWED_ORIGINS.split(",")] if settings.ALLOWED_ORIGINS != "*" else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


BASE_MODEL_SEEDS = [
    {
        "name": "yolov8n",
        "display_name": "YOLOv8 Nano",
        "architecture": "yolov8",
        "size_params": "3.2M",
        "pretrained_source": "coco",
        "task_types": ["Detection"],
        "description": "默认轻量检测模型",
        "is_available": True,
    },
    {
        "name": "yolov8s",
        "display_name": "YOLOv8 Small",
        "architecture": "yolov8",
        "size_params": "11.2M",
        "pretrained_source": "coco",
        "task_types": ["Detection"],
        "description": "默认小型检测模型",
        "is_available": True,
    },
    {
        "name": "yolo26n",
        "display_name": "YOLO26 Nano",
        "architecture": "yolo26",
        "size_params": "3.2M",
        "pretrained_source": "coco",
        "task_types": ["Detection"],
        "description": "基于本地 Ultralytics YOLO26 代码训练的轻量检测模型",
        "is_available": True,
    },
    {
        "name": "yolo26s",
        "display_name": "YOLO26 Small",
        "architecture": "yolo26",
        "size_params": "11.2M",
        "pretrained_source": "coco",
        "task_types": ["Detection"],
        "description": "基于本地 Ultralytics YOLO26 代码训练的小型检测模型",
        "is_available": True,
    },
    {
        "name": "yolo26m",
        "display_name": "YOLO26 Medium",
        "architecture": "yolo26",
        "size_params": "25.9M",
        "pretrained_source": "coco",
        "task_types": ["Detection"],
        "description": "基于本地 Ultralytics YOLO26 代码训练的中型检测模型",
        "is_available": True,
    },
    {
        "name": "yolo26l",
        "display_name": "YOLO26 Large",
        "architecture": "yolo26",
        "size_params": "43.7M",
        "pretrained_source": "coco",
        "task_types": ["Detection"],
        "description": "基于本地 Ultralytics YOLO26 代码训练的大型检测模型",
        "is_available": True,
    },
    {
        "name": "yolo26x",
        "display_name": "YOLO26 XLarge",
        "architecture": "yolo26",
        "size_params": "68.2M",
        "pretrained_source": "coco",
        "task_types": ["Detection"],
        "description": "基于本地 Ultralytics YOLO26 代码训练的超大检测模型",
        "is_available": True,
    },
]


@app.get("/health")
def health():
    return {"status": "ok"}


def ensure_base_models(db: Session, BaseModel) -> None:
    """按名称幂等初始化基础模型目录。"""
    existing = {
        row.name: row
        for row in db.query(BaseModel).all()
    }
    for item in BASE_MODEL_SEEDS:
        model = existing.get(item["name"])
        if model is None:
            db.add(BaseModel(**item))
            continue
        for key, value in item.items():
            setattr(model, key, value)


def _default_task_auto_tune_config() -> dict:
    def channel_config(training_mode: str) -> dict:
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
            "training_mode": training_mode,
            "init_source_type": "base_model",
            "init_source_trial_id": None,
            "teacher_source_type": "project_best",
            "teacher_base_model_id": None,
            "teacher_trial_id": None,
            "distill_config": {},
        }

    return {
        "standard": channel_config("standard"),
        "distill": channel_config("distill"),
    }


def _default_task_auto_tune_state() -> dict:
    def channel_state() -> dict:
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

    return {
        "standard": channel_state(),
        "distill": channel_state(),
    }


def ensure_training_tasks(db: Session, Project, Dataset, DatasetVersion, BaseModel, TrainingTask, TrainingPlan) -> None:
    """历史数据升级到 task 维度。"""
    preferred_base_model = db.query(BaseModel).filter(BaseModel.name == "yolo26m").first()
    fallback_base_model = preferred_base_model or db.query(BaseModel).order_by(BaseModel.id.asc()).first()

    project_rows = db.query(Project).order_by(Project.id.asc()).all()
    for project in project_rows:
        existing_tasks = (
            db.query(TrainingTask)
            .filter(TrainingTask.project_id == project.id)
            .order_by(TrainingTask.id.asc())
            .all()
        )
        task_ids = {int(task.id) for task in existing_tasks if task.id is not None}
        plan_rows = (
            db.query(TrainingPlan)
            .filter(TrainingPlan.project_id == project.id)
            .order_by(TrainingPlan.created_at.asc().nullsfirst(), TrainingPlan.id.asc())
            .all()
        )

        for task in existing_tasks:
            if task.auto_tune_config is None:
                task.auto_tune_config = _default_task_auto_tune_config()
            if task.auto_tune_state is None:
                task.auto_tune_state = _default_task_auto_tune_state()

        default_task = existing_tasks[0] if existing_tasks else None
        project_has_dataset = db.query(Dataset).filter(Dataset.project_id == project.id).first() is not None
        if default_task is None and (plan_rows or project_has_dataset):
            seed_plan = plan_rows[0] if plan_rows else None
            latest_dataset_version = (
                db.query(DatasetVersion)
                .join(Dataset, DatasetVersion.dataset_id == Dataset.id)
                .filter(Dataset.project_id == project.id)
                .order_by(DatasetVersion.created_at.desc(), DatasetVersion.id.desc())
                .first()
            )
            dataset_version_id = (
                int(seed_plan.dataset_version_id)
                if seed_plan and seed_plan.dataset_version_id
                else (int(latest_dataset_version.id) if latest_dataset_version and latest_dataset_version.id else None)
            )
            base_model_id = (
                int(seed_plan.base_model_id)
                if seed_plan and seed_plan.base_model_id
                else (int(fallback_base_model.id) if fallback_base_model and fallback_base_model.id else None)
            )
            if dataset_version_id and base_model_id:
                default_task = TrainingTask(
                    project_id=int(project.id),
                    name=f"{project.name} 默认任务",
                    description="系统自动为历史训练计划补齐的默认任务",
                    status="active",
                    dataset_version_id=dataset_version_id,
                    base_model_id=base_model_id,
                    auto_tune_config=_default_task_auto_tune_config(),
                    auto_tune_state=_default_task_auto_tune_state(),
                )
                db.add(default_task)
                db.flush()
                existing_tasks.append(default_task)
                task_ids.add(int(default_task.id))

        if not existing_tasks:
            continue

        task_target_id = int(existing_tasks[0].id)
        for plan in plan_rows:
            if not plan.task_id or int(plan.task_id) not in task_ids:
                plan.task_id = task_target_id


def ensure_reports(db: Session, Report, Trial, TrainingPlan, TrainingTask) -> None:
    report_rows = (
        db.query(Report)
        .order_by(Report.id.asc())
        .all()
    )
    if not report_rows:
        return

    trial_ids = sorted({
        int(trial_id)
        for report in report_rows
        for trial_id in (report.trial_ids or [])
        if trial_id is not None
    })
    if not trial_ids:
        return

    trial_rows = db.query(Trial).filter(Trial.id.in_(trial_ids)).all()
    trials_by_id = {int(item.id): item for item in trial_rows if item.id is not None}

    plan_ids = sorted({
        int(item.plan_id)
        for item in trial_rows
        if item.plan_id is not None
    })
    plan_rows = db.query(TrainingPlan).filter(TrainingPlan.id.in_(plan_ids)).all() if plan_ids else []
    plans_by_id = {int(item.id): item for item in plan_rows if item.id is not None}

    task_ids = sorted({
        int(item.task_id)
        for item in plan_rows
        if item.task_id is not None
    })
    task_rows = db.query(TrainingTask).filter(TrainingTask.id.in_(task_ids)).all() if task_ids else []
    tasks_by_id = {int(item.id): item for item in task_rows if item.id is not None}

    def _metric(value) -> float:
        try:
            return float(value) if value is not None else -1.0
        except (TypeError, ValueError):
            return -1.0

    for report in report_rows:
        report_trials = [
            trials_by_id[int(trial_id)]
            for trial_id in (report.trial_ids or [])
            if int(trial_id) in trials_by_id
        ]
        if not report_trials:
            if report.summary_json is None:
                report.summary_json = {}
            continue

        report_task_ids = {
            int(plan.task_id)
            for trial in report_trials
            for plan in [plans_by_id.get(int(trial.plan_id))]
            if plan and plan.task_id is not None
        }
        if len(report_task_ids) == 1:
            task_id = next(iter(report_task_ids))
            report.task_id = task_id
            task = tasks_by_id.get(task_id)
            if task:
                report.task_name_snapshot = task.name

        if isinstance(report.summary_json, dict) and report.summary_json:
            continue

        completed_trials = [trial for trial in report_trials if trial.status == "completed"]
        ranked_trials = sorted(
            completed_trials or report_trials,
            key=lambda item: (_metric(item.map50), _metric(item.map50_95), int(item.id or 0)),
            reverse=True,
        )
        best_trial = ranked_trials[0] if ranked_trials else None
        report.summary_json = {
            "trial_count": len(report_trials),
            "completed_trial_count": len(completed_trials),
            "best_trial_id": int(best_trial.id) if best_trial and best_trial.id is not None else None,
            "best_trial_label": (best_trial.exp_no or f"Trial #{best_trial.id}") if best_trial else "",
            "best_map50": float(best_trial.map50) if best_trial and best_trial.map50 is not None else None,
            "ranking_rows": [],
            "recommendation": "" if not best_trial else f"建议优先关注 {best_trial.exp_no or f'Trial #{best_trial.id}'}。",
        }


def _load_existing_columns(engine, table_names: set[str]) -> dict[str, set[str]]:
    inspector = inspect(engine)
    columns_by_table: dict[str, set[str]] = {}
    for table_name in table_names:
        if inspector.has_table(table_name):
            columns_by_table[table_name] = {str(item["name"]) for item in inspector.get_columns(table_name)}
    return columns_by_table


def _table_has_matching_rows(conn, table_name: str, predicate: str) -> bool:
    sql = text(f"SELECT 1 FROM {table_name} WHERE {predicate} LIMIT 1")
    return conn.execute(sql).scalar() is not None


def migrate_runtime_columns(engine) -> None:
    default_gpu_json = "[" + ",".join(str(gpu_id) for gpu_id in (settings.GPU_IDS[:1] or [0])) + "]"
    alter_statements = [
        ("training_plans", "task_id", "ALTER TABLE training_plans ADD COLUMN task_id BIGINT"),
        ("training_plans", "gpu_ids", "ALTER TABLE training_plans ADD COLUMN gpu_ids JSON"),
        ("training_plans", "max_parallel_trials", "ALTER TABLE training_plans ADD COLUMN max_parallel_trials INTEGER"),
        ("training_plans", "max_trials", "ALTER TABLE training_plans ADD COLUMN max_trials INTEGER"),
        ("training_plans", "max_duration_minutes", "ALTER TABLE training_plans ADD COLUMN max_duration_minutes INTEGER"),
        ("training_plans", "hybrid_state", "ALTER TABLE training_plans ADD COLUMN hybrid_state JSON"),
        ("training_plans", "started_at", "ALTER TABLE training_plans ADD COLUMN started_at TIMESTAMP NULL"),
        ("training_plans", "finished_at", "ALTER TABLE training_plans ADD COLUMN finished_at TIMESTAMP NULL"),
        ("training_plans", "source_type", "ALTER TABLE training_plans ADD COLUMN source_type VARCHAR(30)"),
        ("training_plans", "source_project_auto_tune_round", "ALTER TABLE training_plans ADD COLUMN source_project_auto_tune_round INTEGER"),
        ("training_plans", "source_plan_id", "ALTER TABLE training_plans ADD COLUMN source_plan_id BIGINT"),
        ("training_plans", "source_trial_id", "ALTER TABLE training_plans ADD COLUMN source_trial_id BIGINT"),
        ("training_plans", "training_mode", "ALTER TABLE training_plans ADD COLUMN training_mode VARCHAR(20)"),
        ("training_plans", "init_source_type", "ALTER TABLE training_plans ADD COLUMN init_source_type VARCHAR(30)"),
        ("training_plans", "init_source_trial_id", "ALTER TABLE training_plans ADD COLUMN init_source_trial_id BIGINT"),
        ("training_plans", "teacher_source_type", "ALTER TABLE training_plans ADD COLUMN teacher_source_type VARCHAR(30)"),
        ("training_plans", "teacher_base_model_id", "ALTER TABLE training_plans ADD COLUMN teacher_base_model_id BIGINT"),
        ("training_plans", "teacher_trial_id", "ALTER TABLE training_plans ADD COLUMN teacher_trial_id BIGINT"),
        ("training_plans", "freeze_mode", "ALTER TABLE training_plans ADD COLUMN freeze_mode VARCHAR(20)"),
        ("training_plans", "freeze_layers", "ALTER TABLE training_plans ADD COLUMN freeze_layers JSON"),
        ("training_plans", "distill_config", "ALTER TABLE training_plans ADD COLUMN distill_config JSON"),
        ("training_tasks", "auto_tune_config", "ALTER TABLE training_tasks ADD COLUMN auto_tune_config JSON"),
        ("training_tasks", "auto_tune_state", "ALTER TABLE training_tasks ADD COLUMN auto_tune_state JSON"),
        ("projects", "auto_tune_config", "ALTER TABLE projects ADD COLUMN auto_tune_config JSON"),
        ("projects", "auto_tune_state", "ALTER TABLE projects ADD COLUMN auto_tune_state JSON"),
        ("trials", "gpu_ids", "ALTER TABLE trials ADD COLUMN gpu_ids JSON"),
        ("trials", "world_size", "ALTER TABLE trials ADD COLUMN world_size INTEGER"),
        ("reports", "task_id", "ALTER TABLE reports ADD COLUMN task_id BIGINT"),
        ("reports", "task_name_snapshot", "ALTER TABLE reports ADD COLUMN task_name_snapshot VARCHAR(200)"),
        ("reports", "summary_json", "ALTER TABLE reports ADD COLUMN summary_json JSON"),
        ("reports", "updated_at", "ALTER TABLE reports ADD COLUMN updated_at TIMESTAMP NULL"),
        ("dataset_versions", "test_images", "ALTER TABLE dataset_versions ADD COLUMN test_images INTEGER"),
    ]
    backfill_statements = [
        ("training_plans", {"gpu_ids"}, "gpu_ids IS NULL", f"UPDATE training_plans SET gpu_ids = '{default_gpu_json}'::json WHERE gpu_ids IS NULL"),
        ("training_plans", {"max_parallel_trials"}, "max_parallel_trials IS NULL", "UPDATE training_plans SET max_parallel_trials = 1 WHERE max_parallel_trials IS NULL"),
        ("training_plans", {"hybrid_state"}, "hybrid_state IS NULL", "UPDATE training_plans SET hybrid_state = '{}'::json WHERE hybrid_state IS NULL"),
        ("training_plans", {"source_type"}, "source_type IS NULL OR source_type = ''", "UPDATE training_plans SET source_type = 'manual' WHERE source_type IS NULL OR source_type = ''"),
        ("training_plans", {"training_mode"}, "training_mode IS NULL OR training_mode = ''", "UPDATE training_plans SET training_mode = 'standard' WHERE training_mode IS NULL OR training_mode = ''"),
        ("training_plans", {"init_source_type"}, "init_source_type IS NULL OR init_source_type = ''", "UPDATE training_plans SET init_source_type = 'base_model' WHERE init_source_type IS NULL OR init_source_type = ''"),
        ("training_plans", {"freeze_mode"}, "freeze_mode IS NULL OR freeze_mode = ''", "UPDATE training_plans SET freeze_mode = 'none' WHERE freeze_mode IS NULL OR freeze_mode = ''"),
        ("training_plans", {"freeze_layers"}, "freeze_layers IS NULL", "UPDATE training_plans SET freeze_layers = '[]'::json WHERE freeze_layers IS NULL"),
        ("training_plans", {"distill_config"}, "distill_config IS NULL", "UPDATE training_plans SET distill_config = '{}'::json WHERE distill_config IS NULL"),
        ("training_tasks", {"auto_tune_config"}, "auto_tune_config IS NULL", "UPDATE training_tasks SET auto_tune_config = '{}'::json WHERE auto_tune_config IS NULL"),
        ("training_tasks", {"auto_tune_state"}, "auto_tune_state IS NULL", "UPDATE training_tasks SET auto_tune_state = '{}'::json WHERE auto_tune_state IS NULL"),
        ("projects", {"auto_tune_config"}, "auto_tune_config IS NULL", "UPDATE projects SET auto_tune_config = '{}'::json WHERE auto_tune_config IS NULL"),
        ("projects", {"auto_tune_state"}, "auto_tune_state IS NULL", "UPDATE projects SET auto_tune_state = '{}'::json WHERE auto_tune_state IS NULL"),
        ("trials", {"gpu_ids", "gpu_id"}, "gpu_ids IS NULL", "UPDATE trials SET gpu_ids = CASE WHEN gpu_id IS NULL THEN '[]'::json ELSE ('[' || gpu_id || ']')::json END WHERE gpu_ids IS NULL"),
        ("trials", {"world_size"}, "world_size IS NULL", "UPDATE trials SET world_size = 1 WHERE world_size IS NULL"),
        ("reports", {"task_name_snapshot"}, "task_name_snapshot IS NULL", "UPDATE reports SET task_name_snapshot = '' WHERE task_name_snapshot IS NULL"),
        ("reports", {"summary_json"}, "summary_json IS NULL", "UPDATE reports SET summary_json = '{}'::json WHERE summary_json IS NULL"),
        ("reports", {"updated_at", "created_at"}, "updated_at IS NULL", "UPDATE reports SET updated_at = created_at WHERE updated_at IS NULL"),
        ("dataset_versions", {"test_images"}, "test_images IS NULL", "UPDATE dataset_versions SET test_images = 0 WHERE test_images IS NULL"),
    ]
    managed_tables = {table_name for table_name, _, _ in alter_statements}
    with engine.begin() as conn:
        existing_columns = _load_existing_columns(engine, managed_tables)
        for table_name, column_name, statement in alter_statements:
            table_columns = existing_columns.setdefault(table_name, set())
            if column_name in table_columns:
                continue
            conn.execute(text(statement))
            table_columns.add(column_name)
        for table_name, required_columns, predicate, statement in backfill_statements:
            table_columns = existing_columns.get(table_name, set())
            if not required_columns.issubset(table_columns):
                continue
            if not _table_has_matching_rows(conn, table_name, predicate):
                continue
            conn.execute(text(statement))


@app.on_event("startup")
def startup():
    """启动时自动建表 + 初始化最小可用数据"""
    from app.models import User, BaseModel, Project, Dataset, DatasetVersion, QcRecord, TrainingTask, TrainingPlan, Trial, ModelArtifact, ModelRegistration, ModelScore, ModelTestTask, ModelTestResult, TrialAnalysis, Report, Release, SystemLlmConfig  # noqa: F401
    from app.models.base import Base, engine
    Base.metadata.create_all(bind=engine)
    migrate_runtime_columns(engine)

    from app.models.base import SessionLocal
    from app.utils.security import hash_password
    db = SessionLocal()
    if not db.query(User).filter(User.username == "admin").first():
        db.add(User(
            username="admin",
            email="admin@autotrain.local",
            hashed_password=hash_password("admin123"),
            role="admin",
        ))
    ensure_base_models(db, BaseModel)
    db.flush()
    ensure_training_tasks(db, Project, Dataset, DatasetVersion, BaseModel, TrainingTask, TrainingPlan)
    ensure_reports(db, Report, Trial, TrainingPlan, TrainingTask)
    db.commit()
    db.close()

    try:
        minio_client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
            http_client=urllib3.PoolManager(
                timeout=urllib3.Timeout(connect=2.0, read=3.0),
                retries=False,
            ),
        )
        if not minio_client.bucket_exists(settings.MINIO_BUCKET):
            minio_client.make_bucket(settings.MINIO_BUCKET)
    except Exception:
        pass
