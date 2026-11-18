from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os

# The SQLAlchemy Database URL format: postgresql://user:password@host:port/database_name
# Construct the URL securely using f-strings and os.getenv()
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

SQLALCHEMY_DATABASE_URL = f"postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
# 1. The Engine is the factory that manages connections to PostgreSQL
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# 2. SessionLocal is a temporary workspace for a single API request
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 3. Base is the parent class we will use to define our database tables in Python
Base = declarative_base()

# 4. Dependency Injection function (Replaces your old get_db_connection)
def get_db():
    db = SessionLocal()
    try:
        yield db  # Hand the workspace to FastAPI
    finally:
        db.close() # Clean up when finished