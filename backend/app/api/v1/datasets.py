"""数据集 API"""

import shutil
import tarfile
import zipfile
import logging
import base64
import mimetypes
from pathlib import Path
from urllib.parse import quote
import yaml

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, selectinload
from typing import Optional
from minio import Minio

from app.models.base import get_db
from app.models.dataset import Dataset, DatasetVersion, QcRecord
from app.models.model_test import ModelTestTask
from app.models.project import Project
from app.models.training_plan import TrainingPlan
from app.models.training_task import TrainingTask
from app.models.user import User
from app.repositories.dataset_repo import dataset_repo, dataset_version_repo, qc_record_repo
from app.schemas.dataset import (
    DatasetCenterDatasetItem,
    DatasetCenterProjectDetailResponse,
    DatasetCenterProjectMeta,
    DatasetCenterProjectOverviewItem,
    DatasetCenterProjectSummary,
    DatasetCenterQcRecordItem,
    DatasetCenterVersionItem,
    DatasetAnnotationBox,
    DatasetAnnotationClassItem,
    DatasetAnnotationSampleItem,
    DatasetAnnotationSamplesResponse,
    DatasetCreate,
    DatasetResponse,
    DatasetVersionResponse,
    QcRecordResponse,
)
from app.schemas.common import PaginatedResponse, MessageResponse, to_iso
from app.api.deps import get_current_user
from app.config import settings

router = APIRouter(prefix="/datasets", tags=["数据集"])
logger = logging.getLogger(__name__)
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
PROCESSING_VERSION_STATUSES = {"uploading", "extracting", "validating", "syncing"}


def _find_dataset_root(path: Path) -> Path:
    children = list(path.iterdir())
    directories = [child for child in children if child.is_dir()]
    if len(directories) == 1:
        return directories[0]
    return path


def _count_images(path: Path) -> int:
    return sum(1 for file in path.rglob("*") if file.is_file() and file.suffix.lower() in IMAGE_EXTS)


def _resolve_dataset_root_from_yaml(data_yaml_path: Path, data: dict) -> Path:
    dataset_root = data_yaml_path.parent
    path_value = data.get("path") or "."
    if path_value != ".":
        candidate = Path(path_value)
        dataset_root = candidate if candidate.is_absolute() else (data_yaml_path.parent / candidate)
    return dataset_root.resolve()


def _resolve_split_entries(dataset_root: Path, raw_value) -> list[Path]:
    if not raw_value:
        return []
    values = raw_value if isinstance(raw_value, list) else [raw_value]
    resolved = []
    for item in values:
        candidate = Path(str(item))
        resolved.append(candidate if candidate.is_absolute() else (dataset_root / candidate))
    return resolved


def _count_images_in_entries(entries: list[Path]) -> int:
    count = 0
    for entry in entries:
        if entry.is_dir():
            count += sum(1 for file in entry.rglob("*") if file.is_file() and file.suffix.lower() in IMAGE_EXTS)
        elif entry.is_file():
            with entry.open("r", encoding="utf-8", errors="ignore") as handle:
                count += sum(1 for line in handle if line.strip())
    return count


def _extract_class_names(data: dict) -> dict[int, str]:
    names = data.get("names")
    if isinstance(names, list):
        return {index: str(value) for index, value in enumerate(names)}
    if isinstance(names, dict):
        normalized = {}
        for key, value in names.items():
            try:
                normalized[int(key)] = str(value)
            except (TypeError, ValueError):
                continue
        if normalized:
            return normalized
    nc = data.get("nc")
    if isinstance(nc, int) and nc > 0:
        return {index: str(index) for index in range(nc)}
    return {}


def _collect_label_stats(dataset_root: Path, class_names: dict[int, str]) -> tuple[int, int, dict[str, int]]:
    labels_root = dataset_root / "labels"
    if not labels_root.exists():
        return 0, len(class_names), {}

    total_annotations = 0
    class_distribution: dict[str, int] = {}
    class_ids = set(class_names.keys())

    for label_file in labels_root.rglob("*.txt"):
        total_annotations += 1
        try:
            with label_file.open("r", encoding="utf-8", errors="ignore") as handle:
                for raw_line in handle:
                    line = raw_line.strip()
                    if not line:
                        continue
                    class_token = line.split()[0]
                    try:
                        class_id = int(float(class_token))
                    except (TypeError, ValueError):
                        continue
                    class_ids.add(class_id)
                    class_name = class_names.get(class_id, str(class_id))
                    class_distribution[class_name] = class_distribution.get(class_name, 0) + 1
        except OSError:
            logger.warning("读取标签文件失败: %s", label_file)

    if not class_distribution and class_names:
        class_distribution = {name: 0 for _, name in sorted(class_names.items())}
    return total_annotations, len(class_ids), class_distribution


def _collect_dataset_stats(extracted_root: Path, data_yaml_path: Path) -> dict:
    with data_yaml_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}

    dataset_root = _resolve_dataset_root_from_yaml(data_yaml_path, data)
    train_images = _count_images_in_entries(_resolve_split_entries(dataset_root, data.get("train")))
    val_images = _count_images_in_entries(_resolve_split_entries(dataset_root, data.get("val")))
    test_images = _count_images_in_entries(_resolve_split_entries(dataset_root, data.get("test")))
    total_images = train_images + val_images + test_images
    if total_images <= 0:
        total_images = _count_images(extracted_root)

    class_names = _extract_class_names(data)
    total_annotations, class_count, class_distribution = _collect_label_stats(dataset_root, class_names)

    return {
        "total_images": total_images,
        "train_images": train_images,
        "val_images": val_images,
        "test_images": test_images,
        "total_annotations": total_annotations,
        "class_count": class_count,
        "class_distribution": class_distribution,
    }


def _get_dataset_version_or_404(db: Session, dataset_id: int, version_id: int) -> DatasetVersion:
    version = dataset_version_repo.get_by_id(db, version_id)
    if not version or version.dataset_id != dataset_id:
        raise HTTPException(status_code=404, detail="数据集版本不存在")
    return version


def _version_root(version: DatasetVersion) -> Path:
    base = Path(settings.DATA_ROOT) / "datasets" / str(version.dataset_id) / version.version
    if version.archive_path:
        archive_path = Path(version.archive_path)
        if archive_path.exists():
            base = archive_path.parent
    if version.data_yaml_path:
        candidate = Path(version.data_yaml_path)
        if not candidate.is_absolute():
            candidate = base / candidate.name
        if candidate.exists():
            return candidate.parent.resolve()
    data_yaml_files = list(base.rglob("data.yaml")) + list(base.rglob("data.yml"))
    if not data_yaml_files:
        raise HTTPException(status_code=404, detail="当前版本未找到 data.yaml，无法可视化")
    return data_yaml_files[0].parent.resolve()


def _load_dataset_yaml(version: DatasetVersion) -> tuple[Path, dict, dict[int, str]]:
    root = _version_root(version)
    yaml_path = root / "data.yaml"
    if not yaml_path.exists():
        yaml_path = root / "data.yml"
    if not yaml_path.exists():
        raise HTTPException(status_code=404, detail="当前版本未找到 data.yaml，无法可视化")
    with yaml_path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    return root, data, _extract_class_names(data)


def _encode_image_id(root: Path, image_path: Path) -> str:
    relative = image_path.resolve().relative_to(root.resolve()).as_posix()
    return base64.urlsafe_b64encode(relative.encode("utf-8")).decode("ascii").rstrip("=")


def _decode_image_id(root: Path, image_id: str) -> Path:
    try:
        padded = image_id + "=" * (-len(image_id) % 4)
        relative = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
    except Exception as exc:
        raise HTTPException(status_code=400, detail="图片标识无效") from exc
    image_path = (root / relative).resolve()
    try:
        image_path.relative_to(root.resolve())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="图片路径无效") from exc
    if not image_path.is_file() or image_path.suffix.lower() not in IMAGE_EXTS:
        raise HTTPException(status_code=404, detail="图片不存在")
    return image_path


def _image_entries_for_split(root: Path, data: dict, split: str) -> list[Path]:
    dataset_root = _resolve_dataset_root_from_yaml(root / "data.yaml", data)
    if not (root / "data.yaml").exists():
        dataset_root = _resolve_dataset_root_from_yaml(root / "data.yml", data)
    entries = _resolve_split_entries(dataset_root, data.get(split))
    image_paths: list[Path] = []
    for entry in entries:
        if entry.is_dir():
            image_paths.extend(path for path in entry.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTS)
        elif entry.is_file():
            if entry.suffix.lower() in IMAGE_EXTS:
                image_paths.append(entry)
            else:
                try:
                    with entry.open("r", encoding="utf-8", errors="ignore") as handle:
                        for line in handle:
                            item = line.strip()
                            if not item:
                                continue
                            candidate = Path(item)
                            path = candidate if candidate.is_absolute() else (dataset_root / candidate)
                            if path.is_file() and path.suffix.lower() in IMAGE_EXTS:
                                image_paths.append(path)
                except OSError:
                    logger.warning("读取图片列表失败: %s", entry)
    return sorted({path.resolve() for path in image_paths}, key=lambda item: item.as_posix())


def _label_path_for_image(root: Path, image_path: Path) -> Path:
    relative = image_path.resolve().relative_to(root.resolve())
    parts = list(relative.parts)
    if "images" in parts:
        parts[parts.index("images")] = "labels"
        return (root / Path(*parts)).with_suffix(".txt")
    return image_path.with_suffix(".txt")


def _read_yolo_annotations(root: Path, image_path: Path, class_names: dict[int, str]) -> list[DatasetAnnotationBox]:
    label_path = _label_path_for_image(root, image_path)
    if not label_path.exists():
        return []
    boxes: list[DatasetAnnotationBox] = []
    try:
        with label_path.open("r", encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                parts = line.strip().split()
                if len(parts) < 5:
                    continue
                try:
                    class_id = int(float(parts[0]))
                    x_center, y_center, width, height = [float(value) for value in parts[1:5]]
                except ValueError:
                    continue
                boxes.append(DatasetAnnotationBox(
                    class_id=class_id,
                    class_name=class_names.get(class_id, str(class_id)),
                    x_center=x_center,
                    y_center=y_center,
                    width=width,
                    height=height,
                ))
    except OSError:
        logger.warning("读取标注失败: %s", label_path)
    return boxes


def _thumbor_url_for_object(object_name: str) -> str:
    base_path = (settings.THUMBOR_PUBLIC_BASE_PATH or "/thumbor").rstrip("/")
    size = max(48, min(320, int(settings.THUMBOR_THUMBNAIL_SIZE or 160)))
    encoded_object = quote(object_name.lstrip("/"), safe="/")
    return f"{base_path}/unsafe/{size}x{size}/smart/{encoded_object}"


def _latest_qc_record(version: DatasetVersion) -> Optional[QcRecord]:
    records = list(version.qc_records or [])
    if not records:
        return None
    records.sort(key=lambda item: item.created_at or item.finished_at, reverse=True)
    return records[0]


def _build_version_item(version: DatasetVersion) -> DatasetCenterVersionItem:
    latest_qc = _latest_qc_record(version)
    return DatasetCenterVersionItem(
        id=version.id,
        dataset_id=version.dataset_id,
        version=version.version,
        status=version.status,
        total_images=version.total_images or 0,
        train_images=version.train_images or 0,
        val_images=version.val_images or 0,
        test_images=version.test_images or 0,
        total_annotations=version.total_annotations or 0,
        class_count=version.class_count or 0,
        class_distribution=version.class_distribution or {},
        size_bytes=version.size_bytes or 0,
        created_at=to_iso(version.created_at),
        latest_qc_status=latest_qc.status if latest_qc else "",
        latest_qc_score=latest_qc.score if latest_qc else None,
    )


def _build_dataset_center_payload(project: Project) -> tuple[DatasetCenterProjectSummary, list[DatasetCenterDatasetItem], list[DatasetCenterQcRecordItem]]:
    datasets_payload: list[DatasetCenterDatasetItem] = []
    recent_qc_records: list[DatasetCenterQcRecordItem] = []
    summary = DatasetCenterProjectSummary()
    class_ids: set[str] = set()

    for dataset in list(project.datasets or []):
        versions = list(dataset.versions or [])
        versions.sort(key=lambda item: item.created_at, reverse=True)
        latest_version = versions[0] if versions else None

        summary.dataset_count += 1
        summary.version_count += len(versions)

        if latest_version:
            summary.total_images += latest_version.total_images or 0
            summary.train_images += latest_version.train_images or 0
            summary.val_images += latest_version.val_images or 0
            summary.test_images += latest_version.test_images or 0
            summary.total_annotations += latest_version.total_annotations or 0
            class_ids.update((latest_version.class_distribution or {}).keys())

        for version in versions:
            if version.status in PROCESSING_VERSION_STATUSES:
                summary.processing_versions += 1
            if version.status == "failed":
                summary.failed_versions += 1
            for qc in list(version.qc_records or []):
                if qc.status == "completed":
                    summary.qc_completed_count += 1
                recent_qc_records.append(
                    DatasetCenterQcRecordItem(
                        id=qc.id,
                        dataset_version_id=qc.dataset_version_id,
                        dataset_id=dataset.id,
                        dataset_name=dataset.name,
                        version=version.version,
                        status=qc.status,
                        score=qc.score or 0,
                        total_images=qc.total_images or 0,
                        missing_annotations=qc.missing_annotations or 0,
                        empty_images=qc.empty_images or 0,
                        invalid_labels=qc.invalid_labels or 0,
                        issues=qc.issues or [],
                        created_at=to_iso(qc.created_at),
                        finished_at=to_iso(qc.finished_at),
                    )
                )

        datasets_payload.append(
            DatasetCenterDatasetItem(
                id=dataset.id,
                project_id=dataset.project_id,
                name=dataset.name,
                description=dataset.description or "",
                current_version=dataset.current_version or "",
                status=dataset.status,
                versions_count=len(versions),
                latest_version_status=latest_version.status if latest_version else "",
                latest_total_images=(latest_version.total_images or 0) if latest_version else 0,
                latest_train_images=(latest_version.train_images or 0) if latest_version else 0,
                latest_val_images=(latest_version.val_images or 0) if latest_version else 0,
                latest_test_images=(latest_version.test_images or 0) if latest_version else 0,
                latest_total_annotations=(latest_version.total_annotations or 0) if latest_version else 0,
                latest_class_count=(latest_version.class_count or 0) if latest_version else 0,
                updated_at=to_iso(dataset.updated_at),
                versions=[_build_version_item(version) for version in versions],
            )
        )

    summary.class_count = len(class_ids)
    datasets_payload.sort(key=lambda item: item.updated_at or "", reverse=True)
    recent_qc_records.sort(key=lambda item: item.created_at or "", reverse=True)
    return summary, datasets_payload, recent_qc_records[:10]


def _upload_directory_to_minio(root: Path, prefix: str):
    minio_client = Minio(
        settings.MINIO_ENDPOINT,
        access_key=settings.MINIO_ACCESS_KEY,
        secret_key=settings.MINIO_SECRET_KEY,
        secure=settings.MINIO_SECURE,
    )
    if not minio_client.bucket_exists(settings.MINIO_BUCKET):
        minio_client.make_bucket(settings.MINIO_BUCKET)

    for file in root.rglob("*"):
        if not file.is_file():
            continue
        object_name = f"{prefix}{file.relative_to(root).as_posix()}"
        minio_client.fput_object(settings.MINIO_BUCKET, object_name, str(file))


@router.get("", response_model=PaginatedResponse[DatasetResponse])
def list_datasets(
    project_id: Optional[int] = None,
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * page_size
    filters = {}
    if project_id:
        filters["project_id"] = project_id
    items = dataset_repo.get_list(db, skip=skip, limit=page_size, filters=filters)
    total = dataset_repo.count(db, filters=filters)
    return PaginatedResponse(
        total=total, page=page, page_size=page_size,
        items=[DatasetResponse(
            id=d.id, project_id=d.project_id, name=d.name,
            description=d.description or "", current_version=d.current_version or "",
            status=d.status, created_at=to_iso(d.created_at), updated_at=to_iso(d.updated_at),
        ) for d in items]
    )


@router.get("/project-overview", response_model=list[DatasetCenterProjectOverviewItem])
def list_dataset_project_overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    projects = (
        db.query(Project)
        .options(selectinload(Project.datasets).selectinload(Dataset.versions))
        .order_by(Project.updated_at.desc(), Project.id.desc())
        .all()
    )

    items: list[DatasetCenterProjectOverviewItem] = []
    for project in projects:
        datasets = list(project.datasets or [])
        versions = [version for dataset in datasets for version in list(dataset.versions or [])]
        latest_versions = []
        for dataset in datasets:
            ordered_versions = sorted(list(dataset.versions or []), key=lambda item: item.created_at, reverse=True)
            if ordered_versions:
                latest_versions.append(ordered_versions[0])

        items.append(
            DatasetCenterProjectOverviewItem(
                project_id=project.id,
                project_name=project.name,
                task_type=project.task_type or "",
                status=project.status or "",
                dataset_count=len(datasets),
                version_count=len(versions),
                total_images=sum(int(version.total_images or 0) for version in latest_versions),
                train_images=sum(int(version.train_images or 0) for version in latest_versions),
                val_images=sum(int(version.val_images or 0) for version in latest_versions),
                test_images=sum(int(version.test_images or 0) for version in latest_versions),
                processing_versions=sum(1 for version in versions if version.status in PROCESSING_VERSION_STATUSES),
                failed_versions=sum(1 for version in versions if version.status == "failed"),
                updated_at=to_iso(project.updated_at),
            )
        )
    return items


@router.get("/project-detail", response_model=DatasetCenterProjectDetailResponse)
def get_dataset_project_detail(
    project_id: int = Query(..., ge=1),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    project = (
        db.query(Project)
        .options(
            selectinload(Project.datasets)
            .selectinload(Dataset.versions)
            .selectinload(DatasetVersion.qc_records)
        )
        .filter(Project.id == project_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="项目不存在")

    summary, datasets_payload, recent_qc_records = _build_dataset_center_payload(project)
    return DatasetCenterProjectDetailResponse(
        project=DatasetCenterProjectMeta(
            id=project.id,
            name=project.name,
            description=project.description or "",
            task_type=project.task_type or "",
            status=project.status or "",
            updated_at=to_iso(project.updated_at),
        ),
        summary=summary,
        datasets=datasets_payload,
        recent_qc_records=recent_qc_records,
    )


@router.post("", response_model=DatasetResponse, status_code=201)
def create_dataset(req: DatasetCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    d = Dataset(**req.model_dump())
    db.add(d)
    db.commit()
    db.refresh(d)
    return DatasetResponse(
        id=d.id, project_id=d.project_id, name=d.name,
        description=d.description or "", current_version="", status=d.status,
        created_at=to_iso(d.created_at), updated_at=to_iso(d.updated_at),
    )


@router.get("/{dataset_id}", response_model=DatasetResponse)
def get_dataset(dataset_id: int, db: Session = Depends(get_db)):
    d = dataset_repo.get_by_id(db, dataset_id)
    if not d:
        raise HTTPException(status_code=404, detail="数据集不存在")
    return DatasetResponse(
        id=d.id, project_id=d.project_id, name=d.name,
        description=d.description or "", current_version=d.current_version or "",
        status=d.status, created_at=to_iso(d.created_at), updated_at=to_iso(d.updated_at),
    )


@router.post("/{dataset_id}/versions", response_model=DatasetVersionResponse, status_code=201)
def create_version(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    d = dataset_repo.get_by_id(db, dataset_id)
    if not d:
        raise HTTPException(status_code=404, detail="数据集不存在")
    ver_num = f"v{len(d.versions) + 1}"
    v = DatasetVersion(dataset_id=dataset_id, version=ver_num, status="uploading")
    db.add(v)
    # 更新当前版本
    d.current_version = ver_num
    db.commit()
    db.refresh(v)
    return DatasetVersionResponse(
        id=v.id, dataset_id=v.dataset_id, version=v.version, status=v.status,
        total_images=v.total_images, train_images=v.train_images, val_images=v.val_images, test_images=v.test_images,
        total_annotations=v.total_annotations, class_count=v.class_count,
        class_distribution=v.class_distribution or {}, size_bytes=v.size_bytes,
        created_at=to_iso(v.created_at),
    )


@router.post("/{dataset_id}/upload", response_model=MessageResponse)
def upload_dataset(
    dataset_id: int,
    version_id: int = Query(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    dataset = dataset_repo.get_by_id(db, dataset_id)
    version = dataset_version_repo.get_by_id(db, version_id)
    if not dataset or not version or version.dataset_id != dataset_id:
        raise HTTPException(status_code=404, detail="数据集版本不存在")

    try:
        target_dir = Path(settings.DATA_ROOT) / "datasets" / str(dataset_id) / version.version
        if target_dir.exists():
            shutil.rmtree(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        archive_path = target_dir / file.filename

        version.status = "uploading"
        db.commit()

        with archive_path.open("wb") as output:
            while chunk := file.file.read(1024 * 1024):
                output.write(chunk)

        version.archive_path = str(archive_path)
        version.size_bytes = archive_path.stat().st_size
        version.status = "extracting"
        db.commit()

        extracted_root = target_dir
        if zipfile.is_zipfile(archive_path):
            with zipfile.ZipFile(archive_path) as archive:
                archive.extractall(target_dir)
            extracted_root = _find_dataset_root(target_dir)
        elif tarfile.is_tarfile(archive_path):
            with tarfile.open(archive_path) as archive:
                archive.extractall(target_dir)
            extracted_root = _find_dataset_root(target_dir)

        version.status = "validating"
        db.commit()

        data_yaml = extracted_root / "data.yaml"
        data_yml = extracted_root / "data.yml"
        if not data_yaml.exists() and not data_yml.exists():
            version.status = "failed"
            db.commit()
            raise HTTPException(status_code=400, detail="数据集压缩包根目录缺少 data.yaml 或 data.yml")

        prefix = f"datasets/{dataset_id}/{version.version}/"
        version.status = "syncing"
        db.commit()
        _upload_directory_to_minio(extracted_root, prefix)

        source_yaml = data_yaml if data_yaml.exists() else data_yml
        stats = _collect_dataset_stats(extracted_root, source_yaml)

        version.data_yaml_path = prefix + source_yaml.name
        version.minio_prefix = prefix
        version.status = "uploaded"
        version.total_images = stats["total_images"]
        version.train_images = stats["train_images"]
        version.val_images = stats["val_images"]
        version.test_images = stats["test_images"]
        version.total_annotations = stats["total_annotations"]
        version.class_count = stats["class_count"]
        version.class_distribution = stats["class_distribution"]
        db.commit()
        return MessageResponse(message="数据集上传成功", id=version.id)
    except HTTPException:
        raise
    except Exception as exc:
        version.status = "failed"
        db.commit()
        logger.exception("数据集上传处理失败 dataset_id=%s version_id=%s: %s", dataset_id, version_id, exc)
        raise


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionResponse])
def list_versions(dataset_id: int, db: Session = Depends(get_db)):
    versions = db.query(DatasetVersion).filter(DatasetVersion.dataset_id == dataset_id).order_by(DatasetVersion.created_at.desc()).all()
    return [DatasetVersionResponse(
        id=v.id, dataset_id=v.dataset_id, version=v.version, status=v.status,
        total_images=v.total_images, train_images=v.train_images, val_images=v.val_images, test_images=v.test_images,
        total_annotations=v.total_annotations, class_count=v.class_count,
        class_distribution=v.class_distribution or {}, size_bytes=v.size_bytes,
        created_at=to_iso(v.created_at),
    ) for v in versions]


@router.get("/{dataset_id}/versions/{version_id}/annotation-samples", response_model=DatasetAnnotationSamplesResponse)
def list_annotation_samples(
    dataset_id: int,
    version_id: int,
    split: str = Query("val"),
    page: int = Query(1, ge=1),
    page_size: int = Query(60, ge=1, le=100),
    class_id: Optional[int] = Query(None),
    annotation_state: str = Query("all"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    version = _get_dataset_version_or_404(db, dataset_id, version_id)
    root, data, class_names = _load_dataset_yaml(version)
    available_splits = [name for name in ["train", "val", "test"] if data.get(name)]
    if not available_splits:
        available_splits = ["all"]
    selected_split = split if split in available_splits else available_splits[0]
    image_paths = []
    if selected_split == "all":
        images_root = root / "images"
        if images_root.exists():
            image_paths = sorted(
                {path.resolve() for path in images_root.rglob("*") if path.is_file() and path.suffix.lower() in IMAGE_EXTS},
                key=lambda item: item.as_posix(),
            )
    else:
        image_paths = _image_entries_for_split(root, data, selected_split)

    class_counts = {class_id_value: 0 for class_id_value in class_names.keys()}
    filtered_samples: list[tuple[Path, list[DatasetAnnotationBox]]] = []
    for image_path in image_paths:
        boxes = _read_yolo_annotations(root, image_path, class_names)
        for box in boxes:
            class_counts[box.class_id] = class_counts.get(box.class_id, 0) + 1
        has_annotations = bool(boxes)
        if annotation_state == "annotated" and not has_annotations:
            continue
        if annotation_state == "empty" and has_annotations:
            continue
        if class_id is not None and not any(box.class_id == class_id for box in boxes):
            continue
        filtered_samples.append((image_path, boxes))

    total = len(filtered_samples)
    offset = (page - 1) * page_size
    page_items = filtered_samples[offset:offset + page_size]
    samples = []
    for image_path, boxes in page_items:
        relative_path = image_path.resolve().relative_to(root.resolve()).as_posix()
        object_name = f"{version.minio_prefix or ''}{relative_path}"
        samples.append(DatasetAnnotationSampleItem(
            image_id=_encode_image_id(root, image_path),
            file_name=image_path.name,
            relative_path=relative_path,
            thumbnail_url=_thumbor_url_for_object(object_name) if version.minio_prefix else "",
            split=selected_split,
            has_annotations=bool(boxes),
            annotations=boxes,
        ))
    classes = [
        DatasetAnnotationClassItem(id=key, name=class_names.get(key, str(key)), count=count)
        for key, count in sorted(class_counts.items())
    ]
    return DatasetAnnotationSamplesResponse(
        dataset_id=dataset_id,
        version_id=version_id,
        version=version.version,
        split=selected_split,
        page=page,
        page_size=page_size,
        total=total,
        splits=available_splits,
        classes=classes,
        samples=samples,
    )


@router.get("/{dataset_id}/versions/{version_id}/annotation-image")
def get_annotation_image(
    dataset_id: int,
    version_id: int,
    image_id: str = Query(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    version = _get_dataset_version_or_404(db, dataset_id, version_id)
    root, _, _ = _load_dataset_yaml(version)
    image_path = _decode_image_id(root, image_id)
    media_type = mimetypes.guess_type(image_path.name)[0] or "application/octet-stream"
    return FileResponse(image_path, media_type=media_type, filename=image_path.name)


@router.put("/{dataset_id}/versions/{version_id}/set-current", response_model=MessageResponse)
def set_current_version(
    dataset_id: int,
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    dataset = dataset_repo.get_by_id(db, dataset_id)
    version = dataset_version_repo.get_by_id(db, version_id)
    if not dataset or not version or version.dataset_id != dataset_id:
        raise HTTPException(status_code=404, detail="数据集版本不存在")
    dataset.current_version = version.version
    db.commit()
    return MessageResponse(message="当前版本已更新", id=version.id)


@router.delete("/{dataset_id}/versions/{version_id}", response_model=MessageResponse)
def delete_version(
    dataset_id: int,
    version_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    dataset = dataset_repo.get_by_id(db, dataset_id)
    version = dataset_version_repo.get_by_id(db, version_id)
    if not dataset or not version or version.dataset_id != dataset_id:
        raise HTTPException(status_code=404, detail="数据集版本不存在")

    training_task_count = db.query(TrainingTask).filter(TrainingTask.dataset_version_id == version_id).count()
    training_plan_count = db.query(TrainingPlan).filter(TrainingPlan.dataset_version_id == version_id).count()
    model_test_count = db.query(ModelTestTask).filter(ModelTestTask.dataset_version_id == version_id).count()
    if training_task_count or training_plan_count or model_test_count:
        references = []
        if training_task_count:
            references.append(f"训练任务 {training_task_count} 个")
        if training_plan_count:
            references.append(f"训练计划 {training_plan_count} 个")
        if model_test_count:
            references.append(f"模型测试任务 {model_test_count} 个")
        raise HTTPException(status_code=400, detail=f"该版本已被使用，不能删除：{'，'.join(references)}")

    deleted_current = dataset.current_version == version.version
    db.delete(version)
    if deleted_current:
        next_version = (
            db.query(DatasetVersion)
            .filter(DatasetVersion.dataset_id == dataset_id, DatasetVersion.id != version_id)
            .order_by(DatasetVersion.created_at.desc(), DatasetVersion.id.desc())
            .first()
        )
        dataset.current_version = next_version.version if next_version else ""
    db.commit()
    return MessageResponse(message="数据集版本已删除", id=version_id)


@router.post("/{dataset_id}/trigger-qc", response_model=MessageResponse)
def trigger_qc(dataset_id: int, version_id: int = Query(...), db: Session = Depends(get_db),
               user: User = Depends(get_current_user)):
    v = dataset_version_repo.get_by_id(db, version_id)
    if not v or v.dataset_id != dataset_id:
        raise HTTPException(status_code=404, detail="版本不存在")
    qc = QcRecord(dataset_version_id=version_id, status="pending")
    db.add(qc)
    v.status = "valid"
    qc.score = 100
    qc.total_images = v.total_images
    qc.finished_at = __import__("datetime").datetime.utcnow()
    qc.status = "completed"
    db.commit()
    return MessageResponse(message="质检任务已提交", id=qc.id)


@router.get("/{dataset_id}/qc-records", response_model=list[QcRecordResponse])
def list_qc_records(dataset_id: int, db: Session = Depends(get_db)):
    # 通过 dataset 的 versions 查找
    version_ids = [v.id for v in db.query(DatasetVersion).filter(DatasetVersion.dataset_id == dataset_id).all()]
    records = db.query(QcRecord).filter(QcRecord.dataset_version_id.in_(version_ids)).order_by(QcRecord.created_at.desc()).all()
    return [QcRecordResponse(
        id=r.id, dataset_version_id=r.dataset_version_id, status=r.status,
        score=r.score, total_images=r.total_images, missing_annotations=r.missing_annotations,
        empty_images=r.empty_images, invalid_labels=r.invalid_labels,
        issues=r.issues or [], created_at=to_iso(r.created_at), finished_at=to_iso(r.finished_at),
    ) for r in records]
