import os
import sys
import tempfile
import shutil

# 1. Establish temporary isolated database BEFORE importing app.*
_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

_TEST_DB_DIR = tempfile.mkdtemp(prefix="humeen_isolated_tests_")
_TEST_DB_PATH = os.path.join(_TEST_DB_DIR, "test_suite.db")
if os.environ.get("TEST_MYSQL_URL"):
    os.environ["DATABASE_URL"] = os.environ["TEST_MYSQL_URL"]
elif not os.environ.get("DATABASE_URL", "").startswith("mysql"):
    os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH}"

import pytest
from sqlalchemy import text
from app.database.session import engine, Base, SessionLocal
import app.models  # noqa: F401
from seed import seed_database
from app.ai.config import ai_config
from app.ai.runner import AIRunner


def reset_and_seed_isolated_db():
    """Completely reset all tables and re-seed baseline HUMEEN OS data into the isolated test DB."""
    # Dispose pooled connections cleanly before dropping/recreating tables
    AIRunner.set_provider_override(None)
    ai_config.OPENAI_API_KEY = None
    ai_config.OPENAI_ENABLED = False

    fk_off = "SET FOREIGN_KEY_CHECKS=0;" if engine.dialect.name == "mysql" else "PRAGMA foreign_keys=OFF;"
    fk_on = "SET FOREIGN_KEY_CHECKS=1;" if engine.dialect.name == "mysql" else "PRAGMA foreign_keys=ON;"
    with engine.begin() as conn:
        conn.execute(text(fk_off))
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(text(fk_on))
    seed_database()
    # Ensure legacy test identities (@humeen.com aliases) exist in isolated test DB
    from app.models.identity import User, Role, UserRole
    from app.models.core import Branch
    from app.core.security import get_password_hash
    db = SessionLocal()
    try:
        branch = db.query(Branch).first()
        for email, full_name, role_name in [
            ("priya.d@humeen.com", "Priya Dharshini", "HR Manager"),
            ("kavitha.r@humeen.com", "Kavitha Rajan", "Employee"),
        ]:
            if not db.query(User).filter(User.email == email).first():
                u = User(
                    email=email,
                    password_hash=get_password_hash("humeen12345"),
                    is_active=True,
                    default_branch_id=branch.id if branch else None,
                )
                db.add(u)
                db.flush()
                r = db.query(Role).filter(Role.name == role_name).first()
                if r:
                    db.add(UserRole(user_id=u.id, role_id=r.id))
        db.commit()
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def isolated_test_database_lifecycle():
    """Creates the temporary database once for the session and removes it on exit."""
    reset_and_seed_isolated_db()
    yield
    engine.dispose()
    shutil.rmtree(_TEST_DB_DIR, ignore_errors=True)


@pytest.fixture(scope="module", autouse=True)
def fresh_module_database():
    """Resets AI provider overrides per module without dropping/reseeding all MySQL tables every module."""
    AIRunner.set_provider_override(None)
    ai_config.OPENAI_API_KEY = None
    ai_config.OPENAI_ENABLED = False
    yield
