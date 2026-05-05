"""泛型 Repository 基类"""

from typing import TypeVar, Generic, Type, Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(Generic[ModelType]):
    """通用 CRUD 基类"""

    def __init__(self, model: Type[ModelType]):
        self.model = model

    def get_by_id(self, db: Session, id: int) -> Optional[ModelType]:
        return db.query(self.model).filter(self.model.id == id).first()

    def get_list(
        self, db: Session, *, skip: int = 0, limit: int = 20,
        filters: dict = None, keyword: str = None, keyword_fields: list = None,
        sort_by: str = "created_at", sort_order: str = "desc"
    ) -> List[ModelType]:
        q = db.query(self.model)

        if filters:
            for field, value in filters.items():
                if value is not None and hasattr(self.model, field):
                    col = getattr(self.model, field)
                    q = q.filter(col == value)

        if keyword and keyword_fields:
            from sqlalchemy import or_
            conditions = [getattr(self.model, f).ilike(f"%{keyword}%") for f in keyword_fields if hasattr(self.model, f)]
            if conditions:
                q = q.filter(or_(*conditions))

        # 排序
        sort_col = getattr(self.model, sort_by, self.model.created_at)
        if sort_order == "asc":
            q = q.order_by(sort_col.asc())
        else:
            q = q.order_by(sort_col.desc())

        return q.offset(skip).limit(limit).all()

    def count(self, db: Session, filters: dict = None, keyword: str = None, keyword_fields: list = None) -> int:
        q = db.query(func.count(self.model.id))

        if filters:
            for field, value in filters.items():
                if value is not None and hasattr(self.model, field):
                    q = q.filter(getattr(self.model, field) == value)

        if keyword and keyword_fields:
            from sqlalchemy import or_
            conditions = [getattr(self.model, f).ilike(f"%{keyword}%") for f in keyword_fields if hasattr(self.model, f)]
            if conditions:
                q = q.filter(or_(*conditions))

        return q.scalar()

    def create(self, db: Session, obj: ModelType) -> ModelType:
        db.add(obj)
        db.flush()
        return obj

    def update(self, db: Session, obj: ModelType, **kwargs) -> ModelType:
        for key, value in kwargs.items():
            if value is not None and hasattr(obj, key):
                setattr(obj, key, value)
        db.flush()
        return obj

    def delete(self, db: Session, id: int) -> bool:
        obj = self.get_by_id(db, id)
        if obj:
            db.delete(obj)
            db.flush()
            return True
        return False
