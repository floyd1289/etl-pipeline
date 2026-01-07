-- Create schemas
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS reporting;
CREATE SCHEMA IF NOT EXISTS pipeline;

-- Staging table: Raw data from CSV
CREATE TABLE IF NOT EXISTS staging.customer_churn (
    id SERIAL PRIMARY KEY,
    customer_id INTEGER,
    age INTEGER,
    gender VARCHAR(20),
    tenure INTEGER,
    monthly_charges FLOAT,
    contract_type VARCHAR(50),
    internet_service VARCHAR(50),
    total_charges FLOAT,
    tech_support VARCHAR(10),
    churn VARCHAR(10),
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processed_at TIMESTAMP NULL,
    batch_id VARCHAR(100) NULL
);

-- Reporting table: Transformed, anonymized data
CREATE TABLE IF NOT EXISTS reporting.customer_churn (
    id SERIAL PRIMARY KEY,
    customer_id_hash VARCHAR(64),
    age INTEGER,
    gender VARCHAR(20),
    tenure INTEGER,
    monthly_charges FLOAT,
    contract_type VARCHAR(50),
    internet_service VARCHAR(50),
    total_charges FLOAT,
    tech_support VARCHAR(10),
    churn VARCHAR(10),
    batch_id VARCHAR(100),
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Pipeline statistics table: For Grafana dashboard
CREATE TABLE IF NOT EXISTS pipeline.run_stats (
    id SERIAL PRIMARY KEY,
    run_id VARCHAR(100) NOT NULL,
    run_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status VARCHAR(20) NOT NULL,
    records_extracted INTEGER DEFAULT 0,
    records_loaded INTEGER DEFAULT 0,
    execution_duration_seconds FLOAT,
    error_message TEXT,
    CONSTRAINT status_check CHECK (status IN ('success', 'failed'))
);

-- Processed files tracking table: Prevent duplicate CSV loads
CREATE TABLE IF NOT EXISTS pipeline.processed_files (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) UNIQUE NOT NULL,
    file_hash VARCHAR(64),
    records_loaded INTEGER,
    loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_staging_processed_at ON staging.customer_churn(processed_at);
CREATE INDEX IF NOT EXISTS idx_staging_batch_id ON staging.customer_churn(batch_id);
CREATE INDEX IF NOT EXISTS idx_reporting_batch_id ON reporting.customer_churn(batch_id);
CREATE INDEX IF NOT EXISTS idx_run_stats_timestamp ON pipeline.run_stats(run_timestamp);
CREATE INDEX IF NOT EXISTS idx_run_stats_status ON pipeline.run_stats(status);
