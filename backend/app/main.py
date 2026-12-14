"""FastAPI 应用装配：路由注册、CORS、健康检查。

单进程部署：把 FRONTEND_DIST 指向前端构建产物（frontend/dist）后，
本应用同时服务页面（/ → index.html）与接口（/api/v1/*）。
开发时不设 FRONTEND_DIST，前端仍由 Vite 提供。
"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.api.v1 import auth, charge_infos, options, shipments, users

settings = get_settings()

app = FastAPI(title="货运订单费用管理", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1")
app.include_router(users.router, prefix="/api/v1")
app.include_router(options.router, prefix="/api/v1")
app.include_router(shipments.router, prefix="/api/v1")
app.include_router(charge_infos.router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"ok": True}


# 静态托管必须放在最后：挂载在 "/" 上会接住所有前面路由没匹配到的请求。
# 前端是 hash 路由（/#/shipments/6），不需要 history 回退，html=True 让 "/" 返回 index.html。
if settings.FRONTEND_DIST:
    _dist = Path(settings.FRONTEND_DIST).resolve()
    if not _dist.is_dir():
        raise RuntimeError(f"FRONTEND_DIST 目录不存在：{_dist}")
    app.mount("/", StaticFiles(directory=_dist, html=True), name="frontend")
