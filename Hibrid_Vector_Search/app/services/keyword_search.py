"""
keyword_search.py – Tìm kiếm từ khóa (Oracle Full-Text / LIKE fallback)
Phù hợp: tìm đúng số hiệu văn bản, mã văn bản, từ chính xác.
"""

import time
from typing import Optional

from app.core.database import get_pool
from app.schemas.document import (
    DocumentResult,
    DocumentSearchResponse,
    SearchMetrics,
)


def _score_like(text: str, keyword: str) -> float:
    """Tính keyword score thô bằng đếm số lần xuất hiện (fallback khi không có Oracle Text)."""
    if not text or not keyword:
        return 0.0
    kw_lower = keyword.lower()
    words = kw_lower.split()
    text_lower = text.lower()
    hits = sum(text_lower.count(w) for w in words)
    return round(min(hits / max(len(words), 1) * 0.2, 1.0), 4)


def keyword_search(
    query: str,
    doc_type_filter: Optional[str] = None,
    authority_filter: Optional[str] = None,
    status_filter: Optional[str] = None,
    top_k: int = 5,
) -> DocumentSearchResponse:
    """
    Tìm kiếm từ khóa sử dụng UPPER LIKE trên các cột DOCUMENT_CODE, DOCUMENT_NAME, CONTENT.
    Trả về keyword_score, vector_score=0, combined_score=keyword_score.
    """
    t_start = time.perf_counter()

    # Build SQL
    sql = """
        SELECT
            DOCUMENT_ID,
            DOCUMENT_CODE,
            DOCUMENT_NAME,
            ISSUING_AUTHORITY,
            TO_CHAR(ISSUE_DATE,      'DD/MM/YYYY') AS issue_date,
            TO_CHAR(EFFECTIVE_DATE,  'DD/MM/YYYY') AS effective_date,
            TO_CHAR(EXPIRY_DATE,     'DD/MM/YYYY') AS expiry_date,
            EFFECT_STATUS,
            DOCUMENT_TYPE,
            TOPIC,
            DBMS_LOB.SUBSTR(CONTENT, 500, 1)       AS content_snippet,
            DOCUMENT_VERSION
        FROM REGULATORY_DOCUMENT
        WHERE (
            UPPER(DOCUMENT_CODE)  LIKE UPPER(:q1)
            OR UPPER(DOCUMENT_NAME) LIKE UPPER(:q2)
            OR UPPER(TOPIC)         LIKE UPPER(:q3)
            OR DBMS_LOB.INSTR(UPPER(CONTENT), UPPER(:q4)) > 0
        )
    """
    like_val = f"%{query}%"
    params: dict = {"q1": like_val, "q2": like_val, "q3": like_val, "q4": query}

    if doc_type_filter:
        sql += " AND UPPER(DOCUMENT_TYPE) LIKE UPPER(:dtype)"
        params["dtype"] = f"%{doc_type_filter}%"
    if authority_filter:
        sql += " AND UPPER(ISSUING_AUTHORITY) LIKE UPPER(:auth)"
        params["auth"] = f"%{authority_filter}%"
    if status_filter:
        sql += " AND UPPER(EFFECT_STATUS) LIKE UPPER(:status)"
        params["status"] = f"%{status_filter}%"

    sql += " FETCH FIRST :top_k ROWS ONLY"
    params["top_k"] = top_k

    pool = get_pool()
    conn = pool.acquire()
    cursor = conn.cursor()
    t_db = time.perf_counter()
    try:
        cursor.execute(sql, params)
        rows = cursor.fetchall()
    finally:
        cursor.close()
        pool.release(conn)
    db_ms = (time.perf_counter() - t_db) * 1000
    total_ms = (time.perf_counter() - t_start) * 1000

    results = []
    for row in rows:
        (
            doc_id, doc_code, doc_name, authority, issue_date,
            eff_date, exp_date, status, doc_type, topic,
            snippet, version,
        ) = row

        kw_score = _score_like(f"{doc_code} {doc_name} {topic} {snippet}", query)
        results.append(
            DocumentResult(
                document_id=doc_id,
                document_code=doc_code,
                document_name=doc_name,
                issuing_authority=authority,
                issue_date=issue_date,
                effective_date=eff_date,
                expiry_date=exp_date,
                effect_status=status,
                document_type=doc_type,
                topic=topic,
                content_snippet=snippet or "",
                document_version=version,
                keyword_score=kw_score,
                vector_score=0.0,
                combined_score=kw_score,
                search_method="keyword",
            )
        )

    return DocumentSearchResponse(
        results=results,
        metrics=SearchMetrics(
            query_time_ms=round(total_ms, 2),
            embedding_time_ms=0.0,
            db_query_time_ms=round(db_ms, 2),
            total_found=len(results),
            search_method="keyword",
        ),
    )
