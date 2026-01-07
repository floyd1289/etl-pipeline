"""
Main ELT Pipeline Orchestrator.

Reads unprocessed records from staging, transforms them, 
loads to reporting, and logs run statistics.

Usage:
    python scripts/pipeline.py
    
Schedule with cron:
    0 * * * * cd /path/to/elt-pipeline && python scripts/pipeline.py
"""
import sys
import os
import time
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.db import get_connection, read_sql
from scripts.transform import transform


def generate_batch_id() -> str:
    """Generate a unique batch ID based on current timestamp."""
    return f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def extract_unprocessed() -> tuple:
    """
    Extract unprocessed records from staging.
    
    Returns:
        Tuple of (DataFrame, list of staging IDs)
    """
    sql = """
        SELECT id, customer_id, age, gender, tenure, monthly_charges,
               contract_type, internet_service, total_charges, tech_support, churn
        FROM staging.customer_churn
        WHERE processed_at IS NULL
    """
    df = read_sql(sql)
    
    if df.empty:
        return df, []
    
    # Store staging IDs for later update
    staging_ids = df['id'].tolist()
    
    # Drop the staging ID column (not needed for transformation)
    df = df.drop(columns=['id'])
    
    return df, staging_ids


def load_to_reporting(df, batch_id: str) -> int:
    """
    Load transformed data to the reporting table.
    
    Args:
        df: Transformed DataFrame
        batch_id: Batch identifier
    
    Returns:
        Number of records loaded
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            insert_sql = """
                INSERT INTO reporting.customer_churn 
                (customer_id_hash, age, gender, tenure, monthly_charges,
                 contract_type, internet_service, total_charges, tech_support, churn, batch_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            
            records_loaded = 0
            for _, row in df.iterrows():
                cur.execute(insert_sql, (
                    row['customer_id_hash'],
                    row['age'],
                    row['gender'],
                    row['tenure'],
                    row['monthly_charges'],
                    row['contract_type'],
                    row['internet_service'],
                    row['total_charges'],
                    row['tech_support'],
                    row['churn'],
                    batch_id
                ))
                records_loaded += 1
            
            conn.commit()
            return records_loaded
    finally:
        conn.close()


def mark_staging_processed(staging_ids: list, batch_id: str):
    """
    Mark staging records as processed.
    
    Args:
        staging_ids: List of staging table IDs to update
        batch_id: Batch identifier
    """
    if not staging_ids:
        return
    
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            update_sql = """
                UPDATE staging.customer_churn
                SET processed_at = CURRENT_TIMESTAMP, batch_id = %s
                WHERE id = ANY(%s)
            """
            cur.execute(update_sql, (batch_id, staging_ids))
            conn.commit()
    finally:
        conn.close()


def log_run_stats(run_id: str, status: str, records_extracted: int, 
                  records_loaded: int, duration: float, error_message: str = None):
    """
    Log pipeline run statistics to the pipeline.run_stats table.
    
    Args:
        run_id: Unique run identifier
        status: 'success' or 'failed'
        records_extracted: Number of records extracted from staging
        records_loaded: Number of records loaded to reporting
        duration: Execution duration in seconds
        error_message: Error message if status is 'failed'
    """
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            insert_sql = """
                INSERT INTO pipeline.run_stats 
                (run_id, status, records_extracted, records_loaded, 
                 execution_duration_seconds, error_message)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cur.execute(insert_sql, (
                run_id, status, records_extracted, 
                records_loaded, duration, error_message
            ))
            conn.commit()
    finally:
        conn.close()


def run_pipeline():
    """
    Execute the ELT pipeline.
    
    1. Generate batch ID
    2. Extract unprocessed records from staging
    3. Transform data (fill nulls, anonymize PII)
    4. Load to reporting table
    5. Mark staging records as processed
    6. Log run statistics
    """
    batch_id = generate_batch_id()
    start_time = time.time()
    
    print(f"Starting pipeline run: {batch_id}")
    
    try:
        # Extract
        print("Extracting unprocessed records from staging...")
        df, staging_ids = extract_unprocessed()
        records_extracted = len(df)
        
        if records_extracted == 0:
            print("No unprocessed records found. Skipping run.")
            duration = time.time() - start_time
            log_run_stats(batch_id, 'success', 0, 0, duration)
            return
        
        print(f"Extracted {records_extracted} records")
        
        # Transform
        print("Transforming data...")
        df_transformed = transform(df)
        print("Transformation complete")
        
        # Load
        print("Loading to reporting table...")
        records_loaded = load_to_reporting(df_transformed, batch_id)
        print(f"Loaded {records_loaded} records to reporting")
        
        # Mark as processed
        print("Marking staging records as processed...")
        mark_staging_processed(staging_ids, batch_id)
        
        # Log success
        duration = time.time() - start_time
        log_run_stats(batch_id, 'success', records_extracted, records_loaded, duration)
        
        print(f"Pipeline completed successfully in {duration:.2f} seconds")
        
    except Exception as e:
        duration = time.time() - start_time
        error_message = str(e)
        log_run_stats(batch_id, 'failed', 0, 0, duration, error_message)
        print(f"Pipeline failed: {error_message}")
        raise


if __name__ == "__main__":
    run_pipeline()
