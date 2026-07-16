from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


# ── Request ──────────────────────────────────────────────────────
class DocumentSearchRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=2,
        max_length=1000,
        description="Câu hỏi hoặc từ khóa cần tìm kiếm",
        examples=["Thông tư 15 quy định gì về báo cáo?"],
    )
    search_method: str = Field(
        "hybrid",
        description="Phương thức tìm kiếm: 'keyword' | 'vector' | 'hybrid'",
        examples=["hybrid"],
    )
    doc_type_filter: Optional[str] = Field(
        None,
        description="Lọc theo loại văn bản (Thông tư, Nghị định, Quyết định...)",
        examples=["Thông tư"],
    )
    authority_filter: Optional[str] = Field(
        None,
        description="Lọc theo cơ quan ban hành (NHNN, Bộ Tài chính...)",
        examples=["NHNN"],
    )
    status_filter: Optional[str] = Field(
        None,
        description="Lọc theo trạng thái hiệu lực (Còn hiệu lực, Hết hiệu lực...)",
        examples=["Còn hiệu lực"],
    )
    top_k: int = Field(
        5,
        ge=1,
        le=20,
        description="Số lượng kết quả trả về (tối đa 20)",
    )


# ── Single Document Result ────────────────────────────────────────
class DocumentResult(BaseModel):
    document_id: int
    document_code: str = Field(..., description="Mã văn bản VD: 15/2024/TT-NHNN")
    document_name: str = Field(..., description="Tên văn bản")
    issuing_authority: str = Field(..., description="Cơ quan ban hành")
    issue_date: Optional[str] = Field(None, description="Ngày ban hành (DD/MM/YYYY)")
    effective_date: Optional[str] = Field(None, description="Ngày có hiệu lực")
    expiry_date: Optional[str] = Field(None, description="Ngày hết hiệu lực (NULL = còn hiệu lực)")
    effect_status: str = Field(..., description="Trạng thái hiệu lực")
    document_type: str = Field(..., description="Loại văn bản")
    topic: str = Field(..., description="Chủ đề")
    content_snippet: str = Field(..., description="Đoạn nội dung phù hợp (500 ký tự đầu)")
    document_version: str = Field(..., description="Phiên bản văn bản")

    # Scores
    keyword_score: float = Field(0.0, description="Điểm tìm kiếm từ khóa (0–1)")
    vector_score: float = Field(0.0, description="Điểm tương đồng ngữ nghĩa (0–1)")
    combined_score: float = Field(0.0, description="Điểm tổng hợp (RRF cho Hybrid)")
    search_method: str = Field("hybrid", description="Phương pháp tìm kiếm tạo ra kết quả này")


# ── Metrics ───────────────────────────────────────────────────────
class SearchMetrics(BaseModel):
    query_time_ms: float = Field(..., description="Tổng thời gian xử lý (ms)")
    embedding_time_ms: float = Field(..., description="Thời gian sinh vector embedding (ms)")
    db_query_time_ms: float = Field(..., description="Thời gian truy vấn Oracle DB (ms)")
    total_found: int = Field(..., description="Số kết quả trả về")
    search_method: str = Field(..., description="Phương thức tìm kiếm đã dùng")


# ── Response ─────────────────────────────────────────────────────
class DocumentSearchResponse(BaseModel):
    results: list[DocumentResult]
    metrics: SearchMetrics
