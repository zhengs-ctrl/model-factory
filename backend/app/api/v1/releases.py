"""发布审批 API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.models.base import get_db
from app.models.release import Release
from app.models.user import User
from app.repositories.release_repo import release_repo
from app.schemas.release import ReleaseCreate, ReleaseResponse
from app.schemas.common import PaginatedResponse, MessageResponse, to_iso
from app.api.deps import get_current_user

router = APIRouter(prefix="/releases", tags=["发布审批"])


def _resp(r):
    return ReleaseResponse(
        id=r.id, project_id=r.project_id,
        model_registration_id=r.model_registration_id,
        version=r.version, status=r.status,
        notes=r.notes or "", requester=r.requester,
        reviewer=r.reviewer, review_notes=r.review_notes,
        reviewed_at=to_iso(r.reviewed_at), created_at=to_iso(r.created_at),
    )


@router.get("", response_model=PaginatedResponse[ReleaseResponse])
def list_releases(
    project_id: Optional[int] = None, status: Optional[str] = None,
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    q = db.query(Release)
    if project_id:
        q = q.filter(Release.project_id == project_id)
    if status:
        q = q.filter(Release.status == status)
    total = q.count()
    items = q.order_by(Release.created_at.desc()).offset(skip).limit(page_size).all()
    return PaginatedResponse(total=total, page=page, page_size=page_size, items=[_resp(r) for r in items])


@router.post("", response_model=ReleaseResponse, status_code=201)
def create_release(req: ReleaseCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    data = req.model_dump()
    data["requester"] = user.username
    r = Release(**data)
    db.add(r)
    db.commit()
    db.refresh(r)
    return _resp(r)


@router.get("/{release_id}", response_model=ReleaseResponse)
def get_release(release_id: int, db: Session = Depends(get_db)):
    r = release_repo.get_by_id(db, release_id)
    if not r:
        raise HTTPException(status_code=404, detail="发布记录不存在")
    return _resp(r)


@router.post("/{release_id}/approve", response_model=MessageResponse)
def approve_release(release_id: int, review_notes: str = "", db: Session = Depends(get_db),
                    user: User = Depends(get_current_user)):
    r = release_repo.get_by_id(db, release_id)
    if not r:
        raise HTTPException(status_code=404, detail="发布记录不存在")
    if r.status != "pending":
        raise HTTPException(status_code=400, detail="当前状态不可审批")
    r.status = "approved"
    r.reviewer = user.username
    r.review_notes = review_notes
    from datetime import datetime, timezone
    r.reviewed_at = datetime.now(timezone.utc)
    # 同时更新模型注册状态为 deployed
    from app.models.model_registration import ModelRegistration
    reg = db.query(ModelRegistration).filter(ModelRegistration.id == r.model_registration_id).first()
    if reg:
        reg.status = "deployed"
    db.commit()
    return MessageResponse(message="已通过审批", id=r.id)


@router.post("/{release_id}/reject", response_model=MessageResponse)
def reject_release(release_id: int, review_notes: str = "", db: Session = Depends(get_db),
                   user: User = Depends(get_current_user)):
    r = release_repo.get_by_id(db, release_id)
    if not r:
        raise HTTPException(status_code=404, detail="发布记录不存在")
    if r.status != "pending":
        raise HTTPException(status_code=400, detail="当前状态不可审批")
    r.status = "rejected"
    r.reviewer = user.username
    r.review_notes = review_notes
    from datetime import datetime, timezone
    r.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    return MessageResponse(message="已驳回审批", id=r.id)
