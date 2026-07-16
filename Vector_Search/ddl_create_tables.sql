-- =============================================================
-- DDL: Customer Complaint Semantic Search - Oracle AI Database 26ai
-- Module: Semantic Search Service (AI Vector Search co ban)
-- =============================================================

-- Bang loai khieu nai
CREATE TABLE COMPLAINT_CATEGORY (
    CATEGORY_ID     NUMBER          NOT NULL,
    CATEGORY_NAME   VARCHAR2(100)   NOT NULL,
    DESCRIPTION     VARCHAR2(500),
    CONSTRAINT PK_COMPLAINT_CATEGORY PRIMARY KEY (CATEGORY_ID)
);

-- Bang khieu nai khach hang
CREATE TABLE CUSTOMER_COMPLAINT (
    COMPLAINT_ID        NUMBER          NOT NULL,
    CUSTOMER_ID         NUMBER          NOT NULL,
    CUSTOMER_NAME       VARCHAR2(150)   NOT NULL,
    CATEGORY_ID         NUMBER          NOT NULL,
    PRODUCT_NAME        VARCHAR2(100)   NOT NULL,
    CHANNEL             VARCHAR2(50),
    COMPLAINT_DATE      DATE            NOT NULL,
    COMPLAINT_CONTENT   VARCHAR2(2000)  NOT NULL,
    STATUS              VARCHAR2(50)    NOT NULL,
    CONTENT_EMBEDDING   VECTOR,          -- sinh embedding tu COMPLAINT_CONTENT
    CONSTRAINT PK_CUSTOMER_COMPLAINT PRIMARY KEY (COMPLAINT_ID),
    CONSTRAINT FK_COMPLAINT_CATEGORY FOREIGN KEY (CATEGORY_ID)
        REFERENCES COMPLAINT_CATEGORY (CATEGORY_ID)
);

-- Bang lich su xu ly khieu nai
CREATE TABLE RESOLUTION_HISTORY (
    RESOLUTION_ID        NUMBER          NOT NULL,
    COMPLAINT_ID         NUMBER          NOT NULL,
    RESOLUTION_DATE      DATE            NOT NULL,
    HANDLED_BY           VARCHAR2(150),
    RESOLUTION_CONTENT   VARCHAR2(2000)  NOT NULL,
    RESOLUTION_RESULT    VARCHAR2(100)   NOT NULL,
    CONSTRAINT PK_RESOLUTION_HISTORY PRIMARY KEY (RESOLUTION_ID),
    CONSTRAINT FK_RESOLUTION_COMPLAINT FOREIGN KEY (COMPLAINT_ID)
        REFERENCES CUSTOMER_COMPLAINT (COMPLAINT_ID)
);

-- Index ho tro loc theo san pham / loai / thoi gian
CREATE INDEX IDX_COMPLAINT_CATEGORY ON CUSTOMER_COMPLAINT (CATEGORY_ID);
CREATE INDEX IDX_COMPLAINT_PRODUCT  ON CUSTOMER_COMPLAINT (PRODUCT_NAME);
CREATE INDEX IDX_COMPLAINT_DATE     ON CUSTOMER_COMPLAINT (COMPLAINT_DATE);
CREATE INDEX IDX_RESOLUTION_COMPLAINT ON RESOLUTION_HISTORY (COMPLAINT_ID);

-- Vector Index cho semantic search (sau khi da sinh embedding)
-- CREATE VECTOR INDEX IDX_COMPLAINT_VECTOR ON CUSTOMER_COMPLAINT (CONTENT_EMBEDDING)
--   ORGANIZATION NEIGHBOR PARTITIONS
--   DISTANCE COSINE
--   WITH TARGET ACCURACY 95;



-- =============================================================
-- DROP: Xóa các bảng khi không cần (chạy trước khi tạo lại DDL)
-- Thứ tự XÓA ngược với thứ tự TẠO vì có ràng buộc khóa ngoại
-- =============================================================

DROP TABLE RESOLUTION_HISTORY CASCADE CONSTRAINTS PURGE;
DROP TABLE CUSTOMER_COMPLAINT CASCADE CONSTRAINTS PURGE;
DROP TABLE COMPLAINT_CATEGORY CASCADE CONSTRAINTS PURGE;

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
