"""应用配置：pydantic-settings 读取环境变量与 .env。"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    DATABASE_URL: str = "mysql+pymysql://root@127.0.0.1:3306/shipment_mgmt?charset=utf8mb4"
    JWT_SECRET: str = "dev-secret-change-me"
    JWT_EXPIRE_MINUTES: int = 120
    CORS_ORIGINS: str = "http://localhost:5173"
    # 前端构建产物目录（frontend/dist）。为空时不托管——开发机上照旧
    # Vite(:5173) + uvicorn(:8000) 分开跑；服务器上把它指向 dist，
    # 一个 uvicorn 进程就同时服务页面（/）与接口（/api/v1/*）。
    FRONTEND_DIST: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
