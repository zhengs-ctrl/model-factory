"""模型测试中心 API"""

from __future__ import annotations

import json
import logging
import uuid
from pathlib import Path

from celery import Celery
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy.orm import Session
from typing import Optional

from app.api.deps import get_current_user
from app.config import settings
from app.models.base import get_db
from app.models.dataset import Dataset, DatasetVersion
from app.models.model_registration import ModelRegistration
from app.models.model_test import ModelTestTask, ModelTestResult
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse, to_iso
from app.schemas.model_testing import (
    ModelTestResultResponse,
    ModelTestTaskCreate,
    ModelTestTaskResponse,
    SingleImageInferenceModelResult,
    SingleImageInferenceResponse,
)

router = APIRouter(prefix="/model-tests", tags=["模型测试"])
logger = logging.getLogger(__name__)
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def _celery_client() -> Celery:
    return Celery(
        "autotrain-backend-model-testing",
        broker=settings.CELERY_BROKER_URL,
        backend=settings.CELERY_RESULT_BACKEND,
    )


def _task_response(row: ModelTestTask) -> ModelTestTaskResponse:
    return ModelTestTaskResponse(
        id=int(row.id),
        project_id=int(row.project_id),
        dataset_version_id=int(row.dataset_version_id),
        name=row.name,
        evaluation_split=row.evaluation_split,
        status=row.status,
        selected_model_registration_ids=[int(item) for item in (row.selected_model_registration_ids or [])],
        summary_json=row.summary_json or {},
        error_message=row.error_message,
        created_at=to_iso(row.created_at),
        updated_at=to_iso(row.updated_at),
        started_at=to_iso(row.started_at),
        finished_at=to_iso(row.finished_at),
    )


def _result_response(row: ModelTestResult, registration: ModelRegistration) -> ModelTestResultResponse:
    return ModelTestResultResponse(
        id=int(row.id),
        task_id=int(row.task_id),
        model_registration_id=int(row.model_registration_id),
        model_name=registration.name,
        model_version=registration.version,
        model_status=registration.status,
        trial_id=int(registration.trial_id) if registration.trial_id is not None else None,
        status=row.status,
        metrics_json=row.metrics_json or {},
        runtime_json=row.runtime_json or {},
        error_message=row.error_message,
        created_at=to_iso(row.created_at),
        updated_at=to_iso(row.updated_at),
        finished_at=to_iso(row.finished_at),
    )


def _normalize_model_ids(raw_value: str) -> list[int]:
    payload = (raw_value or "").strip()
    if not payload:
        return []
    try:
        decoded = json.loads(payload)
        if isinstance(decoded, list):
            return sorted({int(item) for item in decoded if item is not None})
    except json.JSONDecodeError:
        pass
    values = []
    for item in payload.split(","):
        text = item.strip()
        if not text:
            continue
        values.append(int(text))
    return sorted(set(values))


def _validate_dataset_version(db: Session, project_id: int, dataset_version_id: int, evaluation_split: str) -> DatasetVersion:
    version = (
        db.query(DatasetVersion)
        .join(Dataset, DatasetVersion.dataset_id == Dataset.id)
        .filter(DatasetVersion.id == dataset_version_id, Dataset.project_id == project_id)
        .first()
    )
    if not version:
        raise HTTPException(status_code=404, detail="数据集版本不存在或不属于当前项目")
    if evaluation_split == "test" and int(version.test_images or 0) <= 0:
        raise HTTPException(status_code=400, detail="当前数据集版本没有可用的 test split")
    if evaluation_split == "val" and int(version.val_images or 0) <= 0:
        raise HTTPException(status_code=400, detail="当前数据集版本没有可用的 val split")
    return version


def _load_registrations(db: Session, project_id: int, registration_ids: list[int]) -> list[ModelRegistration]:
    rows = (
        db.query(ModelRegistration)
        .filter(
            ModelRegistration.id.in_(registration_ids),
            ModelRegistration.project_id == project_id,
        )
        .all()
    )
    if len(rows) != len(set(registration_ids)):
        raise HTTPException(status_code=400, detail="部分模型不存在或不属于当前项目")
    return rows


@router.get("", response_model=PaginatedResponse[ModelTestTaskResponse])
def list_model_test_tasks(
    project_id: Optional[int] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    query = db.query(ModelTestTask)
    if project_id:
        query = query.filter(ModelTestTask.project_id == project_id)
    if status:
        query = query.filter(ModelTestTask.status == status)
    total = query.count()
    rows = (
        query.order_by(ModelTestTask.created_at.desc(), ModelTestTask.id.desc())
        .offset(skip)
        .limit(page_size)
        .all()
    )
    return PaginatedResponse(total=total, items=[_task_response(row) for row in rows], page=page, page_size=page_size)


@router.post("", response_model=ModelTestTaskResponse, status_code=201)
def create_model_test_task(
    req: ModelTestTaskCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    registration_ids = sorted({int(item) for item in req.model_registration_ids})
    if not registration_ids:
        raise HTTPException(status_code=400, detail="请至少选择一个已注册模型")

    _validate_dataset_version(db, req.project_id, req.dataset_version_id, req.evaluation_split)
    registrations = _load_registrations(db, req.project_id, registration_ids)

    task = ModelTestTask(
        project_id=req.project_id,
        dataset_version_id=req.dataset_version_id,
        name=req.name.strip(),
        evaluation_split=req.evaluation_split,
        status="pending",
        selected_model_registration_ids=registration_ids,
        summary_json={
            "requested_by": user.username,
            "model_count": len(registrations),
            "completed_count": 0,
            "failed_count": 0,
            "running_count": 0,
            "pending_count": len(registrations),
            "task_kind": str(req.task_kind or "evaluation"),
            "target_registration_id": int(req.target_registration_id) if req.target_registration_id else None,
            "dispatch_state": "pending",
            "dispatch_attempts": 0,
            "last_dispatch_at": None,
            "last_dispatch_error": "",
            "pending_reason": "await_scheduler",
            "allocated_gpu_id": None,
        },
    )
    db.add(task)
    db.flush()

    for registration in registrations:
        db.add(
            ModelTestResult(
                task_id=task.id,
                model_registration_id=registration.id,
                status="pending",
            )
        )

    db.commit()
    db.refresh(task)

    return _task_response(task)


@router.get("/{task_id}", response_model=ModelTestTaskResponse)
def get_model_test_task(task_id: int, db: Session = Depends(get_db)):
    row = db.query(ModelTestTask).filter(ModelTestTask.id == task_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="模型测试任务不存在")
    return _task_response(row)


@router.get("/{task_id}/results", response_model=list[ModelTestResultResponse])
def list_model_test_results(task_id: int, db: Session = Depends(get_db)):
    task = db.query(ModelTestTask).filter(ModelTestTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="模型测试任务不存在")
    rows = (
        db.query(ModelTestResult)
        .filter(ModelTestResult.task_id == task_id)
        .order_by(ModelTestResult.created_at.asc(), ModelTestResult.id.asc())
        .all()
    )
    registration_map = {
        int(item.id): item
        for item in db.query(ModelRegistration).filter(ModelRegistration.id.in_([row.model_registration_id for row in rows])).all()
        if item.id is not None
    }
    return [
        _result_response(row, registration_map[int(row.model_registration_id)])
        for row in rows
        if int(row.model_registration_id) in registration_map
    ]


@router.post("/single-image", response_model=SingleImageInferenceResponse)
def run_single_image_inference(
    project_id: int = Form(...),
    model_registration_ids: str = Form(...),
    confidence: float = Form(0.25),
    iou: float = Form(0.7),
    imgsz: int = Form(640),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    registration_ids = _normalize_model_ids(model_registration_ids)
    if not registration_ids:
        raise HTTPException(status_code=400, detail="请至少选择一个已注册模型")
    _load_registrations(db, project_id, registration_ids)

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="仅支持 jpg/jpeg/png/bmp/webp 图片")

    job_id = uuid.uuid4().hex
    output_dir = Path(settings.DATA_ROOT) / "model_tests" / "single" / job_id
    output_dir.mkdir(parents=True, exist_ok=True)
    image_path = output_dir / f"input{suffix or '.jpg'}"
    with image_path.open("wb") as handle:
        while chunk := file.file.read(1024 * 1024):
            handle.write(chunk)

    async_result = _celery_client().send_task(
        "app.tasks.benchmark.run_single_image_inference",
        kwargs={
            "job_id": job_id,
            "project_id": project_id,
            "model_registration_ids": registration_ids,
            "image_path": str(image_path),
            "confidence": float(confidence),
            "iou": float(iou),
            "imgsz": int(imgsz),
            "requested_by": user.username,
        },
        queue="benchmark",
    )

    try:
        payload = async_result.get(timeout=300, propagate=True)
    except Exception as exc:  # noqa: BLE001
        logger.exception("单图试用执行失败: %s", exc)
        raise HTTPException(status_code=500, detail="单图试用执行失败，请稍后重试") from exc

    if not isinstance(payload, dict):
        raise HTTPException(status_code=500, detail="单图试用返回结果格式错误")

    results = [
        SingleImageInferenceModelResult(
            model_registration_id=int(item.get("model_registration_id")),
            model_name=str(item.get("model_name") or ""),
            model_version=str(item.get("model_version") or ""),
            status=str(item.get("status") or "failed"),
            runtime_json=item.get("runtime_json") or {},
            detections=item.get("detections") or [],
            annotated_image_base64=str(item.get("annotated_image_base64") or ""),
            error_message=item.get("error_message"),
        )
        for item in (payload.get("results") or [])
    ]
    return SingleImageInferenceResponse(
        project_id=project_id,
        image_name=file.filename or image_path.name,
        image_size_bytes=int(image_path.stat().st_size if image_path.exists() else 0),
        confidence=float(confidence),
        iou=float(iou),
        imgsz=int(imgsz),
        results=results,
    )
