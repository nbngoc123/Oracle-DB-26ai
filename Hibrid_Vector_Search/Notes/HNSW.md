Lệnh này tạo **HNSW Vector Index** cho cột `embedding` để Oracle có thể thực hiện **Approximate Nearest Neighbor (ANN)** thay vì phải quét toàn bộ bảng.

Ta phân tích từng phần:

```sql
CREATE VECTOR INDEX galaxies_hnsw_idx
ON galaxies (embedding)
ORGANIZATION INMEMORY NEIGHBOR GRAPH
DISTANCE COSINE
WITH TARGET ACCURACY 95;
```

---

# Cấu trúc tổng quát

```text
CREATE VECTOR INDEX
        │
        ├── Tên index
        ├── Bảng và cột vector
        ├── Loại vector index
        ├── Distance Metric
        └── Target Accuracy
```

---

# 1. CREATE VECTOR INDEX

```sql
CREATE VECTOR INDEX galaxies_hnsw_idx
```

Tạo một **Vector Index**.

Khác với

```sql
CREATE INDEX
```

vì đây không phải B-Tree.

Oracle sẽ tạo một **chỉ mục chuyên biệt cho vector**.

Ví dụ

```text
Table

Embedding

↓

Vector Index
```

Thay vì

```text
Embedding

↓

Full Scan
```

---

# 2. ON galaxies (embedding)

```sql
ON galaxies (embedding)
```

Nghĩa là

tạo index cho

```text
Table

galaxies
```

và cột

```text
embedding
```

Ví dụ

| id | name | embedding   |
| -- | ---- | ----------- |
| 1  | M31  | [0,2,2,0,0] |
| 2  | M33  | [0,0,1,0,0] |
| 3  | M58  | [1,1,1,0,0] |

Oracle sẽ xây dựng graph dựa trên các vector này.

---

# 3. ORGANIZATION INMEMORY NEIGHBOR GRAPH

Đây là phần quan trọng nhất.

```sql
ORGANIZATION INMEMORY NEIGHBOR GRAPH
```

Nó gồm 3 ý:

---

## INMEMORY

Oracle lưu cấu trúc HNSW trong RAM.

Không phải

```text
Disk

↓

đọc từng block
```

Mà là

```text
RAM

↓

Graph
```

nên tìm rất nhanh.

---

## NEIGHBOR

Neighbor nghĩa là

**mỗi vector biết các hàng xóm gần nó nhất.**

Ví dụ

```text
M31

↓

M58

↓

M77
```

Oracle tạo liên kết

```text
M31 ----- M58
  |
  |
 M77
```

Không phải tất cả đều nối với nhau.

Chỉ nối các vector gần nhau.

---

## GRAPH

Oracle tạo

một đồ thị.

Ví dụ

```text
          M31
         /   \
      M58----M77
       |      |
      M33----M63
```

Node

↓

Vector

Edge

↓

Neighbor

Oracle tìm kiếm bằng cách đi trên graph này.

Không phải duyệt toàn bộ bảng.

---

## Tại sao gọi là HNSW?

Oracle không ghi

```sql
HNSW
```

mà ghi

```sql
INMEMORY NEIGHBOR GRAPH
```

Nhưng trong Oracle AI Database,

đây chính là cách khai báo **HNSW Index**.

---

# 4. DISTANCE COSINE

```sql
DISTANCE COSINE
```

Đây là

**Distance Metric**

Oracle phải biết

hai vector giống nhau bằng cách nào.

Ví dụ

Query

```text
[0,1,1,0,0]
```

Oracle tính

```text
Cosine Distance
```

với

```text
M31
```

rồi

```text
M33
```

rồi

```text
M58
```

...

Sau đó sắp xếp.

Nếu tạo index bằng

```sql
DISTANCE COSINE
```

thì query cũng nên dùng

```sql
VECTOR_DISTANCE(..., COSINE)
```

để Oracle sử dụng đúng index.

---

# 5. WITH TARGET ACCURACY 95

Đây là phần ANN.

```sql
WITH TARGET ACCURACY 95
```

Không có nghĩa

```text
95%

chính xác tuyệt đối
```

Mà nghĩa là

Oracle sẽ xây dựng graph sao cho

mục tiêu

```text
Recall ≈95%
```

Ví dụ

Exact Search

```text
Top-10

↓

10 kết quả đúng
```

HNSW

```text
Top-10

↓

9 hoặc 10

đúng
```

Đổi lại

nhanh hơn nhiều.

---

## Oracle dùng nó khi nào?

Oracle dùng

```text
95
```

để quyết định

các tham số nội bộ

như

* số neighbor
* cấu trúc graph
* chiến lược tìm kiếm

Bạn không cần chỉ định trực tiếp.

---

# Oracle làm gì khi chạy lệnh này?

Giả sử bảng có

```text
9 vector
```

Oracle sẽ

### Bước 1

Đọc toàn bộ vector

```text
M31

M33

M58

...
```

↓

### Bước 2

Tính khoảng cách giữa các vector

↓

### Bước 3

Chọn neighbor

Ví dụ

```text
M31

↓

M58

↓

M77
```

↓

### Bước 4

Xây dựng graph

```text
        M31
       /   \
    M58----M77
      |
     M33
```

↓

### Bước 5

Lưu graph vào

```text
Vector Memory Area
```

và tạo các bảng phụ nội bộ (ví dụ `VECTOR$...HNSW_ROWID_VID_MAP`) để ánh xạ giữa **Vector ID** và **ROWID** của bảng.

---

# Khi truy vấn

```sql
SELECT name
FROM galaxies
ORDER BY VECTOR_DISTANCE(
embedding,
to_vector('[0,1,1,0,0]'),
COSINE)
FETCH FIRST 3 ROWS ONLY
WITH TARGET ACCURACY 90;
```

Oracle sẽ

```text
Query Vector

↓

HNSW Graph

↓

Greedy Search

↓

Top-3 Vector

↓

ROWID

↓

Đọc bảng galaxies

↓

Trả về name
```

không cần so sánh với toàn bộ các vector trong bảng.

---

## Tóm tắt

| Thành phần                              | Ý nghĩa                                                                                                      |
| --------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `CREATE VECTOR INDEX galaxies_hnsw_idx` | Tạo một vector index tên `galaxies_hnsw_idx`.                                                                |
| `ON galaxies (embedding)`               | Chỉ mục được xây dựng trên cột vector `embedding` của bảng `galaxies`.                                       |
| `ORGANIZATION INMEMORY NEIGHBOR GRAPH`  | Chọn kiểu chỉ mục HNSW: lưu đồ thị lân cận trong bộ nhớ để tìm kiếm ANN nhanh.                               |
| `DISTANCE COSINE`                       | Sử dụng **Cosine Distance** làm thước đo độ tương đồng.                                                      |
| `WITH TARGET ACCURACY 95`               | Đặt mục tiêu khoảng **95% recall**, Oracle sẽ tự điều chỉnh cấu trúc và thuật toán HNSW để đạt mục tiêu này. |

Đây là quy trình hoàn chỉnh từ khi tạo index đến khi truy vấn bằng HNSW trong Oracle AI Vector Search.
