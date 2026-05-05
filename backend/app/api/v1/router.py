"""路由汇总"""

from fastapi import APIRouter

from .auth import router as auth_router
from .projects import router as projects_router
from .datasets import router as datasets_router
from .base_models import router as base_models_router
from .training_tasks import router as training_tasks_router
from .training_plans import router as training_plans_router
from .trials import router as trials_router
from .models import router as models_router
from .experiment_comparison import router as experiment_comparison_router
from .reports import router as reports_router
from .releases import router as releases_router
from .system import router as system_router
from .model_testing import router as model_testing_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(projects_router)
api_router.include_router(datasets_router)
api_router.include_router(base_models_router)
api_router.include_router(training_tasks_router)
api_router.include_router(training_plans_router)
api_router.include_router(trials_router)
api_router.include_router(models_router)
api_router.include_router(experiment_comparison_router)
api_router.include_router(reports_router)
api_router.include_router(releases_router)
api_router.include_router(system_router)
api_router.include_router(model_testing_router)
