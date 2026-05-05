"""系统摘要与监控 API"""

from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
from pathlib import Path
import logging
import re
import threading
import time
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_current_user
from app.config import settings
from app.models.base import get_db
from app.models.base_model import BaseModel
from app.models.dataset import Dataset, DatasetVersion, QcRecord
from app.models.model_registration import ModelRegistration
from app.models.project import Project
from app.models.training_plan import TrainingPlan, Trial
from app.models.training_task import TrainingTask
from app.models.trial_analysis import TrialAnalysis
from app.models.system_llm_config import SystemLlmConfig
from app.models.user import User
from app.schemas.trial_analysis import LlmUsageResponse
from app.schemas.system import (
    LlmConnectivityTestResponse,
    LlmConfigResponse,
    LlmConfigUpdateRequest,
    LlmConfigUpdateResponse,
    WorkspaceDatasetItem,
    WorkspaceOverviewCounts,
    WorkspaceOverviewResponse,
    WorkspaceProjectItem,
    WorkspaceRunningTrialItem,
    WorkspaceTrainingTaskItem,
)
from app.schemas.common import to_iso
from app.utils.llm_runtime import (
    get_runtime_llm_config,
    get_stored_llm_config,
    mask_api_key,
    normalize_provider,
    provider_defaults,
)

router = APIRouter(prefix="/system", tags=["系统"])
logger = logging.getLogger(__name__)

HOST_PROC_FALLBACK = Path("/proc")
DISK_DEVICE_RE = re.compile(r"^(sd[a-z]+|vd[a-z]+|xvd[a-z]+|nvme\d+n\d+|md\d+|mmcblk\d+)$")
METRIC_CACHE_LOCK = threading.Lock()
METRIC_CACHE: dict[str, dict[str, float]] = {}
LLM_RUNTIME_RESTART_CONTAINERS = ["worker-orchestrator", "backend-api"]
WORKSPACE_OVERVIEW_LIMIT = 5
ACTIVE_TRIAL_STATUSES = ("queued", "preparing", "ready", "training", "running", "exporting", "benchmarking", "reporting")


def _base64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("utf-8")


def _build_zhipu_jwt_token(api_key: str, ttl_seconds: int = 3600) -> str:
    key_id, secret = api_key.split(".", 1)
    now_ms = int(time.time() * 1000)
    payload = {
        "api_key": key_id,
        "exp": now_ms + ttl_seconds * 1000,
        "timestamp": now_ms,
    }
    header = {"alg": "HS256", "sign_type": "SIGN", "typ": "JWT"}
    header_b64 = _base64url(json.dumps(header, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    payload_b64 = _base64url(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("utf-8")
    signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_base64url(signature)}"


def _is_zhipu_legacy_key(provider: str, base_url: str, api_key: str) -> bool:
    return "." in (api_key or "") and ((provider or "").lower() == "zhipu" or "bigmodel.cn" in (base_url or "").lower())


def _extract_llm_api_error(response: httpx.Response) -> tuple[str | None, str]:
    fallback = response.text.strip() or f"HTTP {response.status_code}"
    try:
        body = response.json()
    except ValueError:
        return None, fallback[:500]
    error = body.get("error")
    if isinstance(error, dict):
        code = str(error.get("code") or "").strip() or None
        message = str(error.get("message") or "").strip() or fallback
        return code, message[:500]
    return None, str(body.get("message") or fallback).strip()[:500]


def _classify_llm_http_error(status_code: int, code: str | None, message: str) -> tuple[str, bool, str]:
    text = f"{code or ''} {message or ''}".lower()
    if status_code == 401:
        return "auth_error", False, f"LLM API 鉴权失败(401)：{message}"
    if status_code == 403:
        return "permission_error", False, f"LLM API 无权限(403)：{message}"
    if status_code == 404:
        return "endpoint_error", False, f"LLM API endpoint 不存在(404)：{message}"
    if status_code == 429:
        quota_keywords = ("余额不足", "无可用资源包", "资源包", "insufficient", "quota", "balance")
        if any(keyword in text for keyword in quota_keywords):
            return "insufficient_quota", False, (
                f"LLM API 资源不可用(429)：{message}。"
                "请检查智谱账户资源包、API Key 绑定项目和当前模型权限。"
            )
        return "rate_limit", True, f"LLM API 请求频率受限(429)：{message}"
    if status_code in {400, 422}:
        model_keywords = ("model", "模型", "not found", "不存在", "unsupported")
        if any(keyword in text for keyword in model_keywords):
            return "model_error", False, f"LLM API 模型不可用({status_code})：{message}"
    if status_code >= 500:
        return "server_error", True, f"LLM API 服务端错误(HTTP {status_code})：{message}"
    return "api_error", False, f"LLM API 调用失败(HTTP {status_code}{f', code={code}' if code else ''})：{message}"


def _visible_gpu_ids() -> list[int]:
    return settings.GPU_IDS


def _require_admin(user: User) -> None:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="权限不足")


def _host_proc_root() -> Path:
    candidate = Path(settings.HOST_PROC_PATH)
    return candidate if candidate.exists() else HOST_PROC_FALLBACK


def _read_text(path: Path) -> str:
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def _read_cpu_percent(proc_root: Path) -> float:
    first_line = _read_text(proc_root / "stat").splitlines()[0]
    values = [int(item) for item in first_line.split()[1:]]
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    total = sum(values)
    now = time.monotonic()

    with METRIC_CACHE_LOCK:
        previous = METRIC_CACHE.get("cpu")
        METRIC_CACHE["cpu"] = {"time": now, "total": float(total), "idle": float(idle)}

    if not previous:
        return 0.0

    total_delta = total - previous["total"]
    idle_delta = idle - previous["idle"]
    if total_delta <= 0:
        return 0.0
    return round(max(0.0, min(100.0, (1.0 - idle_delta / total_delta) * 100.0)), 2)


def _read_memory_snapshot(proc_root: Path) -> dict[str, float]:
    data: dict[str, int] = {}
    for line in _read_text(proc_root / "meminfo").splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        number = value.strip().split()[0]
        if number.isdigit():
            data[key] = int(number) * 1024

    total = data.get("MemTotal", 0)
    available = data.get("MemAvailable", data.get("MemFree", 0) + data.get("Buffers", 0) + data.get("Cached", 0))
    used = max(total - available, 0)
    percent = round((used / total) * 100.0, 2) if total else 0.0
    return {
        "total_bytes": float(total),
        "used_bytes": float(used),
        "available_bytes": float(available),
        "percent": percent,
    }


def _read_disk_totals(proc_root: Path) -> tuple[int, int]:
    read_bytes = 0
    write_bytes = 0
    for line in _read_text(proc_root / "diskstats").splitlines():
        fields = line.split()
        if len(fields) < 10:
            continue
        name = fields[2]
        if not DISK_DEVICE_RE.match(name):
            continue
        read_bytes += int(fields[5]) * 512
        write_bytes += int(fields[9]) * 512
    return read_bytes, write_bytes


def _read_counter_rate(cache_key: str, read_total: int, write_total: int) -> tuple[float, float]:
    now = time.monotonic()
    with METRIC_CACHE_LOCK:
        previous = METRIC_CACHE.get(cache_key)
        METRIC_CACHE[cache_key] = {
            "time": now,
            "read_total": float(read_total),
            "write_total": float(write_total),
        }

    if not previous:
        return 0.0, 0.0

    elapsed = now - previous["time"]
    if elapsed <= 0:
        return 0.0, 0.0

    read_rate = max(0.0, (read_total - previous["read_total"]) / elapsed)
    write_rate = max(0.0, (write_total - previous["write_total"]) / elapsed)
    return round(read_rate, 2), round(write_rate, 2)


def _read_disk_rates(proc_root: Path) -> dict[str, float]:
    read_total, write_total = _read_disk_totals(proc_root)
    read_rate, write_rate = _read_counter_rate("disk", read_total, write_total)
    return {
        "read_bytes_per_sec": read_rate,
        "write_bytes_per_sec": write_rate,
    }


def _docker_client() -> httpx.Client:
    transport = httpx.HTTPTransport(uds=settings.DOCKER_SOCKET_PATH)
    return httpx.Client(transport=transport, base_url="http://docker", timeout=5.0)


def _restart_container(container_name: str) -> None:
    with _docker_client() as client:
        response = client.post(f"/containers/{container_name}/restart", params={"t": "3"})
        response.raise_for_status()


def _restart_llm_runtime_containers() -> None:
    time.sleep(0.8)
    for container_name in LLM_RUNTIME_RESTART_CONTAINERS:
        try:
            logger.info("应用新的 LLM 配置，重启容器: %s", container_name)
            _restart_container(container_name)
            if container_name == "worker-orchestrator":
                time.sleep(0.5)
        except Exception as exc:
            logger.exception("重启容器失败 %s: %s", container_name, exc)


def _schedule_llm_runtime_restart() -> None:
    threading.Thread(target=_restart_llm_runtime_containers, daemon=True).start()


def _llm_config_response(db: Session) -> LlmConfigResponse:
    runtime = get_runtime_llm_config(db)
    return LlmConfigResponse(
        provider=runtime.provider,
        model=runtime.model,
        base_url=runtime.base_url,
        api_key_masked=mask_api_key(runtime.api_key),
        has_api_key=bool(runtime.api_key),
        enabled=runtime.enabled,
        source=runtime.source,
        updated_at=to_iso(runtime.updated_at),
    )


def _read_minio_network_rates() -> dict[str, Any]:
    socket_path = Path(settings.DOCKER_SOCKET_PATH)
    if not socket_path.exists():
        return {
            "available": False,
            "container_name": settings.MONITORING_MINIO_CONTAINER_NAME,
            "read_bytes_per_sec": 0.0,
            "write_bytes_per_sec": 0.0,
        }

    try:
        with _docker_client() as client:
            response = client.get(
                f"/containers/{settings.MONITORING_MINIO_CONTAINER_NAME}/stats",
                params={"stream": "false"},
            )
            response.raise_for_status()
            payload = response.json()
    except Exception:
        return {
            "available": False,
            "container_name": settings.MONITORING_MINIO_CONTAINER_NAME,
            "read_bytes_per_sec": 0.0,
            "write_bytes_per_sec": 0.0,
        }

    networks = payload.get("networks") or {}
    rx_total = 0
    tx_total = 0
    for stats in networks.values():
        rx_total += int(stats.get("rx_bytes") or 0)
        tx_total += int(stats.get("tx_bytes") or 0)

    # 从 MinIO 服务视角看：对象读取对应网络发出(tx)，对象写入对应网络接收(rx)。
    read_rate, write_rate = _read_counter_rate("minio", tx_total, rx_total)
    return {
        "available": True,
        "container_name": settings.MONITORING_MINIO_CONTAINER_NAME,
        "read_bytes_per_sec": read_rate,
        "write_bytes_per_sec": write_rate,
    }


def _collect_gpu_items(include_temperature: bool = False) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    try:
        import pynvml

        pynvml.nvmlInit()
        for gpu_id in _visible_gpu_ids():
            handle = pynvml.nvmlDeviceGetHandleByIndex(gpu_id)
            mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
            util = pynvml.nvmlDeviceGetUtilizationRates(handle)
            item = {
                "id": gpu_id,
                "name": pynvml.nvmlDeviceGetName(handle),
                "memory_total_mb": int(mem.total / 1024 / 1024),
                "memory_used_mb": int(mem.used / 1024 / 1024),
                "gpu_utilization": int(util.gpu),
            }
            if include_temperature:
                try:
                    item["temperature_c"] = int(
                        pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                    )
                except Exception:
                    item["temperature_c"] = None
            items.append(item)
    except Exception:
        items = [{"id": gpu_id, "name": f"GPU {gpu_id}"} for gpu_id in _visible_gpu_ids()]
    return items


@router.get("/summary")
def get_system_summary(db: Session = Depends(get_db)):
    return {
        "app_name": settings.APP_NAME,
        "data_root": settings.DATA_ROOT,
        "database": {
            "host": settings.POSTGRES_HOST,
            "port": settings.POSTGRES_PORT,
            "name": settings.POSTGRES_DB,
        },
        "redis": {
            "host": settings.REDIS_HOST,
            "port": settings.REDIS_PORT,
        },
        "minio": {
            "endpoint": settings.MINIO_ENDPOINT,
            "bucket": settings.MINIO_BUCKET,
        },
        "counts": {
            "projects": db.query(Project).count(),
            "datasets": db.query(Dataset).count(),
            "dataset_versions": db.query(DatasetVersion).count(),
            "qc_records": db.query(QcRecord).count(),
            "training_plans": db.query(TrainingPlan).count(),
            "trials": db.query(Trial).count(),
            "models": db.query(ModelRegistration).count(),
            "base_models": db.query(BaseModel).count(),
        },
    }


@router.get("/workspace-overview", response_model=WorkspaceOverviewResponse)
def get_workspace_overview(db: Session = Depends(get_db)) -> WorkspaceOverviewResponse:
    counts = WorkspaceOverviewCounts(
        datasets=db.query(Dataset).count(),
        projects=db.query(Project).count(),
        training_tasks=db.query(TrainingTask).count(),
        running_trials=db.query(Trial).filter(Trial.status.in_(ACTIVE_TRIAL_STATUSES)).count(),
    )

    recent_projects = (
        db.query(Project)
        .order_by(Project.updated_at.desc(), Project.id.desc())
        .limit(WORKSPACE_OVERVIEW_LIMIT)
        .all()
    )
    recent_datasets = (
        db.query(Dataset)
        .options(selectinload(Dataset.project), selectinload(Dataset.versions))
        .order_by(Dataset.updated_at.desc(), Dataset.id.desc())
        .limit(WORKSPACE_OVERVIEW_LIMIT)
        .all()
    )
    recent_training_tasks = (
        db.query(TrainingTask)
        .options(
            selectinload(TrainingTask.project),
            selectinload(TrainingTask.dataset_version),
            selectinload(TrainingTask.base_model),
        )
        .order_by(TrainingTask.updated_at.desc(), TrainingTask.id.desc())
        .limit(WORKSPACE_OVERVIEW_LIMIT)
        .all()
    )
    running_trials = (
        db.query(Trial)
        .join(TrainingPlan, Trial.plan_id == TrainingPlan.id)
        .options(
            selectinload(Trial.plan).selectinload(TrainingPlan.project),
            selectinload(Trial.plan).selectinload(TrainingPlan.task),
        )
        .filter(Trial.status.in_(ACTIVE_TRIAL_STATUSES))
        .order_by(Trial.updated_at.desc(), Trial.id.desc())
        .limit(WORKSPACE_OVERVIEW_LIMIT)
        .all()
    )

    return WorkspaceOverviewResponse(
        counts=counts,
        recent_datasets=[
            WorkspaceDatasetItem(
                id=item.id,
                project_id=item.project_id,
                project_name=item.project.name if item.project else "",
                name=item.name,
                current_version=item.current_version or "",
                latest_version_status=(item.versions[0].status if item.versions else ""),
                updated_at=to_iso(item.updated_at),
            )
            for item in recent_datasets
        ],
        recent_projects=[
            WorkspaceProjectItem(
                id=item.id,
                name=item.name,
                task_type=item.task_type or "",
                status=item.status or "",
                description=item.description or "",
                updated_at=to_iso(item.updated_at),
            )
            for item in recent_projects
        ],
        recent_training_tasks=[
            WorkspaceTrainingTaskItem(
                id=item.id,
                project_id=item.project_id,
                project_name=item.project.name if item.project else "",
                name=item.name,
                status=item.status or "",
                dataset_version_id=item.dataset_version_id,
                dataset_version_label=(item.dataset_version.version if item.dataset_version else ""),
                base_model_id=item.base_model_id,
                base_model_label=(
                    item.base_model.display_name or item.base_model.name
                    if item.base_model else ""
                ),
                updated_at=to_iso(item.updated_at),
            )
            for item in recent_training_tasks
        ],
        running_trials=[
            WorkspaceRunningTrialItem(
                id=item.id,
                exp_no=item.exp_no,
                status=item.status or "",
                plan_id=item.plan_id,
                plan_name=item.plan.name if item.plan else "",
                project_id=item.plan.project_id if item.plan else None,
                project_name=item.plan.project.name if item.plan and item.plan.project else "",
                task_id=item.plan.task_id if item.plan else None,
                task_name=item.plan.task.name if item.plan and item.plan.task else "",
                started_at=to_iso(item.started_at),
                created_at=to_iso(item.created_at),
            )
            for item in running_trials
        ],
    )


@router.get("/gpus")
def get_system_gpus() -> list[dict[str, Any]]:
    return _collect_gpu_items(include_temperature=False)


@router.get("/llm-usage", response_model=LlmUsageResponse)
def get_llm_usage(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> LlmUsageResponse:
    _require_admin(user)
    runtime = get_runtime_llm_config(db)

    items = db.query(TrialAnalysis).all()
    return LlmUsageResponse(
        enabled=runtime.enabled,
        provider=runtime.provider,
        model=runtime.model,
        total_analyses=len(items),
        completed_analyses=sum(1 for item in items if item.status == "completed"),
        failed_analyses=sum(1 for item in items if item.status in {"failed", "disabled"}),
        prompt_tokens=sum(int(item.prompt_tokens or 0) for item in items),
        completion_tokens=sum(int(item.completion_tokens or 0) for item in items),
        estimated_cost=round(sum(float(item.estimated_cost or 0.0) for item in items), 6),
    )


@router.get("/llm-config", response_model=LlmConfigResponse)
def get_llm_config(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> LlmConfigResponse:
    _require_admin(user)
    return _llm_config_response(db)


@router.post("/llm-config/test", response_model=LlmConnectivityTestResponse)
def test_llm_config(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> LlmConnectivityTestResponse:
    _require_admin(user)
    runtime = get_runtime_llm_config(db)
    if not runtime.enabled:
        return LlmConnectivityTestResponse(
            ok=False,
            provider=runtime.provider,
            model=runtime.model,
            base_url=runtime.base_url,
            category="disabled",
            message="未配置有效的 LLM API Key",
        )

    url = runtime.base_url.rstrip("/") + "/chat/completions"
    payload: dict[str, Any] = {
        "model": runtime.model,
        "messages": [
            {"role": "system", "content": "你是连通性测试助手。必须只返回 JSON。"},
            {"role": "user", "content": "请返回 {\"ok\": true}。"},
        ],
        "temperature": 0.0,
        "top_p": 0.7,
        "max_tokens": 32,
    }
    provider = (runtime.provider or "").lower()
    model = (runtime.model or "").lower()
    base_url = (runtime.base_url or "").lower()
    if provider == "autodl" or model.startswith("glm-5") or "autodl.art" in base_url or "z.ai" in base_url:
        payload["thinking"] = {"type": "disabled"}

    auth_attempts: list[tuple[str, dict[str, str]]] = []
    if _is_zhipu_legacy_key(runtime.provider, runtime.base_url, runtime.api_key):
        auth_attempts.append(("jwt", {
            "Authorization": f"Bearer {_build_zhipu_jwt_token(runtime.api_key)}",
            "Content-Type": "application/json",
        }))
    auth_attempts.append(("bearer", {
        "Authorization": f"Bearer {runtime.api_key}",
        "Content-Type": "application/json",
    }))

    last_result: LlmConnectivityTestResponse | None = None
    with httpx.Client(timeout=settings.LLM_TIMEOUT_SEC_EFFECTIVE) as client:
        for auth_method, headers in auth_attempts:
            try:
                response = client.post(url, headers=headers, json=payload)
            except Exception as exc:  # noqa: BLE001
                return LlmConnectivityTestResponse(
                    ok=False,
                    provider=runtime.provider,
                    model=runtime.model,
                    base_url=runtime.base_url,
                    auth_method=auth_method,
                    category="network_error",
                    message=f"LLM 连通性测试请求失败：{exc}",
                )
            if not response.is_error:
                return LlmConnectivityTestResponse(
                    ok=True,
                    provider=runtime.provider,
                    model=runtime.model,
                    base_url=runtime.base_url,
                    auth_method=auth_method,
                    status_code=response.status_code,
                    category="ok",
                    message="LLM 连通性测试通过",
                )

            code, message = _extract_llm_api_error(response)
            category, _retryable, formatted = _classify_llm_http_error(response.status_code, code, message)
            last_result = LlmConnectivityTestResponse(
                ok=False,
                provider=runtime.provider,
                model=runtime.model,
                base_url=runtime.base_url,
                auth_method=auth_method,
                status_code=response.status_code,
                category=category,
                message=formatted,
                raw_code=code,
            )
            if auth_method == "jwt" and category == "auth_error":
                continue
            break
    return last_result or LlmConnectivityTestResponse(
        ok=False,
        provider=runtime.provider,
        model=runtime.model,
        base_url=runtime.base_url,
        category="unknown",
        message="LLM 连通性测试未返回结果",
    )


@router.put("/llm-config", response_model=LlmConfigUpdateResponse)
def update_llm_config(
    req: LlmConfigUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LlmConfigUpdateResponse:
    _require_admin(user)

    try:
        provider = normalize_provider(req.provider)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    current = get_runtime_llm_config(db)
    stored = get_stored_llm_config(db)
    api_key = (req.api_key or "").strip()
    model = req.model.strip()
    base_url = req.base_url.strip()
    defaults = provider_defaults(provider)

    if not model:
        model = defaults.get("model", "")
    if not base_url:
        base_url = defaults.get("base_url", "")

    if provider != current.provider and not api_key:
        raise HTTPException(status_code=400, detail="切换供应商时必须重新填写 API Key")

    if not api_key:
        api_key = (stored.api_key if stored else current.api_key).strip()

    if not api_key:
        raise HTTPException(status_code=400, detail="API Key 不能为空")
    if not model:
        raise HTTPException(status_code=400, detail="模型名称不能为空")
    if not base_url.startswith("http://") and not base_url.startswith("https://"):
        raise HTTPException(status_code=400, detail="Base URL 必须以 http:// 或 https:// 开头")

    record = stored or SystemLlmConfig()
    record.provider = provider
    record.api_key = api_key
    record.model = model
    record.base_url = base_url
    if stored is None:
        db.add(record)
    db.commit()
    db.refresh(record)

    _schedule_llm_runtime_restart()

    return LlmConfigUpdateResponse(
        message="LLM 配置已保存，相关服务正在自动重启",
        provider=record.provider,
        model=record.model,
        base_url=record.base_url,
        api_key_masked=mask_api_key(record.api_key),
        has_api_key=bool(record.api_key),
        enabled=True,
        source="database",
        updated_at=to_iso(record.updated_at),
        restart_requested=True,
    )


@router.get("/monitoring/snapshot")
def get_monitoring_snapshot(user: User = Depends(get_current_user)) -> dict[str, Any]:
    _require_admin(user)

    proc_root = _host_proc_root()
    scope = "host" if proc_root != HOST_PROC_FALLBACK else "container"
    cpu_percent = _read_cpu_percent(proc_root)
    memory = _read_memory_snapshot(proc_root)
    disk = _read_disk_rates(proc_root)
    minio = _read_minio_network_rates()
    gpus = _collect_gpu_items(include_temperature=True)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "scope": scope,
        "cpu": {
            "percent": cpu_percent,
        },
        "memory": memory,
        "disk": disk,
        "minio": minio,
        "gpus": gpus,
    }
