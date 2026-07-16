from fastapi import APIRouter, HTTPException, BackgroundTasks
from app.schemas.complaint import ComplaintSearchRequest, ComplaintSearchResponse
from app.services.semantic_search import search_complaints, update_embeddings

router = APIRouter(prefix="/semantic-search", tags=["Semantic Search"])


@router.post(
    "/complaints",
    response_model=ComplaintSearchResponse,
    summary="Tìm kiếm khiếu nại tương tự",
    description="""
Nhận một khiếu nại mới và trả về danh sách các khiếu nại có nội dung ngữ nghĩa tương tự nhất trong cơ sở dữ liệu Oracle, 
kèm theo điểm tương đồng, cách xử lý trước đây và gợi ý hướng giải quyết.

**Quy trình xử lý:**
1. Sinh vector embedding cho nội dung khiếu nại đầu vào (ONNX model, 384 chiều).
2. Thực thi `VECTOR_DISTANCE(..., COSINE)` trên Oracle AI Vector Search.
3. Lọc kết quả theo sản phẩm / loại khiếu nại (tuỳ chọn).
4. Trả về kết quả kèm metrics và gợi ý xử lý.
""",
)
async def search_similar_complaints(request: ComplaintSearchRequest):
    try:
        response = search_complaints(
            content=request.content,
            product_filter=request.product_filter,
            category_filter=request.category_filter,
            top_k=request.top_k,
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/complaints/sync-embeddings",
    summary="Đồng bộ Vector Embedding cho dữ liệu mới",
    description="Quét bảng CUSTOMER_COMPLAINT và sinh embedding cho các dòng chưa có CONTENT_EMBEDDING.",
)
async def sync_embeddings(background_tasks: BackgroundTasks):
    background_tasks.add_task(update_embeddings)
    return {"message": "Embedding sync started in background."}
