-- =============================================================
-- DDL: Regulatory Document Management - Oracle AI Database 26ai
-- Module: Hybrid Document Retrieval Service (Hybrid Vector Search)
-- =============================================================


-- =============================================================
-- DROP: Xóa bảng Regulatory Document Management khi không cần
-- =============================================================

DROP TABLE REGULATORY_DOCUMENT CASCADE CONSTRAINTS PURGE;


CREATE TABLE REGULATORY_DOCUMENT (
    DOCUMENT_ID         NUMBER          NOT NULL,
    DOCUMENT_CODE        VARCHAR2(50)    NOT NULL,   -- Ma van ban, vi du: 15/2024/TT-NHNN
    DOCUMENT_NAME         VARCHAR2(500)   NOT NULL,   -- Ten van ban
    ISSUING_AUTHORITY     VARCHAR2(200)   NOT NULL,   -- Co quan ban hanh
    ISSUE_DATE            DATE            NOT NULL,   -- Ngay ban hanh
    EFFECTIVE_DATE        DATE            NOT NULL,   -- Ngay co hieu luc
    EXPIRY_DATE           DATE,                       -- Ngay het hieu luc (NULL = con hieu luc vo thoi han)
    EFFECT_STATUS         VARCHAR2(50)    NOT NULL,   -- Trang thai hieu luc
    DOCUMENT_TYPE         VARCHAR2(50)    NOT NULL,   -- Loai van ban
    TOPIC                 VARCHAR2(200)   NOT NULL,   -- Chu de
    CONTENT                CLOB            NOT NULL,   -- Noi dung van ban
    DOCUMENT_VERSION      VARCHAR2(20)    NOT NULL,   -- Phien ban van ban
    CONTENT_EMBEDDING     VECTOR,                     -- Embedding sinh tu CONTENT (Vector Search)
    CONSTRAINT PK_REGULATORY_DOCUMENT PRIMARY KEY (DOCUMENT_ID),
    CONSTRAINT UQ_DOCUMENT_CODE_VERSION UNIQUE (DOCUMENT_CODE, DOCUMENT_VERSION)
);

-- Index ho tro loc va tim kiem
CREATE INDEX IDX_DOC_CODE          ON REGULATORY_DOCUMENT (DOCUMENT_CODE);
CREATE INDEX IDX_DOC_TYPE          ON REGULATORY_DOCUMENT (DOCUMENT_TYPE);
CREATE INDEX IDX_DOC_AUTHORITY     ON REGULATORY_DOCUMENT (ISSUING_AUTHORITY);
CREATE INDEX IDX_DOC_STATUS        ON REGULATORY_DOCUMENT (EFFECT_STATUS);
CREATE INDEX IDX_DOC_TOPIC         ON REGULATORY_DOCUMENT (TOPIC);
CREATE INDEX IDX_DOC_EFFECTIVE     ON REGULATORY_DOCUMENT (EFFECTIVE_DATE);

-- Oracle Text Index cho keyword / full-text search (phuc vu Hybrid Search)
-- CREATE INDEX IDX_DOC_TEXT ON REGULATORY_DOCUMENT (CONTENT)
--   INDEXTYPE IS CTXSYS.CONTEXT;

-- Vector Index cho semantic search (sau khi da sinh embedding)
-- CREATE VECTOR INDEX IDX_DOC_VECTOR ON REGULATORY_DOCUMENT (CONTENT_EMBEDDING)
--   ORGANIZATION NEIGHBOR PARTITIONS
--   DISTANCE COSINE
--   WITH TARGET ACCURACY 95;

-- Hybrid Vector Index (ket hop keyword + vector)
-- CREATE HYBRID VECTOR INDEX IDX_DOC_HYBRID ON REGULATORY_DOCUMENT (CONTENT, CONTENT_EMBEDDING);
