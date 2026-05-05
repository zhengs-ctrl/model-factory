from app.models.dataset import Dataset, DatasetVersion, QcRecord
from app.repositories.base import BaseRepository

dataset_repo = BaseRepository(Dataset)
dataset_version_repo = BaseRepository(DatasetVersion)
qc_record_repo = BaseRepository(QcRecord)
