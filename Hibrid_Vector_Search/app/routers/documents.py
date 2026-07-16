from fastapi import APIRouter, HTTPException, BackgroundTasks
from app.schemas.document import DocumentSearchRequest, DocumentSearchResponse
from app.services.keyword_search import keyword_search
from app.services.vector_search import vector_search, update_embeddings
from app.services.hybrid_search import hybrid_search

router = APIRouter(prefix="/hybrid-search", tags=["Hybrid Document Retrieval"])

_METHOD_MAP = {
    "keyword": keyword_search,
    "vector": vector_search,
    "hybrid": hybrid_search,
}


@router.post(
    "/documents",
    response_model=DocumentSearchResponse,
    summary="Tìm kiếm văn bản pháp lý",
    description="""
Tìm kiếm tài liệu pháp lý / văn bản quy phạm pháp luật bằng ba phương pháp:

- **keyword** — Tìm theo từ khóa chính xác (số hiệu văn bản, tên cơ quan...).
- **vector** — Tìm theo ngữ nghĩa (hiểu câu hỏi, từ đồng nghĩa, diễn đạt khác nhau).
- **hybrid** — Kết hợp cả hai bằng thuật toán **RRF (Reciprocal Rank Fusion)**.

Trả về: keyword_score, vector_score, combined_score, metadata văn bản, đoạn nội dung liên quan.
""",
)
async def search_documents(request: DocumentSearchRequest):
    method = request.search_method.lower().strip()
    if method not in _METHOD_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"search_method phải là một trong: {list(_METHOD_MAP.keys())}",
        )
    try:
        fn = _METHOD_MAP[method]
        return fn(
            query=request.query,
            doc_type_filter=request.doc_type_filter,
            authority_filter=request.authority_filter,
            status_filter=request.status_filter,
            top_k=request.top_k,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/documents/sync-embeddings",
    summary="Đồng bộ Vector Embedding cho tài liệu mới",
    description="Quét REGULATORY_DOCUMENT và sinh CONTENT_EMBEDDING cho các dòng NULL (chạy ngầm).",
)
async def sync_embeddings(background_tasks: BackgroundTasks):
    background_tasks.add_task(update_embeddings)
    return {"message": "Embedding sync started in background."}
