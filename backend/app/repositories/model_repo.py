from app.models.model_artifact import ModelArtifact
from app.models.model_registration import ModelRegistration
from app.models.model_score import ModelScore
from app.repositories.base import BaseRepository

model_artifact_repo = BaseRepository(ModelArtifact)
model_registration_repo = BaseRepository(ModelRegistration)
model_score_repo = BaseRepository(ModelScore)
