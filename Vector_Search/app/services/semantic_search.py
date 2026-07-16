import time
from typing import Optional

from app.core.database import get_pool
from app.core.embedder import encode
from app.core.config import settings
from app.schemas.complaint import (
    ComplaintResult,
    ComplaintSearchResponse,
    SearchMetrics,
    ResolutionSuggestion,
)


def update_embeddings() -> dict:
    """Quét bảng CUSTOMER_COMPLAINT và sinh embedding cho các dòng NULL."""
    pool = get_pool()
    conn = pool.acquire()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT COMPLAINT_ID, COMPLAINT_CONTENT FROM CUSTOMER_COMPLAINT WHERE CONTENT_EMBEDDING IS NULL"
        )
        rows = cursor.fetchall()

        if not rows:
            return {"updated": 0, "message": "All complaints already have embeddings."}

        batch = []
        for comp_id, content in rows:
            vec = encode(content, prefix="passage")
            batch.append((vec, comp_id))

        cursor.executemany(
            "UPDATE CUSTOMER_COMPLAINT SET CONTENT_EMBEDDING = :1 WHERE COMPLAINT_ID = :2",
            batch,
        )
        conn.commit()
        return {"updated": len(rows), "message": f"Updated {len(rows)} embeddings."}
    finally:
        cursor.close()
        pool.release(conn)


def search_complaints(
    content: str,
    product_filter: Optional[str] = None,
    category_filter: Optional[str] = None,
    top_k: int = 5,
) -> ComplaintSearchResponse:
    """
    Tìm kiếm semantic các khiếu nại tương tự trong Oracle Database.
    Trả về kết quả kèm metrics và gợi ý xử lý.
    """
    t_start = time.perf_counter()

    # ── Sinh query embedding ─────────────────────────────────────
    t_emb_start = time.perf_counter()
    query_vec = encode(content, prefix="query")
    t_emb_end = time.perf_counter()
    embedding_ms = (t_emb_end - t_emb_start) * 1000

    # ── Build SQL với bộ lọc động ────────────────────────────────
    sql = """
        SELECT
            c.COMPLAINT_ID,
            c.PRODUCT_NAME,
            cat.CATEGORY_NAME,
            c.COMPLAINT_CONTENT,
            TO_CHAR(c.COMPLAINT_DATE, 'DD/MM/YYYY')    AS complaint_date,
            c.STATUS,
            c.CHANNEL,
            r.RESOLUTION_CONTENT,
            r.RESOLUTION_RESULT,
            r.HANDLED_BY,
            TO_CHAR(r.RESOLUTION_DATE, 'DD/MM/YYYY')   AS resolution_date,
            VECTOR_DISTANCE(c.CONTENT_EMBEDDING, :query_vec, COSINE) AS distance
        FROM CUSTOMER_COMPLAINT c
        JOIN COMPLAINT_CATEGORY cat ON c.CATEGORY_ID = cat.CATEGORY_ID
        LEFT JOIN RESOLUTION_HISTORY r ON c.COMPLAINT_ID = r.COMPLAINT_ID
        WHERE c.CONTENT_EMBEDDING IS NOT NULL
    """
    params: dict = {"query_vec": query_vec, "top_k": top_k}

    if product_filter:
        sql += " AND UPPER(c.PRODUCT_NAME) LIKE UPPER(:product)"
        params["product"] = f"%{product_filter}%"

    if category_filter:
        sql += " AND UPPER(cat.CATEGORY_NAME) LIKE UPPER(:category)"
        params["category"] = f"%{category_filter}%"

    sql += " ORDER BY distance FETCH FIRST :top_k ROWS ONLY"

    # ── Thực thi query ───────────────────────────────────────────
    pool = get_pool()
    conn = pool.acquire()
    cursor = conn.cursor()

    t_db_start = time.perf_counter()
    try:
        cursor.execute(sql, params)
        rows = cursor.fetchall()
    finally:
        cursor.close()
        pool.release(conn)
    t_db_end = time.perf_counter()
    db_ms = (t_db_end - t_db_start) * 1000

    t_total = (time.perf_counter() - t_start) * 1000

    # ── Build kết quả ────────────────────────────────────────────
    results: list[ComplaintResult] = []
    best_suggestion: Optional[str] = None
    best_confidence: float = 0.0
    best_id: Optional[int] = None

    for row in rows:
        (
            comp_id, product, category, complaint_content,
            complaint_date, status, channel,
            res_content, res_result, handled_by, res_date,
            distance,
        ) = row

        similarity = round(1 - float(distance), 6)

        # Gợi ý từ case đã xử lý thành công có similarity cao nhất
        if res_content and res_result in ("Thành công", "Chấp nhận và xử lý"):
            if similarity > best_confidence:
                best_confidence = similarity
                best_suggestion = res_content
                best_id = comp_id

        results.append(
            ComplaintResult(
                complaint_id=comp_id,
                product_name=product,
                category_name=category,
                complaint_content=complaint_content,
                complaint_date=complaint_date,
                status=status,
                channel=channel,
                similarity_score=similarity,
                vector_distance=round(float(distance), 6),
                resolution_content=res_content,
                resolution_result=res_result,
                handled_by=handled_by,
                resolution_date=res_date,
            )
        )

    return ComplaintSearchResponse(
        results=results,
        metrics=SearchMetrics(
            query_time_ms=round(t_total, 2),
            embedding_time_ms=round(embedding_ms, 2),
            db_query_time_ms=round(db_ms, 2),
            total_found=len(results),
            model_name=settings.MODEL_NAME,
            vector_dimension=settings.VECTOR_DIMENSION,
        ),
        suggestion=ResolutionSuggestion(
            suggested_action=best_suggestion,
            confidence=round(best_confidence, 4),
            based_on_complaint_id=best_id,
        ),
    )
