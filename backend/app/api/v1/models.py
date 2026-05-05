"""模型产物 + 注册 + 评分 API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from typing import Optional

from app.models.base import get_db
from app.models.model_artifact import ModelArtifact
from app.models.model_registration import ModelRegistration
from app.models.model_score import ModelScore
from app.models.user import User
from app.repositories.model_repo import model_artifact_repo, model_registration_repo, model_score_repo
from app.schemas.model import (
    ModelArtifactResponse, ModelRegistrationCreate,
    ModelRegistrationResponse, ModelScoreResponse, ModelScoreSummaryResponse, ModelStatusUpdate,
)
from app.schemas.common import PaginatedResponse, MessageResponse, to_iso
from app.api.deps import get_current_user

router = APIRouter(prefix="/models", tags=["模型"])

ACCURACY_WEIGHTS = {
    "map50": 25,
    "map50_95": 25,
    "precision": 10,
    "recall": 10,
}
ENGINEERING_WEIGHTS = {
    "latency_ms": 0.45,
    "peak_memory_mb": 0.30,
    "model_size_mb": 0.25,
}
GROUP_WEIGHTS = {
    "accuracy": 70,
    "engineering": 30,
}


def _latest_score_rows(db: Session, registration_ids: list[int]) -> dict[int, ModelScore]:
    ids = [int(reg_id) for reg_id in registration_ids if reg_id]
    if not ids:
        return {}
    subquery = (
        db.query(
            ModelScore.registration_id.label("registration_id"),
            func.max(ModelScore.id).label("latest_id"),
        )
        .filter(ModelScore.registration_id.in_(ids))
        .group_by(ModelScore.registration_id)
        .subquery()
    )
    rows = (
        db.query(ModelScore)
        .join(subquery, ModelScore.id == subquery.c.latest_id)
        .all()
    )
    return {int(row.registration_id): row for row in rows}


def _serialize_score_summary(score: ModelScore | None) -> ModelScoreSummaryResponse | None:
    if score is None:
        return None
    return ModelScoreSummaryResponse(
        id=score.id,
        status=score.status,
        accuracy_score=float(score.accuracy_score or 0.0),
        engineering_score=float(score.engineering_score or 0.0),
        total_score=float(score.total_score or 0.0),
        created_at=to_iso(score.created_at),
        updated_at=to_iso(score.updated_at),
        finished_at=to_iso(score.finished_at),
        error_message=score.error_message,
    )


def _serialize_score(score: ModelScore, registration: ModelRegistration) -> ModelScoreResponse:
    return ModelScoreResponse(
        id=score.id,
        project_id=score.project_id,
        registration_id=score.registration_id,
        trial_id=score.trial_id,
        status=score.status,
        accuracy_score=float(score.accuracy_score or 0.0),
        engineering_score=float(score.engineering_score or 0.0),
        total_score=float(score.total_score or 0.0),
        model_name=registration.name,
        model_version=registration.version,
        model_status=registration.status,
        base_model=registration.base_model,
        weights=score.weights or {},
        metrics_snapshot=score.metrics_snapshot or {},
        benchmark_snapshot=score.benchmark_snapshot or {},
        error_message=score.error_message,
        created_at=to_iso(score.created_at),
        updated_at=to_iso(score.updated_at),
        finished_at=to_iso(score.finished_at),
    )


def _serialize_registration(model: ModelRegistration, score: ModelScore | None) -> ModelRegistrationResponse:
    return ModelRegistrationResponse(
        id=model.id, project_id=model.project_id, artifact_id=model.artifact_id,
        trial_id=model.trial_id, version=model.version, name=model.name,
        base_model=model.base_model, status=model.status, map50=model.map50,
        map50_95=model.map50_95, precision=model.precision, recall=model.recall, f1=model.f1,
        weight_path=model.weight_path, weight_size=model.weight_size,
        export_formats=model.export_formats or [], tags=model.tags or [],
        notes=model.notes or "", latest_score_summary=_serialize_score_summary(score),
        created_at=to_iso(model.created_at), updated_at=to_iso(model.updated_at),
    )


# ---- 模型产物 ----

@router.get("/artifacts", response_model=PaginatedResponse[ModelArtifactResponse])
def list_artifacts(
    trial_id: Optional[int] = None, project_id: Optional[int] = None,
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    q = db.query(ModelArtifact)
    if trial_id:
        q = q.filter(ModelArtifact.trial_id == trial_id)
    if project_id:
        q = q.filter(ModelArtifact.project_id == project_id)
    total = q.count()
    items = q.order_by(ModelArtifact.created_at.desc()).offset(skip).limit(page_size).all()
    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        items=[ModelArtifactResponse(
            id=a.id, trial_id=a.trial_id, project_id=a.project_id,
            name=a.name, file_type=a.file_type, file_path=a.file_path or "",
            file_size=a.file_size, map50=a.map50, map50_95=a.map50_95,
            exports=a.exports or [], created_at=to_iso(a.created_at),
        ) for a in items]
    )


@router.get("/artifacts/{artifact_id}", response_model=ModelArtifactResponse)
def get_artifact(artifact_id: int, db: Session = Depends(get_db)):
    a = model_artifact_repo.get_by_id(db, artifact_id)
    if not a:
        raise HTTPException(status_code=404, detail="产物不存在")
    return ModelArtifactResponse(
        id=a.id, trial_id=a.trial_id, project_id=a.project_id,
        name=a.name, file_type=a.file_type, file_path=a.file_path or "",
        file_size=a.file_size, map50=a.map50, map50_95=a.map50_95,
        exports=a.exports or [], created_at=to_iso(a.created_at),
    )


# ---- 模型注册 ----

@router.get("/registrations", response_model=PaginatedResponse[ModelRegistrationResponse])
def list_registrations(
    project_id: Optional[int] = None, status: Optional[str] = None,
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    q = db.query(ModelRegistration)
    if project_id:
        q = q.filter(ModelRegistration.project_id == project_id)
    if status:
        q = q.filter(ModelRegistration.status == status)
    total = q.count()
    items = q.order_by(ModelRegistration.created_at.desc()).offset(skip).limit(page_size).all()
    score_map = _latest_score_rows(db, [int(item.id) for item in items if item.id is not None])
    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        items=[_serialize_registration(m, score_map.get(int(m.id))) for m in items]
    )


@router.post("/registrations", response_model=ModelRegistrationResponse, status_code=201)
def register_model(req: ModelRegistrationCreate, db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    artifact = model_artifact_repo.get_by_id(db, req.artifact_id)
    if not artifact:
        raise HTTPException(status_code=404, detail="模型产物不存在")
    m = ModelRegistration(
        project_id=req.project_id, artifact_id=req.artifact_id,
        trial_id=artifact.trial_id, version=req.version, name=req.name,
        base_model="", status="testing",
        map50=artifact.map50 or 0.0, map50_95=artifact.map50_95,
        weight_path=artifact.file_path, weight_size=artifact.file_size,
        tags=req.tags, notes=req.notes,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return _serialize_registration(m, None)


@router.get("/registrations/{reg_id}", response_model=ModelRegistrationResponse)
def get_registration(reg_id: int, db: Session = Depends(get_db)):
    m = model_registration_repo.get_by_id(db, reg_id)
    if not m:
        raise HTTPException(status_code=404, detail="模型注册不存在")
    score = _latest_score_rows(db, [int(m.id)]).get(int(m.id))
    return _serialize_registration(m, score)


@router.put("/registrations/{reg_id}/status", response_model=MessageResponse)
def update_registration_status(reg_id: int, req: ModelStatusUpdate, db: Session = Depends(get_db),
                               user: User = Depends(get_current_user)):
    valid_transitions = {
        "testing": ["verified"],
        "verified": ["deployed", "deprecated"],
        "deployed": ["deprecated"],
    }
    m = model_registration_repo.get_by_id(db, reg_id)
    if not m:
        raise HTTPException(status_code=404, detail="模型注册不存在")
    allowed = valid_transitions.get(m.status, [])
    if req.status not in allowed:
        raise HTTPException(status_code=400, detail=f"不允许从 {m.status} 变更为 {req.status}")
    m.status = req.status
    if req.notes:
        m.notes = req.notes
    db.commit()
    return MessageResponse(message=f"模型状态已更新为 {req.status}", id=m.id)


# ---- 模型评分 ----

@router.get("/scores", response_model=PaginatedResponse[ModelScoreResponse])
def list_scores(
    project_id: Optional[int] = None, status: Optional[str] = None,
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    reg_query = db.query(ModelRegistration)
    if project_id:
        reg_query = reg_query.filter(ModelRegistration.project_id == project_id)
    registration_rows = reg_query.order_by(ModelRegistration.created_at.desc()).all()
    registration_map = {int(row.id): row for row in registration_rows if row.id is not None}
    score_map = _latest_score_rows(db, list(registration_map.keys()))
    score_rows = [row for row in score_map.values() if row is not None]
    if status:
        score_rows = [row for row in score_rows if row.status == status]
    score_rows.sort(key=lambda row: int(row.id or 0), reverse=True)
    total = len(score_rows)
    paged_rows = score_rows[(page - 1) * page_size : (page - 1) * page_size + page_size]
    items = [
        _serialize_score(row, registration_map[int(row.registration_id)])
        for row in paged_rows
        if int(row.registration_id) in registration_map
    ]
    return PaginatedResponse(total=total, items=items, page=page, page_size=page_size)


@router.get("/scores/{score_id}", response_model=ModelScoreResponse)
def get_score(score_id: int, db: Session = Depends(get_db)):
    score = model_score_repo.get_by_id(db, score_id)
    if not score:
        raise HTTPException(status_code=404, detail="评分记录不存在")
    registration = model_registration_repo.get_by_id(db, int(score.registration_id))
    if not registration:
        raise HTTPException(status_code=404, detail="模型注册不存在")
    return _serialize_score(score, registration)


@router.get("/registrations/{reg_id}/score", response_model=ModelScoreResponse)
def get_latest_registration_score(reg_id: int, db: Session = Depends(get_db)):
    registration = model_registration_repo.get_by_id(db, reg_id)
    if not registration:
        raise HTTPException(status_code=404, detail="模型注册不存在")
    score = _latest_score_rows(db, [reg_id]).get(reg_id)
    if not score:
        raise HTTPException(status_code=404, detail="该模型尚未评分")
    return _serialize_score(score, registration)


@router.post("/registrations/{reg_id}/score", response_model=ModelScoreResponse, status_code=201)
def create_registration_score(reg_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    registration = model_registration_repo.get_by_id(db, reg_id)
    if not registration:
        raise HTTPException(status_code=404, detail="模型注册不存在")

    active_score = (
        db.query(ModelScore)
        .filter(
            ModelScore.registration_id == reg_id,
            ModelScore.status.in_(["pending", "queued", "running"]),
        )
        .order_by(ModelScore.id.desc())
        .first()
    )
    if active_score:
        return _serialize_score(active_score, registration)

    score = ModelScore(
        project_id=registration.project_id,
        registration_id=registration.id,
        trial_id=registration.trial_id,
        status="pending",
        weights={
            "groups": GROUP_WEIGHTS,
            "accuracy": ACCURACY_WEIGHTS,
            "engineering": ENGINEERING_WEIGHTS,
        },
        benchmark_snapshot={
            "dispatch_state": "pending",
            "dispatch_attempts": 0,
            "last_dispatch_at": None,
            "last_dispatch_error": "",
            "pending_reason": "await_scheduler",
        },
    )
    db.add(score)
    db.commit()
    db.refresh(score)

    return _serialize_score(score, registration)
