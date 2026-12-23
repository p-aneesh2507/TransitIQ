from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# -----------------------------------------
# DATABASE LOCATION
# -----------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_DIR = PROJECT_ROOT / "data"

DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = f"sqlite:///{DATABASE_DIR / 'transitiq.db'}"

# -----------------------------------------
# DATABASE ENGINE
# -----------------------------------------

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# -----------------------------------------
# DATABASE SESSION
# -----------------------------------------

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# -----------------------------------------
# BASE FOR DATABASE MODELS
# -----------------------------------------

Base = declarative_base()

# -----------------------------------------
# DATABASE SESSION DEPENDENCY
# -----------------------------------------

def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
