import oracledb
import array
import numpy as np
import onnxruntime as ort
import onnxruntime_extensions as ortx

# ── 1. Cấu hình kết nối & Khởi tạo Model ────────────────────────
DB_CONFIG = {
    "user":         "dev",
    "password":     "thanhno1303",
    "host":         "localhost",
    "port":         1521,
    "service_name": "FREEPDB1",
}

print("Dang tai augmented ONNX Model tu local...")

# Cấu hình ONNX Runtime để nạp thư viện custom ops (cho Tokenizer)
sess_opt = ort.SessionOptions()
sess_opt.register_custom_ops_library(ortx.get_library_path())

onnx_model_path = r"d:\Airflow\INDA\Oracle DB ai26\Vector_Search\model\multilingual_e5_small.onnx"
session = ort.InferenceSession(onnx_model_path, sess_opt, providers=['CPUExecutionProvider'])

def get_embedding(text):
    # Model này đã được Oracle 'augment' (nhúng sẵn Tokenizer bên trong graph).
    # Chúng ta chỉ cần truyền text thô (với tiền tố) vào!
    # Định dạng input của model augmented: numpy array chữ (string array)
    ort_inputs = {
        'input': np.array([text], dtype=object)
    }
    
    # Lấy output trực tiếp là vector embedding 384 chiều đã tính toán sẵn
    ort_outputs = session.run(['embedding'], ort_inputs)
    embedding = ort_outputs[0][0] # Kết quả là [[emb]]
    return embedding.tolist()

def get_connection():
    return oracledb.connect(**DB_CONFIG)

# ── 2. Hàm tạo và lưu Embedding vào DB ─────────────────────────
def update_embeddings_in_db():
    print("\n--- CAP NHAT EMBEDDING CHO DU LIEU CU ---")
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT COMPLAINT_ID, COMPLAINT_CONTENT 
        FROM CUSTOMER_COMPLAINT 
        WHERE CONTENT_EMBEDDING IS NULL
    """)
    rows = cursor.fetchall()
    
    if not rows:
        print("[OK] Tat ca khieu nai da co embedding.")
        return

    print(f"Tien hanh tao embedding cho {len(rows)} khieu nai bang augmented ONNX model...")
    
    update_sql = """
        UPDATE CUSTOMER_COMPLAINT
        SET CONTENT_EMBEDDING = :1
        WHERE COMPLAINT_ID = :2
    """
    
    batch_data = []
    for comp_id, content in rows:
        text_to_embed = f"passage: {content}"
        emb = get_embedding(text_to_embed)
        vec = array.array("f", emb)
        batch_data.append((vec, comp_id))
    
    cursor.executemany(update_sql, batch_data)
    conn.commit()
    print(f"[OK] Da luu {len(rows)} embedding vao database.")
    
    cursor.close()
    conn.close()

# ── 3. Tìm kiếm và Gợi ý xử lý ──────────────────────────────────
def search_complaint(new_complaint_text, product_filter=None, top_k=5):
    print("\n" + "="*60)
    print(f"[TIM KIEM GIONG NHAU] KHIEU NAI MOI:\n>> {new_complaint_text}")
    if product_filter:
        print(f"   [Loc theo san pham]: {product_filter}")
    print("="*60)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    query_text = f"query: {new_complaint_text}"
    query_emb = get_embedding(query_text)
    query_vec = array.array("f", query_emb)
    
    sql = """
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
        WHERE c.CONTENT_EMBEDDING IS NOT NULL
    """
    
    params = [query_vec]
    
    if product_filter:
        sql += " AND c.PRODUCT_NAME = :2"
        params.append(product_filter)
        
    sql += """
        ORDER BY distance
        FETCH FIRST :3 ROWS ONLY
    """
    params.append(top_k)
    
    cursor.execute(sql, params)
    results = cursor.fetchall()
    
    if not results:
        print("Khong tim thay khieu nai nao tuong tu.")
        return
        
    print(f"\n[!] TIM THAY {len(results)} KHIEU NAI TUONG TU NHAT:")
    
    suggested_actions = []
    
    for row in results:
        comp_id, prod, cat, content, res_content, res_result, dist = row
        similarity_score = 1 - dist
        
        print("-" * 60)
        print(f" ID: {comp_id} | San pham: {prod} | Loai: {cat}")
        print(f" Score (Tuong dong): {similarity_score:.4f}  (Distance: {dist:.4f})")
        print(f" Noi dung KH       : {content}")
        print(f" Cach da xu ly     : {res_content or 'Chua co thong tin'}")
        print(f" Ket qua xu ly     : {res_result or 'N/A'}")
        
        if res_content and res_result == 'Thành công':
            suggested_actions.append(res_content)

    print("\n" + "="*60)
    print("[GOI Y HUONG XU LY BAN DAU]")
    if suggested_actions:
        print("Dua tren truong hop tuong tu nhat da xu ly thanh cong, ban nen:")
        print(f" => {suggested_actions[0]}")
    else:
        print("Chua co goi y ro rang do cac ca tuong tu chua co lich su xu ly thanh cong.")
    print("="*60 + "\n")
    
    cursor.close()
    conn.close()

if __name__ == "__main__":
    # update_embeddings_in_db()
    
    new_case = "Máy giặt của tôi bị kêu rất to và rung lắc mạnh khi vắt"
    search_complaint(new_case, top_k=3)
    
    new_case_2 = "Tôi không thể đăng nhập vào ứng dụng trên điện thoại, cứ báo lỗi mật khẩu"
    search_complaint(new_case_2, product_filter="App Mobile", top_k=2)
