"""训练模式辅助函数"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models.base_model import BaseModel
from app.models.training_plan import TrainingPlan, Trial

DISTILL_DEFAULTS = {
    "enabled": False,
    "distill_loss_weight": 0.5,
    "logits_weight": 1.0,
    "feature_weight": 0.0,
    "temperature": 1.0,
}


def normalize_distill_config(raw: Any) -> dict[str, Any]:
    config = dict(DISTILL_DEFAULTS)
    if isinstance(raw, dict):
        config.update({key: value for key, value in raw.items() if value is not None})
    config["enabled"] = bool(config.get("enabled"))
    for key in ("distill_loss_weight", "logits_weight", "feature_weight", "temperature"):
        try:
            config[key] = float(config.get(key) or DISTILL_DEFAULTS[key])
        except (TypeError, ValueError):
            config[key] = DISTILL_DEFAULTS[key]
    return config


def normalize_freeze_layers(raw: Any) -> list[str]:
    if not isinstance(raw, list):
        return []
    return [str(item).strip() for item in raw if str(item).strip()]


def _base_model_name(db: Session | None, model_id: int | None) -> str:
    if not model_id:
        return ""
    if db is None:
        return f"基础模型 #{model_id}"
    model = db.query(BaseModel).filter(BaseModel.id == model_id).first()
    if not model:
        return f"基础模型 #{model_id}"
    return model.display_name or model.name or f"基础模型 #{model_id}"


def _trial_label(db: Session | None, trial_id: int | None) -> str:
    if not trial_id:
        return ""
    if db is None:
        return f"Trial #{trial_id}"
    trial = db.query(Trial).filter(Trial.id == trial_id).first()
    if not trial:
        return f"Trial #{trial_id}"
    return trial.exp_no or f"Trial #{trial_id}"


def build_plan_lineage(db: Session | None, plan: TrainingPlan) -> dict[str, str]:
    training_mode = str(plan.training_mode or "standard")
    init_source_type = str(plan.init_source_type or "base_model")
    if init_source_type == "trial_artifact":
        init_source_summary = f"历史 Trial {_trial_label(db, plan.init_source_trial_id)}"
    else:
        init_source_summary = _base_model_name(db, int(plan.base_model_id)) or "基础模型"

    teacher_source_type = str(plan.teacher_source_type or "")
    if teacher_source_type == "base_model":
        teacher_source_summary = _base_model_name(db, plan.teacher_base_model_id)
    elif teacher_source_type == "trial_artifact":
        teacher_source_summary = f"历史 Trial {_trial_label(db, plan.teacher_trial_id)}"
    elif teacher_source_type == "project_best":
        teacher_source_summary = "项目最佳 Trial"
    else:
        teacher_source_summary = ""

    if training_mode == "finetune":
        lineage_summary = f"微调自 {init_source_summary}"
    elif training_mode == "distill":
        source_text = teacher_source_summary or "teacher"
        lineage_summary = f"蒸馏自 {source_text}，学生初始化={init_source_summary}"
    else:
        lineage_summary = "标准训练"

    return {
        "init_source_summary": init_source_summary,
        "teacher_source_summary": teacher_source_summary,
        "lineage_summary": lineage_summary,
    }
