import mysql.connector
from mysql.connector import pooling
import os
from dotenv import load_dotenv
from typing import Tuple, Any
import logging

load_dotenv()
logger = logging.getLogger(__name__)

# Create connection pool for efficiency
try:
    connection_pool = pooling.MySQLConnectionPool(
        pool_name="healthassist_pool",
        pool_size=5,
        pool_reset_session=True,
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
except Exception as e:
    logger.error(f"Failed to create connection pool: {str(e)}")
    connection_pool = None


def get_connection() -> Any:
    """Get a database connection from the pool"""
    if connection_pool:
        return connection_pool.get_connection()
    else:
        # Fallback if pool creation failed
        return mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME")
        )


def get_cursor() -> Tuple[Any, Any]:
    """Get a database connection and cursor with dictionary format"""
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    return conn, cursor