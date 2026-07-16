"""
vector_search.py – Tìm kiếm ngữ nghĩa (Oracle AI Vector Search)
Phù hợp: câu hỏi không chứa từ khóa gốc, từ đồng nghĩa, hiểu ý định.
"""

import time
from typing import Optional

from app.core.database import get_pool
from app.core.embedder import encode
from app.core.config import settings
from app.schemas.document import (
    DocumentResult,
    DocumentSearchResponse,
    SearchMetrics,
)


def update_embeddings() -> dict:
    """Quét REGULATORY_DOCUMENT và sinh CONTENT_EMBEDDING cho các dòng NULL."""
    pool = get_pool()
    conn = pool.acquire()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT DOCUMENT_ID, DBMS_LOB.SUBSTR(CONTENT, 2000, 1) FROM REGULATORY_DOCUMENT WHERE CONTENT_EMBEDDING IS NULL"
        )
        rows = cursor.fetchall()
        if not rows:
            return {"updated": 0, "message": "All documents already have embeddings."}

        batch = []
        for doc_id, content in rows:
            vec = encode(content or "", prefix="passage")
            batch.append((vec, doc_id))

        cursor.executemany(
            "UPDATE REGULATORY_DOCUMENT SET CONTENT_EMBEDDING = :1 WHERE DOCUMENT_ID = :2",
            batch,
        )
        conn.commit()
        return {"updated": len(rows), "message": f"Updated {len(rows)} embeddings."}
    finally:
        cursor.close()
        pool.release(conn)


def vector_search(
    query: str,
    doc_type_filter: Optional[str] = None,
    authority_filter: Optional[str] = None,
    status_filter: Optional[str] = None,
    top_k: int = 5,
) -> DocumentSearchResponse:
    """
    Tìm kiếm ngữ nghĩa dùng VECTOR_DISTANCE(COSINE) trên Oracle.
    Trả về vector_score, keyword_score=0, combined_score=vector_score.
    """
    t_start = time.perf_counter()

    # Sinh query embedding
    t_emb = time.perf_counter()
    query_vec = encode(query, prefix="query")
    emb_ms = (time.perf_counter() - t_emb) * 1000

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
            DOCUMENT_VERSION,
            VECTOR_DISTANCE(CONTENT_EMBEDDING, :qvec, COSINE) AS vdist
        FROM REGULATORY_DOCUMENT
        WHERE CONTENT_EMBEDDING IS NOT NULL
    """
    params: dict = {"qvec": query_vec, "top_k": top_k}

    if doc_type_filter:
        sql += " AND UPPER(DOCUMENT_TYPE) LIKE UPPER(:dtype)"
        params["dtype"] = f"%{doc_type_filter}%"
    if authority_filter:
        sql += " AND UPPER(ISSUING_AUTHORITY) LIKE UPPER(:auth)"
        params["auth"] = f"%{authority_filter}%"
    if status_filter:
        sql += " AND UPPER(EFFECT_STATUS) LIKE UPPER(:status)"
        params["status"] = f"%{status_filter}%"

    sql += " ORDER BY vdist FETCH FIRST :top_k ROWS ONLY"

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
            snippet, version, vdist,
        ) = row

        vec_score = round(1 - float(vdist), 6)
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
                keyword_score=0.0,
                vector_score=vec_score,
                combined_score=vec_score,
                search_method="vector",
            )
        )

    return DocumentSearchResponse(
        results=results,
        metrics=SearchMetrics(
            query_time_ms=round(total_ms, 2),
            embedding_time_ms=round(emb_ms, 2),
            db_query_time_ms=round(db_ms, 2),
            total_found=len(results),
            search_method="vector",
        ),
    )
