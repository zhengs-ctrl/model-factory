"""基础模型 API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.models.base import get_db
from app.models.user import User
from app.repositories.base_model_repo import base_model_repo
from app.schemas.base_model import BaseModelCreate, BaseModelUpdate, BaseModelResponse
from app.schemas.common import PaginatedResponse, MessageResponse, to_iso
from app.api.deps import get_current_user

router = APIRouter(prefix="/base-models", tags=["基础模型"])


@router.get("", response_model=PaginatedResponse[BaseModelResponse])
def list_base_models(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    from app.models.base_model import BaseModel
    items = db.query(BaseModel).order_by(BaseModel.id.asc()).offset(skip).limit(page_size).all()
    total = db.query(BaseModel).count()
    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        items=[BaseModelResponse(
            id=m.id, name=m.name, display_name=m.display_name,
            architecture=m.architecture, size_params=m.size_params or "",
            pretrained_source=m.pretrained_source or "", task_types=m.task_types or [],
            file_path=m.file_path or "", description=m.description or "",
            is_available=m.is_available, created_at=m.created_at or "",
        ) for m in items]
    )


@router.post("", response_model=BaseModelResponse, status_code=201)
def create_base_model(req: BaseModelCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from app.models.base_model import BaseModel
    m = BaseModel(**req.model_dump())
    db.add(m)
    db.commit()
    db.refresh(m)
    return BaseModelResponse(
        id=m.id, name=m.name, display_name=m.display_name,
        architecture=m.architecture, size_params=m.size_params or "",
        pretrained_source=m.pretrained_source or "", task_types=m.task_types or [],
        file_path=m.file_path or "", description=m.description or "",
        is_available=m.is_available, created_at=m.created_at or "",
    )


@router.get("/{model_id}", response_model=BaseModelResponse)
def get_base_model(model_id: int, db: Session = Depends(get_db)):
    m = base_model_repo.get_by_id(db, model_id)
    if not m:
        raise HTTPException(status_code=404, detail="基础模型不存在")
    return BaseModelResponse(
        id=m.id, name=m.name, display_name=m.display_name,
        architecture=m.architecture, size_params=m.size_params or "",
        pretrained_source=m.pretrained_source or "", task_types=m.task_types or [],
        file_path=m.file_path or "", description=m.description or "",
        is_available=m.is_available, created_at=m.created_at or "",
    )


@router.put("/{model_id}", response_model=BaseModelResponse)
def update_base_model(model_id: int, req: BaseModelUpdate, db: Session = Depends(get_db),
                      user: User = Depends(get_current_user)):
    m = base_model_repo.get_by_id(db, model_id)
    if not m:
        raise HTTPException(status_code=404, detail="基础模型不存在")
    base_model_repo.update(db, m, **req.model_dump(exclude_none=True))
    db.commit()
    db.refresh(m)
    return BaseModelResponse(
        id=m.id, name=m.name, display_name=m.display_name,
        architecture=m.architecture, size_params=m.size_params or "",
        pretrained_source=m.pretrained_source or "", task_types=m.task_types or [],
        file_path=m.file_path or "", description=m.description or "",
        is_available=m.is_available, created_at=m.created_at or "",
    )
