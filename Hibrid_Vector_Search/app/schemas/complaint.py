from __future__ import annotations
from datetime import date
from typing import Optional
from pydantic import BaseModel, Field


# ── Request ────────────────────────────────────────────────────────
class ComplaintSearchRequest(BaseModel):
    content: str = Field(
        ...,
        min_length=5,
        max_length=2000,
        description="Nội dung khiếu nại cần tìm kiếm",
        examples=["Ứng dụng báo lỗi khi đăng nhập"],
    )
    product_filter: Optional[str] = Field(
        None,
        description="Lọc theo tên sản phẩm (để trống = tìm tất cả)",
        examples=["App Mobile"],
    )
    category_filter: Optional[str] = Field(
        None,
        description="Lọc theo tên loại khiếu nại (để trống = tìm tất cả)",
        examples=["Ứng dụng Mobile Banking"],
    )
    top_k: int = Field(
        5,
        ge=1,
        le=20,
        description="Số lượng kết quả trả về (tối đa 20)",
    )


# ── Single Result ──────────────────────────────────────────────────
class ComplaintResult(BaseModel):
    complaint_id: int
    product_name: str
    category_name: str
    complaint_content: str
    complaint_date: Optional[str] = None
    status: str
    channel: Optional[str] = None
    similarity_score: float = Field(
        ..., description="Điểm tương đồng nội dung (0–1, càng cao càng giống)"
    )
    vector_distance: float = Field(
        ..., description="Cosine distance (0–1, càng thấp càng giống)"
    )
    resolution_content: Optional[str] = Field(
        None, description="Cách xử lý đã áp dụng trước đây"
    )
    resolution_result: Optional[str] = Field(
        None, description="Kết quả xử lý (Thành công / Chấp nhận và xử lý / ...)"
    )
    handled_by: Optional[str] = None
    resolution_date: Optional[str] = None


# ── Metrics ────────────────────────────────────────────────────────
class SearchMetrics(BaseModel):
    query_time_ms: float = Field(..., description="Thời gian xử lý toàn bộ request (ms)")
    embedding_time_ms: float = Field(..., description="Thời gian sinh vector embedding (ms)")
    db_query_time_ms: float = Field(..., description="Thời gian truy vấn Oracle DB (ms)")
    total_found: int = Field(..., description="Số lượng kết quả trả về")
    model_name: str
    vector_dimension: int


# ── Suggestion ─────────────────────────────────────────────────────
class ResolutionSuggestion(BaseModel):
    suggested_action: Optional[str] = Field(
        None, description="Gợi ý hướng xử lý dựa trên case tương tự thành công nhất"
    )
    confidence: float = Field(
        0.0, description="Độ tin cậy của gợi ý (similarity score của case tốt nhất)"
    )
    based_on_complaint_id: Optional[int] = None


# ── Response ───────────────────────────────────────────────────────
class ComplaintSearchResponse(BaseModel):
    results: list[ComplaintResult]
    metrics: SearchMetrics
    suggestion: ResolutionSuggestion
