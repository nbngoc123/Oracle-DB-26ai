import oracledb
from app.core.config import settings

_pool: oracledb.ConnectionPool | None = None


def get_pool() -> oracledb.ConnectionPool:
    global _pool
    if _pool is None:
        raise RuntimeError("Connection pool has not been initialized.")
    return _pool


def create_pool() -> None:
    global _pool
    _pool = oracledb.create_pool(
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        service_name=settings.DB_SERVICE,
        min=settings.DB_POOL_MIN,
        max=settings.DB_POOL_MAX,
    )
    print(f"[DB] Connection pool created: min={settings.DB_POOL_MIN}, max={settings.DB_POOL_MAX}")


def close_pool() -> None:
    global _pool
    if _pool:
        _pool.close()
        _pool = None
        print("[DB] Connection pool closed.")
