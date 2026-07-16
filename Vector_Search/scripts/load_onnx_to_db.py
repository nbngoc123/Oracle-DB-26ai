import oracledb
import json

DB_CONFIG = {
    "user":         "dev",
    "password":     "thanhno1303",
    "host":         "localhost",
    "port":         1521,
    "service_name": "FREEPDB1",
}

onnx_path = r"d:\Airflow\INDA\Oracle DB ai26\Vector_Search\model\multilingual_e5_small.onnx"

print("Đang đọc file ONNX...")
with open(onnx_path, "rb") as f:
    onnx_data = f.read()

print(f"Kích thước file: {len(onnx_data)/1024/1024:.2f} MB")

conn = oracledb.connect(**DB_CONFIG)
cursor = conn.cursor()

# Thử drop model cũ
print("Xóa model cũ nếu có...")
try:
    cursor.execute("BEGIN DBMS_VECTOR.DROP_ONNX_MODEL(model_name => 'MULTILINGUAL_E5_SMALL', force => true); END;")
except Exception as e:
    pass

print("Import ONNX Model vào Oracle Database...")
try:
    metadata = json.dumps({"function" : "embedding", "embeddingOutput" : "embedding", "input": {"input": ["DATA"]}})
    
    # Import qua DBMS_VECTOR.LOAD_ONNX_MODEL or DBMS_DATA_MINING.IMPORT_ONNX_MODEL
    # Cách tốt nhất qua python: tạo blob
    blob = conn.createlob(oracledb.DB_TYPE_BLOB)
    blob.write(onnx_data)
    
    cursor.execute("""
        BEGIN
            DBMS_DATA_MINING.import_onnx_model (
                model_name => 'MULTILINGUAL_E5_SMALL',
                model_data => :1,
                metadata => JSON(:2)
            );
        END;
    """, [blob, metadata])
    print("✅ Import thành công!")
except Exception as e:
    print("❌ Lỗi import:", e)

cursor.close()
conn.close()
