"""
Database connection utilities for the ELT pipeline.
"""
import os
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def get_connection():
    """
    Create and return a database connection.
    """
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        port=os.getenv('DB_PORT', '5432'),
        database=os.getenv('DB_NAME', 'elt_db'),
        user=os.getenv('DB_USER', 'elt_user'),
        password=os.getenv('DB_PASSWORD', 'elt_password')
    )


def execute_query(sql: str, params: tuple = None, fetch: bool = False):
    """
    Execute a SQL query.
    
    Args:
        sql: SQL query string
        params: Query parameters (optional)
        fetch: If True, return fetched results
    
    Returns:
        Query results if fetch=True, else None
    """
    conn = get_connection()
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(sql, params)
            if fetch:
                result = cur.fetchall()
            else:
                result = None
            conn.commit()
            return result
    finally:
        conn.close()


def read_sql(sql: str, params: tuple = None) -> pd.DataFrame:
    """
    Execute a SQL query and return results as a pandas DataFrame.
    
    Args:
        sql: SQL query string
        params: Query parameters (optional)
    
    Returns:
        pandas DataFrame with query results
    """
    conn = get_connection()
    try:
        df = pd.read_sql(sql, conn, params=params)
        return df
    finally:
        conn.close()


def insert_dataframe(df: pd.DataFrame, table: str, schema: str = 'public'):
    """
    Insert a pandas DataFrame into a database table.
    
    Args:
        df: pandas DataFrame to insert
        table: Target table name
        schema: Target schema name
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Get column names from DataFrame
            columns = list(df.columns)
            columns_str = ', '.join(columns)
            placeholders = ', '.join(['%s'] * len(columns))
            
            insert_sql = f"INSERT INTO {schema}.{table} ({columns_str}) VALUES ({placeholders})"
            
            # Insert each row
            for _, row in df.iterrows():
                cur.execute(insert_sql, tuple(row))
            
            conn.commit()
    finally:
        conn.close()
