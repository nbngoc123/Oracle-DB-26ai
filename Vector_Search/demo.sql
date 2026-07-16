


-- =============================================================
-- XEM DỮ LIỆU: Kiểm tra data và trạng thái Embedding
-- =============================================================

-- 1. Xem danh sách các loại khiếu nại
 SELECT * FROM COMPLAINT_CATEGORY;

-- 2. Xem toàn bộ các khiếu nại của khách hàng
 SELECT COMPLAINT_ID, CUSTOMER_NAME, PRODUCT_NAME, COMPLAINT_CONTENT, STATUS 
 FROM CUSTOMER_COMPLAINT;

 SELECT *
 FROM CUSTOMER_COMPLAINT;
 
-- 3. Kiểm tra có bao nhiêu dòng ĐÃ CÓ / CHƯA CÓ Vector Embedding
 SELECT 
     CASE WHEN CONTENT_EMBEDDING IS NULL THEN 'Chưa có Embedding'
          ELSE 'Đã có Embedding' 
     END AS trang_thai,
     COUNT(*) AS so_luong
 FROM CUSTOMER_COMPLAINT
 GROUP BY 
     CASE WHEN CONTENT_EMBEDDING IS NULL THEN 'Chưa có Embedding'
          ELSE 'Đã có Embedding' 
     END;

-- 4. Xem chi tiết Vector (Số chiều và Nội dung chuỗi của Vector)
 SELECT 
     COMPLAINT_ID,
     COMPLAINT_CONTENT,
     VECTOR_DIMENSION_COUNT(CONTENT_EMBEDDING) AS so_chieu_vector,
     FROM_VECTOR(CONTENT_EMBEDDING RETURNING CLOB) AS vector_text
 FROM CUSTOMER_COMPLAINT
 WHERE CONTENT_EMBEDDING IS NOT NULL
 FETCH FIRST 10 ROWS ONLY;
-- 5. Xem lịch sử xử lý tương ứng với khiếu nại
-- SELECT r.RESOLUTION_ID, c.COMPLAINT_CONTENT, r.RESOLUTION_CONTENT, r.RESOLUTION_RESULT
-- FROM RESOLUTION_HISTORY r
-- JOIN CUSTOMER_COMPLAINT c ON r.COMPLAINT_ID = c.COMPLAINT_ID;



SELECT 
    c.COMPLAINT_ID,
    c.PRODUCT_NAME,
    cat.CATEGORY_NAME,
    c.COMPLAINT_CONTENT,
    r.RESOLUTION_CONTENT,
    r.RESOLUTION_RESULT,
    VECTOR_DISTANCE(c.CONTENT_EMBEDDING, :1, COSINE) as distance
FROM CUSTOMER_COMPLAINT c
JOIN COMPLAINT_CATEGORY cat ON c.CATEGORY_ID = cat.CATEGORY_ID
LEFT JOIN RESOLUTION_HISTORY r ON c.COMPLAINT_ID = r.COMPLAINT_ID
