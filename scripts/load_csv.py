"""
Load CSV file into the staging database.

Usage:
    python scripts/load_csv.py data/customer_churn_data.csv
    python scripts/load_csv.py data/customer_churn_data.csv --force  # Skip duplicate check
"""
import sys
import os
import hashlib
import pandas as pd

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.db import get_connection


def get_file_hash(filepath: str) -> str:
    """Calculate MD5 hash of a file."""
    hash_md5 = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def is_file_already_loaded(filename: str, file_hash: str) -> bool:
    """Check if a file has already been loaded."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM pipeline.processed_files WHERE filename = %s OR file_hash = %s",
                (filename, file_hash)
            )
            return cur.fetchone() is not None
    finally:
        conn.close()


def record_file_loaded(filename: str, file_hash: str, records_loaded: int):
    """Record that a file has been loaded."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO pipeline.processed_files (filename, file_hash, records_loaded)
                   VALUES (%s, %s, %s)
                   ON CONFLICT (filename) DO UPDATE SET
                   file_hash = EXCLUDED.file_hash,
                   records_loaded = EXCLUDED.records_loaded,
                   loaded_at = CURRENT_TIMESTAMP""",
                (filename, file_hash, records_loaded)
            )
            conn.commit()
    finally:
        conn.close()


def load_csv_to_staging(csv_path: str, force: bool = False) -> int:
    """
    Load a CSV file into the staging.customer_churn table.
    
    Args:
        csv_path: Path to the CSV file
        force: If True, skip duplicate check and load anyway
    
    Returns:
        Number of records inserted
    """
    filename = os.path.basename(csv_path)
    file_hash = get_file_hash(csv_path)
    
    # Check if file was already loaded
    if not force and is_file_already_loaded(filename, file_hash):
        print(f"File '{filename}' has already been loaded.")
        print("Use --force flag to load anyway.")
        return 0
    
    # Read CSV
    df = pd.read_csv(csv_path)
    
    # Rename columns to snake_case (match database schema)
    column_mapping = {
        'CustomerID': 'customer_id',
        'Age': 'age',
        'Gender': 'gender',
        'Tenure': 'tenure',
        'MonthlyCharges': 'monthly_charges',
        'ContractType': 'contract_type',
        'InternetService': 'internet_service',
        'TotalCharges': 'total_charges',
        'TechSupport': 'tech_support',
        'Churn': 'churn'
    }
    df = df.rename(columns=column_mapping)
    
    # Insert into staging table
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            insert_sql = """
                INSERT INTO staging.customer_churn 
                (customer_id, age, gender, tenure, monthly_charges, 
                 contract_type, internet_service, total_charges, tech_support, churn)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            records_inserted = 0
            for _, row in df.iterrows():
                cur.execute(insert_sql, (
                    row['customer_id'],
                    row['age'],
                    row['gender'],
                    row['tenure'],
                    row['monthly_charges'],
                    row['contract_type'],
                    row['internet_service'],
                    row['total_charges'],
                    row['tech_support'],
                    row['churn']
                ))
                records_inserted += 1
            
            conn.commit()
            
            # Record the file as loaded
            record_file_loaded(filename, file_hash, records_inserted)
            
            print(f"Successfully inserted {records_inserted} records into staging.customer_churn")
            return records_inserted
    finally:
        conn.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/load_csv.py <csv_file_path> [--force]")
        sys.exit(1)
    
    csv_path = sys.argv[1]
    force = "--force" in sys.argv
    
    if not os.path.exists(csv_path):
        print(f"Error: File not found: {csv_path}")
        sys.exit(1)
    
    load_csv_to_staging(csv_path, force)
