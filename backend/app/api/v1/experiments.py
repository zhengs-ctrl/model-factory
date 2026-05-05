"""实验管理 API"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime

from app.models.base import get_db
from app.models.trial import Trial
from app.models.user import User
from app.repositories.trial_repo import trial_repo
from app.schemas.trial import TrialCreate, TrialUpdate, TrialResponse, TrialConfigResponse
from app.schemas.common import PaginatedResponse, MessageResponse, to_iso
from app.api.deps import get_current_user

router = APIRouter(prefix="/experiments", tags=["实验管理"])


def _experiment_resp(trial):
    """实验响应格式转换"""
    return TrialResponse(
        id=trial.id,
        plan_id=trial.plan_id,
        exp_no=trial.exp_no,
        name=trial.name or f"实验_{trial.exp_no}",
        status=trial.status,
        config=trial.config or {},
        gpu_id=trial.gpu_id,
        metrics=trial.metrics or {},
        map50=trial.map50,
        map50_95=trial.map50_95,
        precision=trial.precision,
        recall=trial.recall,
        f1=trial.f1,
        duration_sec=trial.duration_sec,
        error_message=trial.error_message,
        started_at=to_iso(trial.started_at),
        finished_at=to_iso(trial.finished_at),
        created_at=to_iso(trial.created_at),
        updated_at=to_iso(trial.updated_at)
    )


@router.get("", response_model=PaginatedResponse[TrialResponse])
def list_experiments(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    plan_id: Optional[int] = None,
    project_id: Optional[int] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    created_from: Optional[str] = None,
    created_to: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """获取实验列表"""
    skip = (page - 1) * page_size
    filters = {}
    
    if plan_id:
        filters["plan_id"] = plan_id
    if project_id:
        filters["project_id"] = project_id
    if status:
        filters["status"] = status
    
    # 处理搜索
    keyword = search or None
    
    # 处理时间范围
    if created_from:
        filters["created_from"] = datetime.fromisoformat(created_from)
    if created_to:
        filters["created_to"] = datetime.fromisoformat(created_to)
    
    items = trial_repo.get_list(
        db, 
        skip=skip, 
        limit=page_size, 
        filters=filters, 
        keyword=keyword,
        keyword_fields=["name"]
    )
    
    total = trial_repo.count(
        db, 
        filters=filters, 
        keyword=keyword,
        keyword_fields=["name"]
    )
    
    return PaginatedResponse(
        total=total, 
        page=page, 
        page_size=page_size,
        items=[_experiment_resp(trial) for trial in items]
    )


@router.post("", response_model=TrialResponse, status_code=201)
def create_experiment(
    req: TrialCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """创建新实验"""
    # 检查训练计划是否存在
    from app.repositories.training_repo import training_plan_repo
    plan = training_plan_repo.get_by_id(db, req.plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="训练计划不存在")
    
    # 创建实验
    trial = Trial(
        plan_id=req.plan_id,
        exp_no=trial_repo.get_next_exp_no(db, req.plan_id),
        name=req.name,
        config=req.config,
        notes=req.notes
    )
    
    db.add(trial)
    db.commit()
    db.refresh(trial)
    
    return _experiment_resp(trial)


@router.get("/{experiment_id}", response_model=TrialResponse)
def get_experiment(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """获取实验详情"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    return _experiment_resp(trial)


@router.put("/{experiment_id}", response_model=TrialResponse)
def update_experiment(
    experiment_id: int,
    req: TrialUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """更新实验信息"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    # 检查实验状态，某些状态不允许修改
    if trial.status in ["running", "completed", "failed"]:
        raise HTTPException(status_code=400, detail="当前状态不允许修改")
    
    # 更新实验信息
    updates = req.model_dump(exclude_none=True)
    if "config" in updates:
        # 验证配置格式
        if not isinstance(updates["config"], dict):
            raise HTTPException(status_code=400, detail="配置必须是JSON对象")
    
    trial_repo.update(db, trial, **updates)
    db.commit()
    db.refresh(trial)
    
    return _experiment_resp(trial)


@router.delete("/{experiment_id}", response_model=MessageResponse)
def delete_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """删除实验"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    # 检查实验状态
    if trial.status in ["running"]:
        raise HTTPException(status_code=400, detail="正在运行中的实验不能删除")
    
    # 删除实验
    db.delete(trial)
    db.commit()
    
    return MessageResponse(message="实验已删除", id=experiment_id)


@router.post("/{experiment_id}/start", response_model=MessageResponse)
def start_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """启动实验"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    if trial.status not in ["draft", "paused"]:
        raise HTTPException(status_code=400, detail="当前状态不可启动")
    
    # 更新实验状态
    trial.status = "running"
    trial.started_at = datetime.utcnow()
    db.commit()
    
    # 发送训练任务到 Celery
    _send_training_task(trial.id)
    
    return MessageResponse(message="实验已启动", id=experiment_id)


@router.post("/{experiment_id}/stop", response_model=MessageResponse)
def stop_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """停止实验"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    if trial.status != "running":
        raise HTTPException(status_code=400, detail="当前状态不可停止")
    
    # 更新实验状态
    trial.status = "stopped"
    trial.finished_at = datetime.utcnow()
    db.commit()
    
    # 发送停止任务到 Celery
    _send_stop_task(trial.id)
    
    return MessageResponse(message="实验已停止", id=experiment_id)


@router.post("/{experiment_id}/pause", response_model=MessageResponse)
def pause_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """暂停实验"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    if trial.status != "running":
        raise HTTPException(status_code=400, detail="当前状态不可暂停")
    
    # 更新实验状态
    trial.status = "paused"
    db.commit()
    
    # 发送暂停任务到 Celery
    _send_pause_task(trial.id)
    
    return MessageResponse(message="实验已暂停", id=experiment_id)


@router.post("/{experiment_id}/resume", response_model=MessageResponse)
def resume_experiment(
    experiment_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """恢复实验"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    if trial.status != "paused":
        raise HTTPException(status_code=400, detail="当前状态不可恢复")
    
    # 更新实验状态
    trial.status = "running"
    db.commit()
    
    # 发送恢复任务到 Celery
    _send_training_task(trial.id)
    
    return MessageResponse(message="实验已恢复", id=experiment_id)


@router.get("/{experiment_id}/config", response_model=TrialConfigResponse)
def get_experiment_config(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """获取实验配置"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    return TrialConfigResponse(
        experiment_id=trial.id,
        plan_id=trial.plan_id,
        config=trial.config or {},
        created_at=to_iso(trial.created_at),
        updated_at=to_iso(trial.updated_at)
    )


@router.put("/{experiment_id}/config", response_model=TrialConfigResponse)
def update_experiment_config(
    experiment_id: int,
    config: dict,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """更新实验配置"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    # 检查实验状态
    if trial.status in ["running", "completed", "failed"]:
        raise HTTPException(status_code=400, detail="当前状态不允许修改配置")
    
    # 验证配置格式
    if not isinstance(config, dict):
        raise HTTPException(status_code=400, detail="配置必须是JSON对象")
    
    # 更新配置
    trial.config = config
    db.commit()
    db.refresh(trial)
    
    return TrialConfigResponse(
        experiment_id=trial.id,
        plan_id=trial.plan_id,
        config=trial.config or {},
        created_at=to_iso(trial.created_at),
        updated_at=to_iso(trial.updated_at)
    )


@router.get("/{experiment_id}/logs", response_model=dict)
def get_experiment_logs(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """获取实验日志"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    # 这里可以从Redis或文件系统获取日志
    # 暂时返回空日志
    return {
        "experiment_id": experiment_id,
        "logs": [],
        "total_lines": 0,
        "last_updated": to_iso(datetime.utcnow())
    }


@router.get("/{experiment_id}/metrics", response_model=dict)
def get_experiment_metrics(
    experiment_id: int,
    db: Session = Depends(get_db)
):
    """获取实验指标"""
    trial = trial_repo.get_by_id(db, experiment_id)
    if not trial:
        raise HTTPException(status_code=404, detail="实验不存在")
    
    # 返回指标数据
    metrics = {
        "experiment_id": experiment_id,
        "map50": trial.map50,
        "map50_95": trial.map50_95,
        "precision": trial.precision,
        "recall": trial.recall,
        "f1": trial.f1,
        "duration_sec": trial.duration_sec,
        "gpu_id": trial.gpu_id,
        "metrics": trial.metrics or {}
    }
    
    return metrics


# 辅助函数
def _send_training_task(trial_id: int):
    """发送训练任务到 Celery"""
    try:
        import redis as redis_lib
        from app.config import settings
        r = redis_lib.Redis(
            host=settings.REDIS_HOST, 
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD or None, 
            db=0,
        )
        import json
        import uuid
        
        # 使用Celery的消息格式直接推送
        task_msg = {
            "task": "app.tasks.training.start_trial",
            "args": [trial_id],
            "kwargs": {},
            "id": uuid.uuid4().hex,
        }
        
        r.lpush("celery", json.dumps({
            "body": json.dumps(task_msg).encode().hex(),
            "content-encoding": "utf-8",
            "content-type": "json",
            "headers": {"lang": "py", "task": task_msg["task"], "id": task_msg["id"]},
            "properties": {
                "correlation_id": task_msg["id"],
                "delivery_mode": 2,
                "delivery_tag": uuid.uuid4().hex,
            },
        }))
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"发送训练任务失败: {e}")


def _send_stop_task(trial_id: int):
    """发送停止任务到 Celery"""
    try:
        import redis as redis_lib
        from app.config import settings
        r = redis_lib.Redis(
            host=settings.REDIS_HOST, 
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD or None, 
            db=0,
        )
        import json
        import uuid
        
        task_msg = {
            "task": "app.tasks.training.stop_trial",
            "args": [trial_id],
            "kwargs": {},
            "id": uuid.uuid4().hex,
        }
        
        r.lpush("celery", json.dumps({
            "body": json.dumps(task_msg).encode().hex(),
            "content-encoding": "utf-8",
            "content-type": "json",
            "headers": {"lang": "py", "task": task_msg["task"], "id": task_msg["id"]},
            "properties": {
                "correlation_id": task_msg["id"],
                "delivery_mode": 2,
                "delivery_tag": uuid.uuid4().hex,
            },
        }))
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"发送停止任务失败: {e}")


def _send_pause_task(trial_id: int):
    """发送暂停任务到 Celery"""
    try:
        import redis as redis_lib
        from app.config import settings
        r = redis_lib.Redis(
            host=settings.REDIS_HOST, 
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD or None, 
            db=0,
        )
        import json
        import uuid
        
        task_msg = {
            "task": "app.tasks.training.pause_trial",
            "args": [trial_id],
            "kwargs": {},
            "id": uuid.uuid4().hex,
        }
        
        r.lpush("celery", json.dumps({
            "body": json.dumps(task_msg).encode().hex(),
            "content-encoding": "utf-8",
            "content-type": "json",
            "headers": {"lang": "py", "task": task_msg["task"], "id": task_msg["id"]},
            "properties": {
                "correlation_id": task_msg["id"],
                "delivery_mode": 2,
                "delivery_tag": uuid.uuid4().hex,
            },
        }))
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning(f"发送暂停任务失败: {e}")
