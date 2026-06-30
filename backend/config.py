import psycopg2
from psycopg2.extras import RealDictCursor
from passlib.context import CryptContext
from fastapi import HTTPException

SECRET_KEY = "SUPER_SECRET_TRADING_KEY_KEEP_IT_SAFE"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 120

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_db_connection():
    try:
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="trading_db",
            user="postgres",
            password="12345678",
            cursor_factory=RealDictCursor
        )
        return conn
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database connection failed: {str(e)}")