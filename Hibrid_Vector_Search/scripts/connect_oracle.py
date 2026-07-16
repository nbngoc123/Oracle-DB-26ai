"""
Kết nối Oracle Database - Vector Search Project
Connection: Vector_DB
User: dev | Host: localhost | Port: 1521 | Service: FREEPDB1
"""

import oracledb

# ── Cấu hình kết nối ──────────────────────────────────────────────
DB_CONFIG = {
    "user":         "dev",
    "password":     "thanhno1303",
    "host":         "localhost",
    "port":         1521,
    "service_name": "FREEPDB1",
}


def get_connection():
    """Trả về một connection tới Oracle DB."""
    conn = oracledb.connect(
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        service_name=DB_CONFIG["service_name"],
    )
    return conn


def test_connection():
    """Kiểm tra kết nối và in thông tin DB."""
    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Kiểm tra phiên bản Oracle
        cursor.execute("SELECT banner FROM v$version WHERE rownum = 1")
        version = cursor.fetchone()[0]
        print(f"[OK] Ket noi thanh cong!")
        print(f"   Oracle version : {version}")

        # Kiem tra user hien tai
        cursor.execute("SELECT USER FROM dual")
        current_user = cursor.fetchone()[0]
        print(f"   Current user   : {current_user}")

        # Kiem tra ho tro VECTOR
        cursor.execute("""
            SELECT COUNT(*) 
            FROM all_types 
            WHERE type_name = 'VECTOR'
        """)
        vec_count = cursor.fetchone()[0]
        if vec_count > 0:
            print(f"   VECTOR support : [YES] Oracle AI Vector Search san sang!")
        else:
            print(f"   VECTOR support : [NO]  Chua thay - kiem tra lai phien ban")

        cursor.close()
        conn.close()

    except oracledb.DatabaseError as e:
        error, = e.args
        print(f"❌ Lỗi kết nối Oracle:")
        print(f"   Code    : {error.code}")
        print(f"   Message : {error.message}")
        raise


if __name__ == "__main__":
    test_connection()
