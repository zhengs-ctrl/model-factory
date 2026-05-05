"""Trial API"""

import json
import re
import shutil
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from celery import Celery
from sqlalchemy import case, desc, asc, or_
from sqlalchemy.orm import Session

from app.config import settings
from app.models.base import get_db
from app.models.model_artifact import ModelArtifact
from app.models.model_registration import ModelRegistration
from app.models.training_plan import Trial, TrainingPlan
from app.models.trial_analysis import TrialAnalysis
from app.models.user import User
from app.repositories.training_repo import trial_repo
from app.repositories.trial_analysis_repo import trial_analysis_repo
from app.schemas.training_plan import TrialResponse, HybridOptimizationResponse
from app.schemas.trial_analysis import TrialAnalysisResponse, TrialAnalysisRecommendation
from app.schemas.common import PaginatedResponse, MessageResponse, to_iso
from app.api.deps import get_current_user
from app.utils.training_mode import build_plan_lineage, normalize_distill_config

router = APIRouter(prefix="/trials", tags=["Trial"])
TRIAL_DATA_ROOT = Path(settings.DATA_ROOT)
TERMINAL_STATUSES = {"completed", "failed", "cancelled", "stopped"}
ACTIVE_TRIAL_STATUSES = {"created", "queued", "preparing", "ready", "training", "running", "exporting", "benchmarking", "reporting"}
DEFAULT_LOG_TAIL_BYTES = 256 * 1024
MAX_LOG_TAIL_BYTES = 1024 * 1024
DEFAULT_LOG_TAIL_LINES = 2000
MAX_LOG_TAIL_LINES = 5000
ANSI_ESCAPE_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0B-\x1F\x7F]")
LOG_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} \[[A-Z]+\]\s*")
PROGRESS_BAR_RE = re.compile(r"[━─█▇▆▅▄▃▂▁▓▒░]+")
PAREN_NUMBER_RE = re.compile(r"\(([^)]*\d[^)]*)\)")
PERCENT_PROGRESS_PREFIX_RE = re.compile(r"^(.*?:)\s*\d{1,3}%")
LEADING_EPOCH_RE = re.compile(r"^\s*(\d+)\/(\d+)(\s+|$)")
VALIDATION_METRIC_RE = re.compile(
    r"^\s*all\s+"
    r"(?P<images>\d+(?:\.\d+)?)\s+"
    r"(?P<instances>\d+(?:\.\d+)?)\s+"
    r"(?P<precision>[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+"
    r"(?P<recall>[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+"
    r"(?P<map50>[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+"
    r"(?P<map50_95>[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)"
)
PROBABILITY_PARAM_KEYS = {
    "mosaic", "mixup", "copy_paste", "flipud", "fliplr", "fraction",
    "translate", "scale", "perspective", "hsv_h", "hsv_s", "hsv_v",
    "warmup_momentum",
}
INTEGER_PARAM_KEYS = {
    "epochs", "imgsz", "batch", "patience", "seed", "workers",
    "close_mosaic", "warmup_epochs", "nbs",
}
FLOAT_PARAM_DEFAULT_STEPS = {
    "lr0": 0.0001,
    "lrf": 0.0001,
    "momentum": 0.001,
    "weight_decay": 0.0001,
    "warmup_epochs": 0.1,
    "warmup_momentum": 0.01,
    "warmup_bias_lr": 0.01,
    "box": 0.1,
    "cls": 0.1,
    "dfl": 0.1,
    "label_smoothing": 0.01,
    "hsv_h": 0.001,
    "hsv_s": 0.01,
    "hsv_v": 0.01,
    "degrees": 0.1,
    "translate": 0.01,
    "scale": 0.01,
    "shear": 0.1,
    "perspective": 0.0001,
    "flipud": 0.01,
    "fliplr": 0.01,
    "mosaic": 0.01,
    "mixup": 0.01,
    "copy_paste": 0.01,
    "fraction": 0.01,
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _load_live_status(trial_id: int) -> dict:
    status_file = TRIAL_DATA_ROOT / f"trial_{trial_id}" / "status.json"
    if not status_file.exists():
        return {}
    try:
        with open(status_file, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {}


def _load_trial_result(trial_id: int) -> dict:
    result_file = TRIAL_DATA_ROOT / f"trial_{trial_id}" / "result.json"
    if not result_file.exists():
        return {}
    try:
        with open(result_file, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return payload if isinstance(payload, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _map_status(status: Optional[str], fallback: str) -> str:
    mapping = {
        "created": "created",
        "ready": "preparing",
        "preparing": "preparing",
        "training": "running",
        "exporting": "exporting",
        "completed": "completed",
        "failed": "failed",
        "cancelled": "cancelled",
        "stopped": "stopped",
    }
    if not status:
        return fallback
    return mapping.get(status, status)


def _effective_live_status(t) -> dict:
    live = _load_live_status(t.id)
    if t.status in TERMINAL_STATUSES:
        return {}
    return live


def _runtime_oom_summary(t) -> dict:
    live = _load_live_status(t.id)
    result = _load_trial_result(t.id)

    oom_policy = result.get("oom_policy")
    if not isinstance(oom_policy, dict):
        oom_policy = live.get("oom_policy")
    if not isinstance(oom_policy, dict):
        oom_policy = (t.config or {}).get("oom_policy") if isinstance(t.config, dict) else {}
    if not isinstance(oom_policy, dict):
        oom_policy = {}

    effective_config = result.get("effective_config")
    if not isinstance(effective_config, dict):
        effective_config = live.get("effective_config")
    if not isinstance(effective_config, dict):
        effective_config = t.config or {}

    oom_events = result.get("oom_events")
    if not isinstance(oom_events, list):
        oom_events = live.get("oom_events")
    if not isinstance(oom_events, list):
        oom_events = []

    oom_retry_count = result.get("oom_retry_count")
    if oom_retry_count is None:
        oom_retry_count = live.get("oom_retry_count")
    try:
        oom_retry_count = max(0, int(oom_retry_count or 0))
    except (TypeError, ValueError):
        oom_retry_count = 0

    oom_recovered = result.get("oom_recovered")
    if oom_recovered is None:
        oom_recovered = live.get("oom_recovered")
    oom_recovered = bool(oom_recovered)

    oom_last_reason = result.get("oom_last_reason")
    if not oom_last_reason:
        oom_last_reason = live.get("oom_last_reason")

    return {
        "oom_policy": oom_policy,
        "oom_retry_count": oom_retry_count,
        "oom_recovered": oom_recovered,
        "oom_last_reason": str(oom_last_reason or ""),
        "effective_config": effective_config,
        "oom_events": oom_events,
    }


def _resolve_log_file(t) -> Optional[Path]:
    candidates = []
    if t.log_path:
        candidates.append(Path(t.log_path))

    trial_root = TRIAL_DATA_ROOT / f"trial_{t.id}"
    candidates.extend([
        trial_root / "logs" / "job.log",
        trial_root / "work" / "train.log",
    ])

    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def _read_log_bytes(log_file: Path, tail_bytes: int) -> tuple[bytes, int, bool]:
    file_size = log_file.stat().st_size
    if tail_bytes <= 0 or file_size <= tail_bytes:
        with open(log_file, "rb") as handle:
            return handle.read(), file_size, False

    with open(log_file, "rb") as handle:
        handle.seek(max(file_size - tail_bytes, 0))
        return handle.read(), file_size, True


def _trim_log_lines(log_text: str, tail_lines: int) -> tuple[str, bool]:
    if tail_lines <= 0:
        return log_text, False

    lines = log_text.splitlines()
    if len(lines) <= tail_lines:
        return log_text, False
    return "\n".join(lines[-tail_lines:]), True


def _normalize_log_text(log_text: str) -> str:
    log_text = log_text.replace("\r\n", "\n").replace("\r", "\n")
    log_text = ANSI_ESCAPE_RE.sub("", log_text)
    return CONTROL_CHAR_RE.sub("", log_text)


def _latest_log_metrics(log_text: str) -> dict:
    for raw_line in reversed(log_text.splitlines()):
        content = LOG_PREFIX_RE.sub("", raw_line).strip()
        match = VALIDATION_METRIC_RE.match(content)
        if not match:
            continue

        precision = _safe_float(match.group("precision"))
        recall = _safe_float(match.group("recall"))
        f1 = None
        if precision is not None and recall is not None and (precision + recall) > 0:
            f1 = 2 * precision * recall / (precision + recall)

        return {
            "images": _safe_int(match.group("images")),
            "instances": _safe_int(match.group("instances")),
            "precision": precision,
            "recall": recall,
            "map50": _safe_float(match.group("map50")),
            "map50_95": _safe_float(match.group("map50_95")),
            "f1": f1,
            "source": "log",
        }
    return {}


def _persisted_metrics(t) -> dict:
    return {
        "map50": t.map50,
        "map50_95": t.map50_95,
        "precision": t.precision,
        "recall": t.recall,
        "f1": t.f1,
        "source": "database",
    }


def _merge_live_metrics(t, log_text: str = "") -> dict:
    live_metrics = _latest_log_metrics(log_text) if log_text else {}
    persisted = _persisted_metrics(t)
    if not live_metrics:
        return {key: value for key, value in persisted.items() if value is not None or key == "source"}

    for key in ("map50", "map50_95", "precision", "recall", "f1"):
        if live_metrics.get(key) is None:
            live_metrics[key] = persisted.get(key)
    return live_metrics


def _transient_progress_key(line: str) -> Optional[str]:
    content = LOG_PREFIX_RE.sub("", line).strip()
    if not content:
        return None
    if "%" not in content or ("it/s" not in content and not PROGRESS_BAR_RE.search(content)):
        return None

    match = PERCENT_PROGRESS_PREFIX_RE.match(content)
    if not match:
        return None

    prefix = match.group(1).strip()
    leading_epoch = ""
    epoch_match = LEADING_EPOCH_RE.match(prefix)
    if epoch_match:
        leading_epoch = f"{epoch_match.group(1)}/{epoch_match.group(2)} "
        prefix = prefix[epoch_match.end():].lstrip()

    normalized = PAREN_NUMBER_RE.sub(lambda m: f"({re.sub(r'\d+(?:\.\d+)?', '#', m.group(1))})", prefix)
    normalized = re.sub(r"\d+(?:\.\d+)?", "#", normalized)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return f"{leading_epoch}{normalized}".strip()


def _collapse_transient_progress(log_text: str) -> str:
    collapsed_lines: list[str] = []
    last_progress_key: Optional[str] = None

    for raw_line in log_text.split("\n"):
        line = raw_line.rstrip()
        if not line:
            if collapsed_lines and collapsed_lines[-1] != "":
                collapsed_lines.append("")
            last_progress_key = None
            continue

        progress_key = _transient_progress_key(line)
        if progress_key and collapsed_lines and last_progress_key == progress_key:
            collapsed_lines[-1] = line
        else:
            collapsed_lines.append(line)

        last_progress_key = progress_key

    while collapsed_lines and collapsed_lines[-1] == "":
        collapsed_lines.pop()

    return "\n".join(collapsed_lines)


def _read_log_text(
    t,
    tail_bytes: int = DEFAULT_LOG_TAIL_BYTES,
    tail_lines: int = DEFAULT_LOG_TAIL_LINES,
) -> tuple[str, Optional[str], Optional[str], int, bool]:
    log_file = _resolve_log_file(t)
    if log_file:
        try:
            updated_at = datetime.fromtimestamp(log_file.stat().st_mtime, tz=timezone.utc)
            raw_bytes, file_size, truncated_by_bytes = _read_log_bytes(log_file, tail_bytes)
            log_text = raw_bytes.decode("utf-8", errors="replace")
            log_text = _collapse_transient_progress(_normalize_log_text(log_text))
            log_text, truncated_by_lines = _trim_log_lines(log_text, tail_lines)
            truncated = truncated_by_bytes or truncated_by_lines
            if truncated:
                prefix = (
                    f"[日志过大，当前仅显示最后 {min(tail_bytes, file_size) // 1024}KB "
                    f"和最近 {tail_lines} 行]\n"
                )
                log_text = prefix + log_text
            return log_text, str(log_file), to_iso(updated_at), file_size, truncated
        except OSError:
            return f"日志路径不可读: {log_file}", str(log_file), None, 0, False

    if t.error_message:
        return t.error_message, None, to_iso(t.updated_at), len(t.error_message), False

    return "日志文件暂不可用", None, to_iso(t.updated_at), 0, False


def _resp(t):
    live = _effective_live_status(t)
    status = _map_status(live.get("status"), t.status)
    lineage = build_plan_lineage(None, t.plan)
    runtime = _runtime_oom_summary(t)
    return TrialResponse(
        id=t.id, plan_id=t.plan_id, project_id=t.plan.project_id, task_id=t.plan.task_id, exp_no=t.exp_no, status=status,
        training_mode=t.plan.training_mode or "standard",
        init_source_summary=lineage["init_source_summary"],
        teacher_source_summary=lineage["teacher_source_summary"],
        lineage_summary=lineage["lineage_summary"],
        live_status=live.get("status"),
        live_message=live.get("message"),
        live_progress=live.get("progress"),
        live_updated_at=live.get("updated_at"),
        config=t.config or {}, gpu_id=t.gpu_id,
        oom_policy=runtime["oom_policy"],
        oom_retry_count=runtime["oom_retry_count"],
        oom_recovered=runtime["oom_recovered"],
        oom_last_reason=runtime["oom_last_reason"],
        effective_config=runtime["effective_config"],
        oom_events=runtime["oom_events"],
        gpu_ids=t.gpu_ids or ([] if t.gpu_id is None else [t.gpu_id]),
        world_size=t.world_size or max(1, len(t.gpu_ids or [])),
        map50=t.map50, map50_95=t.map50_95, precision=t.precision,
        recall=t.recall, f1=t.f1, duration_sec=t.duration_sec,
        error_message=t.error_message,
        started_at=to_iso(t.started_at), finished_at=to_iso(t.finished_at),
        created_at=to_iso(t.created_at),
    )


def _refresh_plan_stats(db: Session, plan_id: int) -> None:
    plan = db.query(TrainingPlan).filter(TrainingPlan.id == plan_id).first()
    if not plan:
        return
    trials = db.query(Trial).filter(Trial.plan_id == plan_id).all()
    completed = [trial for trial in trials if trial.status == "completed"]
    plan.completed_trials = len(completed)
    if completed:
        best = max(completed, key=lambda trial: (trial.map50 or 0.0, trial.id or 0))
        plan.best_map50 = best.map50
        plan.best_trial_id = best.id
    else:
        plan.best_map50 = None
        plan.best_trial_id = None


def _is_trial_container_running(trial: Trial) -> bool:
    refs = [trial.container_id, f"autotrain-trial-{trial.id}"]
    socket_path = Path(settings.DOCKER_SOCKET_PATH)
    if not socket_path.exists():
        return False
    try:
        transport = httpx.HTTPTransport(uds=str(socket_path))
        with httpx.Client(transport=transport, base_url="http://docker", timeout=3.0) as client:
            for ref in refs:
                if not ref:
                    continue
                response = client.get(f"/containers/{ref}/json")
                if response.status_code == 404:
                    continue
                response.raise_for_status()
                return response.json().get("State", {}).get("Running") is True
    except httpx.HTTPError:
        return False
    return False


def _send_task(task_name: str, args: dict):
    celery_client = Celery(
        "autotrain-backend",
        broker=settings.CELERY_BROKER_URL,
        backend=settings.CELERY_RESULT_BACKEND,
    )
    queue = "default"
    if ".analysis." in task_name:
        queue = "analysis"
    elif ".training." in task_name:
        queue = "training"
    elif ".report." in task_name:
        queue = "report"
    elif ".qc." in task_name:
        queue = "qc"
    celery_client.send_task(task_name, kwargs=args, queue=queue)


def _latest_analysis(db: Session, trial_id: int) -> TrialAnalysis | None:
    return (
        db.query(TrialAnalysis)
        .filter(TrialAnalysis.trial_id == trial_id)
        .order_by(TrialAnalysis.created_at.desc(), TrialAnalysis.id.desc())
        .first()
    )


def _safe_float(value) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _safe_int(value) -> int | None:
    try:
        if value is None:
            return None
        return int(round(float(value)))
    except (TypeError, ValueError):
        return None


def _round_imgsz(value: int) -> int:
    return max(64, int(round(value / 32.0) * 32))


def _float_step(key: str, spec: dict | None) -> float | None:
    if isinstance(spec, dict):
        raw = _safe_float(spec.get("step"))
        if raw and raw > 0:
            return raw
    return FLOAT_PARAM_DEFAULT_STEPS.get(key, 0.01)


def _build_single_value_spec(value):
    if isinstance(value, bool):
        return {"type": "categorical", "choices": [value]}
    if isinstance(value, int) and not isinstance(value, bool):
        return {"type": "int", "min": value, "max": value, "step": 1}
    if isinstance(value, float):
        return {"type": "float", "min": value, "max": value, "step": 0.01}
    return {"type": "categorical", "choices": [value]}


def _normalize_probability_bounds(low: float, high: float) -> tuple[float, float]:
    low = max(0.0, low)
    high = min(1.0, high)
    if high < low:
        high = low
    return low, high


def _derive_search_spec(key: str, value, current_spec: dict | list | None) -> tuple[dict | None, str | None]:
    if isinstance(value, str):
        return {"type": "categorical", "choices": [value]}, None
    if isinstance(value, bool):
        return {"type": "categorical", "choices": [value]}, None

    if key == "imgsz":
        numeric = _safe_int(value)
        if numeric is None:
            return None, f"参数 {key} 建议值无法转换为整数"
        low = _round_imgsz(max(64, int(numeric * 0.9)))
        high = _round_imgsz(max(low, int(numeric * 1.1)))
        if high <= low:
            high = low + 32
        return {"type": "int", "min": low, "max": high, "step": 32}, None

    if key in INTEGER_PARAM_KEYS:
        numeric = _safe_int(value)
        if numeric is None:
            return None, f"参数 {key} 建议值无法转换为整数"
        if key == "batch":
            low = max(1, int(numeric * 0.75))
            high = max(low + 1, int(round(numeric * 1.25)))
        else:
            low = max(0, int(numeric * 0.8))
            high = max(low + 2, int(round(numeric * 1.2)))
        return {"type": "int", "min": low, "max": high, "step": 1}, None

    numeric = _safe_float(value)
    if numeric is None:
        return _build_single_value_spec(value), None

    if key in PROBABILITY_PARAM_KEYS:
        low, high = _normalize_probability_bounds(numeric * 0.8, numeric * 1.2)
        if abs(high - low) < 0.02:
            low, high = _normalize_probability_bounds(numeric - 0.01, numeric + 0.01)
        return {"type": "float", "min": round(low, 6), "max": round(high, 6), "step": _float_step(key, current_spec if isinstance(current_spec, dict) else None)}, None

    low = numeric * 0.8
    high = numeric * 1.2
    if abs(high - low) < max(abs(numeric) * 0.05, 0.01):
        delta = max(abs(numeric) * 0.1, 0.01)
        low = numeric - delta
        high = numeric + delta
    if numeric >= 0:
        low = max(0.0, low)
    return {
        "type": "float",
        "min": round(low, 6),
        "max": round(max(low, high), 6),
        "step": _float_step(key, current_spec if isinstance(current_spec, dict) else None),
    }, None


def _build_hybrid_search_space(
    base_search_space: dict,
    next_config: dict,
) -> tuple[dict, list[str], list[str]]:
    effective_search_space = deepcopy(base_search_space or {})
    adjusted_parameters: list[str] = []
    warnings: list[str] = []

    for key, value in (next_config or {}).items():
        spec, warning = _derive_search_spec(key, value, effective_search_space.get(key))
        if warning:
            warnings.append(warning)
            continue
        if spec is None:
            warnings.append(f"参数 {key} 无法生成搜索空间，已跳过")
            continue
        effective_search_space[key] = spec
        adjusted_parameters.append(key)

    return effective_search_space, adjusted_parameters, warnings


def _default_hybrid_plan_name(trial: Trial) -> str:
    suffix = _now().strftime("%Y%m%d-%H%M%S")
    trial_label = trial.exp_no or f"Trial{trial.id}"
    return f"AI-Optimize-{trial_label}-{suffix}"


def _build_hybrid_preview(db: Session, trial: Trial) -> HybridOptimizationResponse:
    if trial.status != "completed":
        raise HTTPException(status_code=400, detail="仅已完成的 Trial 支持启动混合优化搜索")

    analysis = _latest_analysis(db, trial.id)
    if not analysis or analysis.status != "completed":
        raise HTTPException(status_code=400, detail="当前 Trial 还没有可用的 AI 调参建议")

    payload = analysis.analysis_json or {}
    next_config = payload.get("next_config") or {}
    if not next_config:
        raise HTTPException(status_code=400, detail="当前 AI 建议没有生成 next_config，无法启动混合优化搜索")

    source_plan = db.query(TrainingPlan).filter(TrainingPlan.id == trial.plan_id).first()
    if not source_plan:
        raise HTTPException(status_code=404, detail="来源训练计划不存在")

    merged_config = dict(trial.config or {})
    merged_config.update(next_config)

    source_search_space = source_plan.search_space or {}
    effective_search_space, adjusted_parameters, warnings = _build_hybrid_search_space(source_search_space, next_config)
    if not effective_search_space:
        raise HTTPException(status_code=400, detail="无法根据 AI 建议生成有效搜索空间")

    max_trials = source_plan.max_trials or 8
    gpu_ids = source_plan.gpu_ids or (settings.GPU_IDS[:1] or [0])

    return HybridOptimizationResponse(
        source_trial_id=trial.id,
        source_plan_id=source_plan.id,
        analysis_id=analysis.id or 0,
        plan_name=_default_hybrid_plan_name(trial),
        strategy="glm_bayes_search",
        training_mode=source_plan.training_mode or "standard",
        project_id=source_plan.project_id,
        task_id=source_plan.task_id,
        dataset_version_id=source_plan.dataset_version_id,
        base_model_id=source_plan.base_model_id,
        gpu_ids=gpu_ids,
        max_parallel_trials=1,
        max_trials=max_trials,
        max_duration_minutes=source_plan.max_duration_minutes,
        config=merged_config,
        search_space=effective_search_space,
        init_source_type=source_plan.init_source_type or "base_model",
        init_source_trial_id=source_plan.init_source_trial_id,
        teacher_source_type=source_plan.teacher_source_type,
        teacher_base_model_id=source_plan.teacher_base_model_id,
        teacher_trial_id=source_plan.teacher_trial_id,
        freeze_mode=source_plan.freeze_mode or "none",
        freeze_layers=source_plan.freeze_layers or [],
        distill_config=normalize_distill_config(source_plan.distill_config),
        warnings=warnings + [f"本轮 AI 建议将收缩以下参数范围: {', '.join(adjusted_parameters)}"] if adjusted_parameters else warnings,
        startable=True,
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


def _analysis_resp(analysis: TrialAnalysis | None, trial: Trial) -> TrialAnalysisResponse:
    if analysis is None:
        return TrialAnalysisResponse(
            trial_id=trial.id,
            plan_id=trial.plan_id,
            project_id=trial.plan.project_id,
            status="not_started",
        )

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


@router.get("", response_model=PaginatedResponse[TrialResponse])
def list_trials(
    plan_id: Optional[int] = None, project_id: Optional[int] = None, task_id: Optional[int] = None, status: Optional[str] = None,
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc"),
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    q = db.query(Trial)
    joined_plan = False
    if plan_id:
        q = q.filter(Trial.plan_id == plan_id)
    if project_id:
        if not joined_plan:
            q = q.join(TrainingPlan, Trial.plan_id == TrainingPlan.id)
            joined_plan = True
        q = q.filter(TrainingPlan.project_id == project_id)
    if task_id:
        if not joined_plan:
            q = q.join(TrainingPlan, Trial.plan_id == TrainingPlan.id)
            joined_plan = True
        q = q.filter(TrainingPlan.task_id == task_id)
    if status:
        q = q.filter(Trial.status == status)
    total = q.count()
    sort_column = {
        "created_at": Trial.created_at,
        "map50": Trial.map50,
        "duration_sec": Trial.duration_sec,
    }.get(sort_by, Trial.created_at)
    if sort_by == "map50":
        q = q.order_by(
            case((Trial.map50.is_(None), 1), else_=0).asc(),
            desc(Trial.map50),
            desc(Trial.created_at),
        )
    else:
        q = q.order_by(asc(sort_column) if sort_order == "asc" else desc(sort_column))
    items = q.offset(skip).limit(page_size).all()
    return PaginatedResponse(total=total, page=page, page_size=page_size, items=[_resp(t) for t in items])


@router.get("/{trial_id}", response_model=TrialResponse)
def get_trial(trial_id: int, db: Session = Depends(get_db)):
    t = trial_repo.get_by_id(db, trial_id)
    if not t:
        raise HTTPException(status_code=404, detail="Trial 不存在")
    return _resp(t)


@router.get("/{trial_id}/metrics")
def get_trial_metrics(trial_id: int, db: Session = Depends(get_db)):
    t = trial_repo.get_by_id(db, trial_id)
    if not t:
        raise HTTPException(status_code=404, detail="Trial 不存在")
    live = _effective_live_status(t)
    log_text, _, _, _, _ = _read_log_text(t, tail_bytes=DEFAULT_LOG_TAIL_BYTES, tail_lines=DEFAULT_LOG_TAIL_LINES)
    live_metrics = _merge_live_metrics(t, log_text)
    return {
        "trial_id": t.id,
        "exp_no": t.exp_no,
        "status": _map_status(live.get("status"), t.status),
        "live_status": live.get("status"),
        "live_message": live.get("message"),
        "live_progress": live.get("progress"),
        "live_updated_at": live.get("updated_at"),
        "live_metrics": live_metrics,
        "map50": live_metrics.get("map50"),
        "map50_95": live_metrics.get("map50_95"),
        "precision": live_metrics.get("precision"),
        "recall": live_metrics.get("recall"),
        "f1": live_metrics.get("f1"),
        "per_class_ap": t.per_class_ap or {},
        "log_path": t.log_path,
        "results_csv_path": t.results_csv_path,
    }


@router.get("/{trial_id}/logs")
def get_trial_logs(
    trial_id: int,
    tail_bytes: int = Query(DEFAULT_LOG_TAIL_BYTES, ge=1, le=MAX_LOG_TAIL_BYTES),
    tail_lines: int = Query(DEFAULT_LOG_TAIL_LINES, ge=1, le=MAX_LOG_TAIL_LINES),
    db: Session = Depends(get_db),
):
    t = trial_repo.get_by_id(db, trial_id)
    if not t:
        raise HTTPException(status_code=404, detail="Trial 不存在")
    live = _effective_live_status(t)
    log_text, log_path, updated_at, file_size, truncated = _read_log_text(
        t,
        tail_bytes=tail_bytes,
        tail_lines=tail_lines,
    )
    live_metrics = _merge_live_metrics(t, log_text)
    return {
        "trial_id": t.id,
        "status": _map_status(live.get("status"), t.status),
        "live_status": live.get("status"),
        "live_message": live.get("message"),
        "live_progress": live.get("progress"),
        "live_metrics": live_metrics,
        "map50": live_metrics.get("map50"),
        "map50_95": live_metrics.get("map50_95"),
        "precision": live_metrics.get("precision"),
        "recall": live_metrics.get("recall"),
        "f1": live_metrics.get("f1"),
        "log": log_text,
        "log_path": log_path,
        "updated_at": updated_at,
        "file_size": file_size,
        "truncated": truncated,
        "tail_bytes": tail_bytes,
        "tail_lines": tail_lines,
    }


@router.get("/{trial_id}/log")
def get_trial_log_alias(trial_id: int, db: Session = Depends(get_db)):
    return get_trial_logs(trial_id=trial_id, db=db)


@router.post("/{trial_id}/cancel", response_model=MessageResponse)
def cancel_trial(trial_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    t = trial_repo.get_by_id(db, trial_id)
    if not t:
        raise HTTPException(status_code=404, detail="Trial 不存在")
    status = _map_status(_load_live_status(t.id).get("status"), t.status)
    if t.status in TERMINAL_STATUSES and status in TERMINAL_STATUSES:
        raise HTTPException(status_code=400, detail="当前状态不可取消")

    t.status = "cancelled"
    t.finished_at = _now()

    plan = t.plan
    if plan:
        active_sibling_count = (
            db.query(Trial)
            .filter(
                Trial.plan_id == t.plan_id,
                Trial.id != t.id,
                Trial.status.in_(ACTIVE_TRIAL_STATUSES),
            )
            .count()
        )
        if active_sibling_count == 0 and plan.status == "running":
            plan.status = "paused"
            plan.finished_at = _now()

    db.commit()
    _send_task("app.tasks.training.cancel_trial", {"trial_id": trial_id})
    return MessageResponse(message="Trial 已取消", id=t.id)


@router.delete("/{trial_id}", response_model=MessageResponse)
def delete_trial(trial_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    trial = trial_repo.get_by_id(db, trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="Trial 不存在")

    if trial.status not in TERMINAL_STATUSES:
        raise HTTPException(status_code=400, detail="运行中的任务不能删除，请先停止")
    if _is_trial_container_running(trial):
        raise HTTPException(status_code=400, detail="训练容器仍在运行，请先停止后再删除")

    registered_count = (
        db.query(ModelRegistration)
        .outerjoin(ModelArtifact, ModelRegistration.artifact_id == ModelArtifact.id)
        .filter(or_(ModelRegistration.trial_id == trial_id, ModelArtifact.trial_id == trial_id))
        .count()
    )
    if registered_count:
        raise HTTPException(status_code=400, detail="该 Trial 已注册为模型，不能删除")

    plan_id = int(trial.plan_id)
    trial_root = TRIAL_DATA_ROOT / f"trial_{trial_id}"
    if trial_root.exists():
        try:
            shutil.rmtree(trial_root)
        except OSError as exc:
            raise HTTPException(status_code=500, detail=f"删除 Trial 文件失败: {exc}") from exc

    db.delete(trial)
    _refresh_plan_stats(db, plan_id)
    db.commit()
    return MessageResponse(message="Trial 已删除", id=trial_id)


@router.get("/{trial_id}/analysis", response_model=TrialAnalysisResponse)
def get_trial_analysis(trial_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    trial = trial_repo.get_by_id(db, trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="Trial 不存在")
    analysis = (
        db.query(TrialAnalysis)
        .filter(TrialAnalysis.trial_id == trial_id)
        .order_by(TrialAnalysis.created_at.desc(), TrialAnalysis.id.desc())
        .first()
    )
    return _analysis_resp(analysis, trial)


@router.post("/{trial_id}/analysis", response_model=MessageResponse)
def create_trial_analysis(trial_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    trial = trial_repo.get_by_id(db, trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="Trial 不存在")
    if trial.status != "completed":
        raise HTTPException(status_code=400, detail="仅已完成的 Trial 支持生成 AI 调参建议")
    _send_task("app.tasks.analysis.analyze_trial", {"trial_id": trial_id, "force": True})
    return MessageResponse(message="AI 调参分析任务已提交", id=trial.id)


@router.get("/{trial_id}/hybrid-optimization-preview", response_model=HybridOptimizationResponse)
def get_hybrid_optimization_preview(
    trial_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    trial = trial_repo.get_by_id(db, trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="Trial 不存在")
    return _build_hybrid_preview(db, trial)


@router.post("/{trial_id}/start-hybrid-optimization", response_model=HybridOptimizationResponse)
def start_hybrid_optimization(
    trial_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    trial = trial_repo.get_by_id(db, trial_id)
    if not trial:
        raise HTTPException(status_code=404, detail="Trial 不存在")

    preview = _build_hybrid_preview(db, trial)
    source_plan = db.query(TrainingPlan).filter(TrainingPlan.id == trial.plan_id).first()
    analysis = _latest_analysis(db, trial.id)
    adjusted_parameters = list((analysis.analysis_json or {}).get("next_config", {}).keys()) if analysis else []
    hybrid_state = {
        "seed_trial_id": trial.id,
        "base_search_space": preview.search_space,
        "effective_search_space": preview.search_space,
        "processed_trial_ids": [trial.id],
        "last_analysis_id": analysis.id if analysis else None,
        "last_adjusted_parameters": adjusted_parameters,
        "glm_adjustment_count": 1 if adjusted_parameters else 0,
        "last_glm_status": "applied" if adjusted_parameters else "skipped",
        "last_glm_error": "",
        "last_glm_updated_at": to_iso(analysis.finished_at or analysis.created_at) if analysis else None,
    }

    plan = TrainingPlan(
        project_id=preview.project_id,
        task_id=preview.task_id,
        name=preview.plan_name,
        dataset_version_id=preview.dataset_version_id,
        base_model_id=preview.base_model_id,
        strategy="glm_bayes_search",
        training_mode=preview.training_mode,
        status="running",
        gpu_ids=preview.gpu_ids,
        max_parallel_trials=1,
        config=preview.config,
        search_space=preview.search_space,
        init_source_type=preview.init_source_type,
        init_source_trial_id=preview.init_source_trial_id,
        teacher_source_type=preview.teacher_source_type,
        teacher_base_model_id=preview.teacher_base_model_id,
        teacher_trial_id=preview.teacher_trial_id,
        freeze_mode=preview.freeze_mode,
        freeze_layers=preview.freeze_layers,
        distill_config=preview.distill_config,
        hybrid_state=hybrid_state,
        max_trials=preview.max_trials,
        max_duration_minutes=preview.max_duration_minutes,
        notes=f"来源 Trial {trial.id} / Plan {source_plan.id if source_plan else trial.plan_id} 的 AI 混合优化搜索",
        started_at=_now(),
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    _send_task("app.tasks.training.start_plan", {"plan_id": plan.id})

    return HybridOptimizationResponse(
        **preview.model_dump(exclude={"created_plan_id", "started"}),
        created_plan_id=plan.id,
        started=True,
    )
