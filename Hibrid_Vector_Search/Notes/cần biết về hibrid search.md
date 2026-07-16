Nếu mục tiêu của bạn là **nắm trọn kiến thức về "Approximate Similarity Search using Vector Index" (Tìm kiếm tương tự gần đúng bằng chỉ mục vector)** trong **Oracle AI Vector Search 26ai**, thì mình sẽ chia thành các tầng kiến thức từ nền tảng đến nâng cao. Không chỉ học cách tạo index mà còn phải hiểu **tại sao Oracle thiết kế như vậy**.

---

# 1. Kiến thức nền tảng (Bắt buộc)

Đây là phần phải hiểu trước khi học ANN.

## 1.1 Embedding là gì

Hiểu:

* Embedding Vector
* Dimension
* Dense Vector
* Sparse Vector
* Float32
* Binary Vector

Ví dụ

```
"Oracle Database"

↓

Embedding

↓

[0.24, -0.81, 0.56, ...]
```

Hiểu được:

* mỗi chiều mang ý nghĩa gì
* vì sao không đọc được
* vì sao vector gần nhau thì ý nghĩa gần nhau

---

## 1.2 Distance Metrics

Oracle hỗ trợ:

* COSINE
* EUCLIDEAN
* DOT PRODUCT
* HAMMING

Phải hiểu

Cosine

```
hai vector

góc càng nhỏ
→ càng giống
```

Euclidean

```
khoảng cách hình học
```

Dot Product

```
độ tương đồng theo tích vô hướng
```

Hamming

```
binary vector
```

---

## 1.3 Similarity Search

Hiểu:

```
Query

↓

Embedding

↓

so sánh với toàn bộ vector

↓

Top-K
```

Ví dụ

```
"AI Database"

↓

embedding

↓

Document A

Document B

Document C

↓

Top 3
```

---

# 2. Exact Search

Đây là phần trước ANN.

Oracle gọi là

Exact Similarity Search

Hiểu:

```
FULL SCAN

↓

so sánh từng vector

↓

100% chính xác
```

Ưu

* Accuracy = 100%

Nhược

```
10 triệu vector

↓

10 triệu phép tính
```

---

# 3. Approximate Nearest Neighbor (ANN)

Đây là trọng tâm.

Hiểu:

```
Không tìm chính xác tuyệt đối

↓

Tìm gần đúng

↓

Nhanh hơn rất nhiều
```

Ví dụ

```
Exact

100 ms

ANN

3 ms

độ chính xác

99%
```

---

# 4. Vector Index

Đây là kiến thức quan trọng nhất.

Hiểu

Vector Index là gì?

Không giống

```
B-tree

Hash

Bitmap
```

mà là

```
Vector

↓

chia không gian

↓

tìm nhanh
```

Hiểu vai trò

```
Embedding

↓

Vector Index

↓

ANN Search
```

---

# 5. Hai loại Vector Index của Oracle

Đây là phần bắt buộc.

---

## HNSW

Hierarchical Navigable Small World

Phải hiểu

Nguyên lý

```
Layer 3

○

↓

Layer 2

○ ○ ○

↓

Layer 1

○○○○○○○
```

Search

```
tầng cao

↓

xuống tầng thấp

↓

đến node gần nhất
```

Ưu

* rất nhanh
* accuracy cao

Nhược

* build lâu
* RAM nhiều

---

## IVF

Inverted File Index

Hiểu

```
Toàn bộ vector

↓

Cluster

↓

Cluster A

Cluster B

Cluster C

↓

query

↓

chỉ tìm trong vài cluster
```

Ưu

* build nhanh

* ít RAM

Nhược

accuracy thấp hơn HNSW

---

# 6. Tạo Vector Index

Biết

```
CREATE VECTOR INDEX
```

Hiểu các tham số

Ví dụ

```
USING HNSW

DISTANCE COSINE

DIMENSION 768
```

Hiểu từng tham số làm gì.

---

# 7. Optimizer

Oracle Optimizer quyết định

```
Index Scan

hay

Full Scan
```

Hiểu:

```
Cost

↓

Statistics

↓

Execution Plan
```

---

# 8. Query ANN

Ví dụ

```
ORDER BY VECTOR_DISTANCE(...)
FETCH FIRST 10 ROWS
```

Hiểu

Top-K Search

```
Top 5

Top 10

Top 100
```

---

# 9. Recall

Khái niệm quan trọng nhất khi đánh giá ANN.

Hiểu

```
Exact

Top 10

↓

ANN

Top 10

↓

trùng bao nhiêu?
```

Ví dụ

Exact

```
A
B
C
D
E
```

ANN

```
A
B
C
F
G
```

Recall

```
3/5

=60%
```

---

# 10. Accuracy vs Speed

Đây là trade-off.

Hiểu

```
Accuracy ↑

↓

Speed ↓
```

Ngược lại

```
Speed ↑

↓

Accuracy ↓
```

Oracle cho phép điều chỉnh.

---

# 11. Index Parameters

Đây là phần tài liệu Oracle nói khá nhiều.

Đối với HNSW

Hiểu các tham số như:

* M
* EF_CONSTRUCTION
* EF_SEARCH

Tác động

```
EF_SEARCH ↑

↓

Recall ↑

↓

Latency ↑
```

---

Đối với IVF

Hiểu

* Number of Clusters
* Probe Count

Ví dụ

```
Cluster

100

↓

Probe

10
```

Probe càng lớn

↓

Recall cao hơn

↓

Search chậm hơn

---

# 12. Execution Plan

Biết đọc

```
EXPLAIN PLAN
```

Hiểu

```
VECTOR INDEX SCAN

VECTOR INDEX RANGE SCAN

FULL VECTOR SCAN
```

---

# 13. Hybrid Search

ANN thường kết hợp SQL.

Ví dụ

```
WHERE category='AI'

AND

Vector Search

↓

Top-K
```

Hiểu

```
Structured Filter

+

Semantic Search
```

---

# 14. Benchmark

Biết đánh giá

* Recall
* Latency
* Throughput
* Memory
* Build Time
* Index Size

---

# 15. Khi nào dùng HNSW và IVF

| Tiêu chí                      | HNSW            | IVF                |
| ----------------------------- | --------------- | ------------------ |
| Build Index                   | Chậm            | Nhanh              |
| Search                        | Rất nhanh       | Nhanh              |
| Recall                        | Cao             | Trung bình đến cao |
| RAM                           | Cao             | Thấp hơn           |
| Dữ liệu thay đổi thường xuyên | Kém phù hợp hơn | Phù hợp hơn        |
| Dataset rất lớn               | Tốt             | Rất tốt            |

---

# Lộ trình học khuyến nghị

Để nắm vững phần này, bạn nên học theo thứ tự sau:

1. **Vector và Embedding**: khái niệm vector, embedding, số chiều (dimension), các loại vector.
2. **Distance Metrics**: Cosine, Euclidean, Dot Product, Hamming và khi nào dùng từng loại.
3. **Exact Similarity Search**: cách tìm kiếm chính xác và hạn chế về hiệu năng.
4. **Approximate Nearest Neighbor (ANN)**: ý tưởng, lợi ích và sự đánh đổi giữa tốc độ và độ chính xác.
5. **Vector Index**: vai trò của chỉ mục vector trong việc tăng tốc ANN.
6. **HNSW và IVF**: nguyên lý hoạt động, ưu nhược điểm, trường hợp sử dụng.
7. **Tạo và cấu hình Vector Index**: cú pháp `CREATE VECTOR INDEX`, các tham số của HNSW và IVF.
8. **Thực thi truy vấn ANN**: sử dụng `VECTOR_DISTANCE`, `FETCH FIRST K ROWS`, kết hợp với SQL.
9. **Oracle Optimizer & Execution Plan**: cách Oracle quyết định dùng vector index hay full scan, đọc `EXPLAIN PLAN`.
10. **Đánh giá và tối ưu**: Recall, Latency, Throughput, Memory, Build Time và lựa chọn HNSW hay IVF phù hợp.

---

## Nếu mục tiêu của bạn là làm báo cáo hoặc thuyết trình Oracle AI Database 26ai

Mình khuyên nên ưu tiên theo tỷ lệ sau:

* **30%**: Nền tảng (Embedding, Vector, Distance Metrics).
* **40%**: ANN và Vector Index (HNSW, IVF, cách hoạt động, tham số).
* **20%**: Thực hành trên Oracle (tạo index, truy vấn, `EXPLAIN PLAN`, tối ưu).
* **10%**: Benchmark và các best practices.

Đây là các nội dung cốt lõi giúp bạn không chỉ biết **cách sử dụng** mà còn giải thích được **nguyên lý hoạt động và lý do Oracle AI Vector Search đạt hiệu năng cao**.
