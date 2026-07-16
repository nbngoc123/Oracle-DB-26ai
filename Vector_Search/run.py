"""
run.py – Khởi động đồng thời FastAPI + Gradio
Sử dụng: python run.py
"""
import sys
import os
import threading
import uvicorn
import gradio as gr

# Thêm thư mục gốc của project vào sys.path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from app.main import app as fastapi_app
from app.core.config import settings
from ui.gradio_app import build_ui


def run_fastapi():
    uvicorn.run(
        fastapi_app,
        host="0.0.0.0",
        port=settings.FASTAPI_PORT,
        log_level="info",
    )


def run_gradio():
    demo = build_ui()
    demo.launch(
        server_name="0.0.0.0",
        server_port=settings.GRADIO_PORT,
        share=False,
        show_error=True,
        quiet=True,
    )


if __name__ == "__main__":
    print("\n" + "=" * 55)
    print(f"  Oracle AI Vector Search – Starting up")
    print(f"  FastAPI  → http://localhost:{settings.FASTAPI_PORT}/docs")
    print(f"  Gradio   → http://localhost:{settings.GRADIO_PORT}")
    print("=" * 55 + "\n")

    # Chạy FastAPI trên thread riêng (daemon)
    api_thread = threading.Thread(target=run_fastapi, daemon=True)
    api_thread.start()

    # Chạy Gradio trên main thread
    run_gradio()
