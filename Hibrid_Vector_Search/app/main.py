from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import create_pool, close_pool
from app.core.embedder import create_session
from app.routers import documents


@asynccontextmanager
async def lifespan(app: FastAPI):
    print(f"\n{'='*55}")
    print(f"  {settings.APP_TITLE} v{settings.APP_VERSION}")
    print(f"{'='*55}")
    create_session()
    create_pool()
    print("[APP] Ready!\n")
    yield
    close_pool()
    print("[APP] Shutdown complete.")


app = FastAPI(
    title=settings.APP_TITLE,
    version=settings.APP_VERSION,
    description=(
        "Oracle AI Hybrid Document Retrieval API – Tìm kiếm văn bản pháp lý bằng "
        "Keyword Search, Vector Search và Hybrid Search (RRF) trên Oracle Database 26ai."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router, prefix=settings.API_PREFIX)


@app.get("/", tags=["Health"])
async def root():
    return {
        "app": settings.APP_TITLE,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "ui": f"http://localhost:{settings.GRADIO_PORT}",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "version": settings.APP_VERSION}
