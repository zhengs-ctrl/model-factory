from app.models.training_plan import TrainingPlan, Trial
from app.repositories.base import BaseRepository

training_plan_repo = BaseRepository(TrainingPlan)
trial_repo = BaseRepository(Trial)
