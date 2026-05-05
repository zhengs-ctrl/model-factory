"""应用配置"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # App
    APP_NAME: str = "AutoTrain"
    DEBUG: bool = False

    # PostgreSQL
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "autotrain"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str = "changeme"

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def ASYNC_DATABASE_URL(self) -> str:
        return self.DATABASE_URL.replace("psycopg2", "asyncpg")

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""

    @property
    def REDIS_URL(self) -> str:
        pw = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{pw}{self.REDIS_HOST}:{self.REDIS_PORT}"

    @property
    def CELERY_BROKER_URL(self) -> str:
        return f"{self.REDIS_URL}/0"

    @property
    def CELERY_RESULT_BACKEND(self) -> str:
        return f"{self.REDIS_URL}/1"

    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "autotrain"
    MINIO_SECURE: bool = False
    THUMBOR_PUBLIC_BASE_PATH: str = "/thumbor"
    THUMBOR_THUMBNAIL_SIZE: int = 160

    # JWT
    SECRET_KEY: str = "change-this-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24

    # CORS
    ALLOWED_ORIGINS: str = "*"

    # File storage
    DATA_ROOT: str = "/data"
    HOST_PROC_PATH: str = "/host_proc"
    DOCKER_SOCKET_PATH: str = "/var/run/docker.sock"
    MONITORING_MINIO_CONTAINER_NAME: str = "minio"

    # GPU
    CUDA_VISIBLE_DEVICES: str = "0,1"

    # LLM Provider
    LLM_PROVIDER: str = ""
    LLM_API_KEY: str = ""
    LLM_MODEL: str = ""
    LLM_BASE_URL: str = ""
    LLM_TIMEOUT_SEC: int = 60
    LLM_MAX_RETRIES: int = 3
    LLM_INPUT_COST_PER_1K: float = 0.0
    LLM_OUTPUT_COST_PER_1K: float = 0.0

    # Legacy GLM / Zhipu fallback
    ZHIPU_API_KEY: str = ""
    ZHIPU_MODEL: str = "glm-5.1"
    ZHIPU_BASE_URL: str = "https://open.bigmodel.cn/api/paas/v4/"
    ZHIPU_TIMEOUT_SEC: int = 60
    ZHIPU_MAX_RETRIES: int = 3
    ZHIPU_INPUT_COST_PER_1K: float = 0.0
    ZHIPU_OUTPUT_COST_PER_1K: float = 0.0

    @property
    def GPU_IDS(self) -> list[int]:
        return [int(item.strip()) for item in self.CUDA_VISIBLE_DEVICES.split(",") if item.strip()]

    @property
    def LLM_PROVIDER_EFFECTIVE(self) -> str:
        value = (self.LLM_PROVIDER or "").strip()
        if value:
            return value
        if (self.LLM_BASE_URL or "").strip():
            return "custom"
        if (self.ZHIPU_API_KEY or "").strip():
            return "zhipu"
        return "disabled"

    @property
    def LLM_API_KEY_EFFECTIVE(self) -> str:
        return (self.LLM_API_KEY or self.ZHIPU_API_KEY or "").strip()

    @property
    def LLM_MODEL_EFFECTIVE(self) -> str:
        return (self.LLM_MODEL or self.ZHIPU_MODEL or "").strip()

    @property
    def LLM_BASE_URL_EFFECTIVE(self) -> str:
        return (self.LLM_BASE_URL or self.ZHIPU_BASE_URL or "").strip()

    @property
    def LLM_TIMEOUT_SEC_EFFECTIVE(self) -> int:
        return int(self.LLM_TIMEOUT_SEC or self.ZHIPU_TIMEOUT_SEC or 60)

    @property
    def LLM_MAX_RETRIES_EFFECTIVE(self) -> int:
        return int(self.LLM_MAX_RETRIES or self.ZHIPU_MAX_RETRIES or 3)

    @property
    def LLM_INPUT_COST_PER_1K_EFFECTIVE(self) -> float:
        return float(self.LLM_INPUT_COST_PER_1K or self.ZHIPU_INPUT_COST_PER_1K or 0.0)

    @property
    def LLM_OUTPUT_COST_PER_1K_EFFECTIVE(self) -> float:
        return float(self.LLM_OUTPUT_COST_PER_1K or self.ZHIPU_OUTPUT_COST_PER_1K or 0.0)

    @property
    def LLM_ENABLED(self) -> bool:
        key = self.LLM_API_KEY_EFFECTIVE
        if not key:
            return False
        lowered = key.lower()
        return lowered not in {
            "your-zhipu-api-key",
            "your-llm-api-key",
            "<your-key>",
            "changeme",
            "none",
            "null",
        }

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
