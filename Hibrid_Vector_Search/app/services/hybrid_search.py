"""
hybrid_search.py – Tìm kiếm kết hợp Keyword + Vector (Hybrid Search)
Phương pháp: chạy song song Keyword Search và Vector Search,
sau đó chuẩn hóa và kết hợp điểm bằng thuật toán RRF (Reciprocal Rank Fusion).

Tại sao RRF?
- Keyword score và Vector score có thang đo khác nhau → không thể cộng trực tiếp.
- RRF chuẩn hóa theo thứ hạng (rank), không phụ thuộc scale → kết quả ổn định.
- Công thức: combined = Σ( 1 / (k + rank_i) ) với k=60 (chuẩn RRF).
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


_RRF_K = 60  # Hằng số RRF chuẩn


def _rrf_score(kw_rank: Optional[int], vec_rank: Optional[int]) -> float:
    """Tính điểm RRF kết hợp từ rank keyword và rank vector."""
    score = 0.0
    if kw_rank is not None:
        score += 1.0 / (_RRF_K + kw_rank)
    if vec_rank is not None:
        score += 1.0 / (_RRF_K + vec_rank)
    return round(score, 6)


def hybrid_search(
    query: str,
    doc_type_filter: Optional[str] = None,
    authority_filter: Optional[str] = None,
    status_filter: Optional[str] = None,
    top_k: int = 5,
) -> DocumentSearchResponse:
    """
    Hybrid Search = Keyword Search + Vector Search kết hợp bằng RRF.
    Trả về keyword_score, vector_score và combined_score (RRF).
    """
    t_start = time.perf_counter()

    # ── 1. Sinh query embedding ──────────────────────────────────
    t_emb = time.perf_counter()
    query_vec = encode(query, prefix="query")
    emb_ms = (time.perf_counter() - t_emb) * 1000

    like_val = f"%{query}%"

    # ── 2. Chạy Keyword Search ───────────────────────────────────
    kw_sql = """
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
    kw_params: dict = {
        "q1": like_val, "q2": like_val, "q3": like_val, "q4": query
    }

    vec_sql = """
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
    vec_params: dict = {"qvec": query_vec}

    # Bộ lọc chung
    for sql_obj, params_obj in [(kw_sql, kw_params), (vec_sql, vec_params)]:
        pass  # Sẽ áp dụng filter bên dưới

    # Append filters
    filter_clauses = []
    filter_params_kw = {}
    filter_params_vec = {}

    if doc_type_filter:
        filter_clauses.append("UPPER(DOCUMENT_TYPE) LIKE UPPER(:dtype)")
        filter_params_kw["dtype"] = f"%{doc_type_filter}%"
        filter_params_vec["dtype"] = f"%{doc_type_filter}%"
    if authority_filter:
        filter_clauses.append("UPPER(ISSUING_AUTHORITY) LIKE UPPER(:auth)")
        filter_params_kw["auth"] = f"%{authority_filter}%"
        filter_params_vec["auth"] = f"%{authority_filter}%"
    if status_filter:
        filter_clauses.append("UPPER(EFFECT_STATUS) LIKE UPPER(:status)")
        filter_params_kw["status"] = f"%{status_filter}%"
        filter_params_vec["status"] = f"%{status_filter}%"

    if filter_clauses:
        clause = " AND " + " AND ".join(filter_clauses)
        kw_sql += clause
        vec_sql += clause
        kw_params.update(filter_params_kw)
        vec_params.update(filter_params_vec)

    fetch_n = top_k * 3  # Lấy nhiều hơn để RRF có đủ pool để rank
    kw_sql += " FETCH FIRST :fetch_n ROWS ONLY"
    kw_params["fetch_n"] = fetch_n

    vec_sql += " ORDER BY vdist FETCH FIRST :fetch_n ROWS ONLY"
    vec_params["fetch_n"] = fetch_n

    # ── 3. Thực thi cả 2 query ───────────────────────────────────
    pool = get_pool()
    conn = pool.acquire()
    cursor = conn.cursor()
    t_db = time.perf_counter()
    try:
        cursor.execute(kw_sql, kw_params)
        kw_rows = cursor.fetchall()

        cursor.execute(vec_sql, vec_params)
        vec_rows = cursor.fetchall()
    finally:
        cursor.close()
        pool.release(conn)
    db_ms = (time.perf_counter() - t_db) * 1000
    total_ms = (time.perf_counter() - t_start) * 1000

    # ── 4. Build lookup maps ──────────────────────────────────────
    # keyword: {doc_id: (rank, row_data, kw_score)}
    kw_map: dict[int, tuple] = {}
    for rank, row in enumerate(kw_rows, 1):
        doc_id = row[0]
        doc_code, doc_name, _, _, _, _, _, _, topic, snippet = row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8], row[9], row[10]
        text = f"{doc_code} {doc_name} {topic} {snippet}"
        words = query.lower().split()
        hits = sum(text.lower().count(w) for w in words)
        kw_score = round(min(hits / max(len(words), 1) * 0.2, 1.0), 4)
        kw_map[doc_id] = (rank, row, kw_score)

    # vector: {doc_id: (rank, vdist)}
    vec_map: dict[int, tuple] = {}
    for rank, row in enumerate(vec_rows, 1):
        doc_id = row[0]
        vdist = float(row[12])
        vec_map[doc_id] = (rank, row, round(1 - vdist, 6))

    # ── 5. Union tất cả doc_id và tính RRF ───────────────────────
    all_ids = set(kw_map.keys()) | set(vec_map.keys())
    scored: list[tuple] = []
    for doc_id in all_ids:
        kw_rank = kw_map[doc_id][0] if doc_id in kw_map else None
        vec_rank = vec_map[doc_id][0] if doc_id in vec_map else None
        combined = _rrf_score(kw_rank, vec_rank)
        kw_score = kw_map[doc_id][2] if doc_id in kw_map else 0.0
        vec_score = vec_map[doc_id][2] if doc_id in vec_map else 0.0

        # Lấy row data (ưu tiên từ vector vì có đầy đủ hơn)
        row = vec_map[doc_id][1] if doc_id in vec_map else kw_map[doc_id][1]
        scored.append((combined, kw_score, vec_score, row))

    # Sắp xếp theo combined_score giảm dần
    scored.sort(key=lambda x: x[0], reverse=True)
    scored = scored[:top_k]

    # ── 6. Build results ─────────────────────────────────────────
    results = []
    for combined, kw_score, vec_score, row in scored:
        doc_id   = row[0]
        doc_code = row[1]
        doc_name = row[2]
        authority = row[3]
        issue_date = row[4]
        eff_date   = row[5]
        exp_date   = row[6]
        status     = row[7]
        doc_type   = row[8]
        topic      = row[9]
        snippet    = row[10] or ""
        version    = row[11]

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
                content_snippet=snippet,
                document_version=version,
                keyword_score=kw_score,
                vector_score=vec_score,
                combined_score=combined,
                search_method="hybrid (RRF)",
            )
        )

    return DocumentSearchResponse(
        results=results,
        metrics=SearchMetrics(
            query_time_ms=round(total_ms, 2),
            embedding_time_ms=round(emb_ms, 2),
            db_query_time_ms=round(db_ms, 2),
            total_found=len(results),
            search_method="hybrid (RRF)",
        ),
    )
