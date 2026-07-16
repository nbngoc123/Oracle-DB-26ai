from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import create_pool, close_pool
from app.core.embedder import create_session
from app.routers import complaints


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────────────────
    print(f"\n{'='*50}")
    print(f"  {settings.APP_TITLE} v{settings.APP_VERSION}")
    print(f"{'='*50}")
    create_session()   # Nạp ONNX model vào bộ nhớ
    create_pool()      # Khởi tạo connection pool Oracle
    print("[APP] Ready!\n")
    yield
    # ── Shutdown ─────────────────────────────────────────────────
    close_pool()
    print("[APP] Shutdown complete.")


app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description=(
        "Oracle AI Vector Search API – Semantic search trên khiếu nại khách hàng, "
        "sử dụng Oracle Database 26ai và ONNX model multilingual-e5-small."
    ),
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(complaints.router, prefix=settings.API_PREFIX)


@app.get("/", tags=["Health"])
async def root():
    return {
        "app": settings.APP_TITLE,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "ui": "/ui",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "version": settings.APP_VERSION}
