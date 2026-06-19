from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings

# In SQLAlchemy, the connection URL for asyncpg or psycopg2 differs slightly.
# We'll use sync SQLAlchemy with psycopg2 as per the original spring boot jpa synchronous flow.
# The URL from .env might need `postgresql+psycopg2://` but we'll adapt if needed.
engine_url = settings.db_url
# Convert Java JDBC format to SQLAlchemy format
if engine_url.startswith("jdbc:postgresql://"):
    engine_url = engine_url.replace("jdbc:postgresql://", f"postgresql+psycopg://{settings.db_username}:{settings.db_password}@", 1)
elif engine_url.startswith("postgresql://"):
    engine_url = engine_url.replace("postgresql://", "postgresql+psycopg://", 1)

engine = create_engine(engine_url, pool_size=5, max_overflow=10, pool_recycle=1200)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
