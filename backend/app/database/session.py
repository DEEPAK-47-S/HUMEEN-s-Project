import time
from typing import Dict, Any, Optional
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config.settings import settings

# Engine configuration supporting MySQL 8.4 LTS and SQLite development
connect_args: Dict[str, Any] = {}
engine_kwargs: Dict[str, Any] = {"echo": False}

is_mysql = settings.DATABASE_URL.startswith("mysql") or "pymysql" in settings.DATABASE_URL
is_sqlite = settings.DATABASE_URL.startswith("sqlite")

# Production safety enforcement: SQLite is strictly forbidden in production
if settings.ENVIRONMENT == "production":
    if is_sqlite or not is_mysql:
        raise RuntimeError(
            "CRITICAL DATABASE CONFIGURATION ERROR: Production environment requires MySQL 8.4 (mysql+pymysql://...). "
            f"Silent fallback to SQLite or non-MySQL dialects is strictly prohibited in production. "
            f"Configured URL: '{settings.DATABASE_URL.split('@')[-1]}'"
        )

if is_sqlite:
    connect_args["check_same_thread"] = False
elif is_mysql:
    # MySQL 8.4 Production pooling and network resilience
    connect_args.update({
        "charset": "utf8mb4",
        "connect_timeout": 10,
    })
    engine_kwargs.update({
        "pool_pre_ping": True,
        "pool_recycle": 1800,      # Recycle connections before MySQL wait_timeout
        "pool_size": 25,           # Steady-state connection pool size for enterprise concurrency
        "max_overflow": 50,        # Burst headroom for 100+ concurrent users
        "pool_timeout": 30,        # Max wait for available connection
    })
else:
    # General non-sqlite production pooling
    engine_kwargs.update({
        "pool_pre_ping": True,
        "pool_recycle": 3600,
        "pool_size": 10,
        "max_overflow": 20,
    })

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    **engine_kwargs
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_database_status(custom_engine=None) -> Dict[str, Any]:
    """
    Independent database diagnostic probe.
    Measures connectivity, latency, dialect, and table count.
    Works for both MySQL 8.4 and SQLite.
    """
    target_engine = custom_engine or engine
    url = str(target_engine.url)
    dialect = target_engine.dialect.name
    
    t0 = time.time()
    try:
        with target_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            inspector = inspect(target_engine)
            tables = inspector.get_table_names()
            latency_ms = round((time.time() - t0) * 1000, 2)
            
            return {
                "connected": True,
                "dialect": dialect,
                "is_mysql": dialect == "mysql",
                "is_sqlite": dialect == "sqlite",
                "database": target_engine.url.database or "local",
                "tables_count": len(tables),
                "tables": sorted(tables),
                "latency_ms": latency_ms,
                "error": None,
            }
    except Exception as ex:
        latency_ms = round((time.time() - t0) * 1000, 2)
        return {
            "connected": False,
            "dialect": dialect,
            "is_mysql": dialect == "mysql",
            "is_sqlite": dialect == "sqlite",
            "database": target_engine.url.database or "local",
            "tables_count": 0,
            "tables": [],
            "latency_ms": latency_ms,
            "error": str(ex),
        }


def validate_production_database(db_url: Optional[str] = None, env: Optional[str] = None) -> None:
    """
    Enforces production database safety:
    1. Prohibits SQLite and non-MySQL dialects when ENVIRONMENT == 'production'.
    2. Proves connectivity to the production database; fails cleanly and loudly without silent fallback.
    """
    check_env = env or settings.ENVIRONMENT
    check_url = db_url or settings.DATABASE_URL
    check_is_mysql = check_url.startswith("mysql") or "pymysql" in check_url
    check_is_sqlite = check_url.startswith("sqlite")

    if check_env == "production":
        if check_is_sqlite or not check_is_mysql:
            raise RuntimeError(
                "CRITICAL DATABASE CONFIGURATION ERROR: Production environment requires MySQL 8.4 (mysql+pymysql://...). "
                f"Silent fallback to SQLite is strictly forbidden in production. "
                f"Configured dialect: {'sqlite' if check_is_sqlite else 'unknown'}"
            )
        status = get_database_status()
        if not status["connected"]:
            raise RuntimeError(
                f"CRITICAL PRODUCTION DATABASE FAILURE: Unable to connect to configured MySQL database: {status['error']}. "
                "Application startup aborted. No silent fallback permitted."
            )

