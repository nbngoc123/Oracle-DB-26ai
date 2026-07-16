from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    # Oracle Database
    DB_USER: str = "dev"
    DB_PASSWORD: str = "thanhno1303"
    DB_HOST: str = "localhost"
    DB_PORT: int = 1521
    DB_SERVICE: str = "FREEPDB1"
    DB_POOL_MIN: int = 2
    DB_POOL_MAX: int = 10

    # ONNX Model
    ONNX_MODEL_PATH: str = str(
        BASE_DIR / "model" / "multilingual_e5_small.onnx"
    )
    VECTOR_DIMENSION: int = 384
    MODEL_NAME: str = "multilingual-e5-small (Oracle Augmented)"

    # App
    APP_TITLE: str = "Oracle AI Hybrid Document Retrieval"
    APP_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"
    FASTAPI_PORT: int = 8001
    GRADIO_PORT: int = 7861

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
