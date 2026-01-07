# ELT Pipeline

A simple, scalable ELT (Extract, Load, Transform) pipeline for processing CSV data with PII anonymization.

---

## Quick Start (3 Steps)

```bash
# 1. Start all containers
docker-compose up -d

# 2. Load CSV data to staging (one-time per file)
docker-compose exec elt-pipeline python scripts/load_csv.py data/customer_churn_data.csv

# 3. Run pipeline (or wait for hourly scheduler)
docker-compose exec elt-pipeline python scripts/pipeline.py
```

**View Dashboard:** http://localhost:3000 (admin/admin)

---

## How It Works

```
CSV File ──▶ load_csv.py ──▶ STAGING TABLE ──▶ pipeline.py ──▶ REPORTING TABLE
                                   │                              │
                                   │                              ▼
                                   │                         Grafana Dashboard
                                   │
                            (raw data with          (anonymized data,
                             original customer_id)   customer_id hashed)
```

**Scheduler:** Runs `pipeline.py` every hour automatically (configurable).

---

## What Each Component Does

| Component | Purpose |
|-----------|---------|
| `load_csv.py` | Loads CSV → staging table. Prevents duplicate files. |
| `pipeline.py` | Reads staging → transforms → loads to reporting. Runs hourly. |
| `transform.py` | Fills missing values + hashes customer_id (PII). |
| Staging table | Raw data. Tracks which records are processed (`processed_at`). |
| Reporting table | Clean, anonymized data for analytics. |
| Grafana | Dashboard showing pipeline runs, success/failure rate. |

---

## Duplicate Prevention

| Check | How |
|-------|-----|
| Same CSV file | Blocked via `processed_files` table (tracks filename + file hash) |
| Same staging record | Only processes `WHERE processed_at IS NULL`. Updates by specific IDs. |

---

## Pipeline Flow

```
1. LOAD CSV (Manual)
   ┌─────────────────────────────────────────────────────┐
   │ load_csv.py                                         │
   │                                                     │
   │  1. Calculate MD5 hash of file                      │
   │  2. Check processed_files table                     │
   │     - If found → BLOCKED ("already loaded")         │
   │     - If not found → Insert rows to staging         │
   │  3. Record file in processed_files table            │
   └─────────────────────────────────────────────────────┘

2. PIPELINE (Every Hour)
   ┌─────────────────────────────────────────────────────┐
   │ pipeline.py                                         │
   │                                                     │
   │  1. EXTRACT: SELECT WHERE processed_at IS NULL      │
   │     (saves list of IDs)                             │
   │                                                     │
   │  2. TRANSFORM:                                      │
   │     - Fill nulls (age→0, gender→'Unknown')          │
   │     - Hash customer_id → customer_id_hash           │
   │                                                     │
   │  3. LOAD: INSERT INTO reporting table               │
   │                                                     │
   │  4. MARK PROCESSED:                                 │
   │     UPDATE staging SET processed_at = NOW()         │
   │     WHERE id IN (saved IDs)                         │
   │                                                     │
   │  5. LOG: INSERT INTO pipeline.run_stats             │
   └─────────────────────────────────────────────────────┘
```

---

## Database Tables

| Table | Purpose |
|-------|---------|
| `staging.customer_churn` | Raw CSV data + tracking columns (`processed_at`, `batch_id`) |
| `reporting.customer_churn` | Transformed data with `customer_id_hash` (PII removed) |
| `pipeline.run_stats` | Pipeline execution logs (for Grafana) |
| `pipeline.processed_files` | Tracks loaded CSV files (prevents duplicates) |

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Database | PostgreSQL 15 |
| Transformation | Python + Pandas |
| Orchestration | Ofelia (configurable scheduler) |
| Reporting | Grafana |
| Containerization | Docker Compose |

---

## Prerequisites

- Docker and Docker Compose

---

## Project Structure

```
elt-pipeline/
├── docker-compose.yml              # All container definitions
├── Dockerfile                      # Python container build
├── requirements.txt                # Python dependencies
├── sql/
│   └── init.sql                    # Database schema
├── scripts/
│   ├── db.py                       # Database connection utilities
│   ├── load_csv.py                 # Load CSV to staging table
│   ├── transform.py                # Fill nulls + anonymize PII
│   └── pipeline.py                 # Main ELT orchestrator
├── config/grafana/provisioning/    # Auto-provision Grafana
├── data/
│   └── customer_churn_data.csv     # Sample data
└── README.md
```

---

## Schedule Configuration

Default: Every hour. To change, edit `docker-compose.yml`:

```yaml
labels:
  ofelia.job-exec.elt-run.schedule: "@every 1h"  # Change this
```

**Options:**
- `@every 1h` - Every hour
- `@every 30m` - Every 30 minutes
- `@every 15m` - Every 15 minutes
- `0 0 * * *` - Daily at midnight (cron syntax)

Then restart: `docker-compose up -d`

---

## Transformation Details

**Fill Missing Values:**
| Column Type | Default |
|-------------|---------|
| Numeric (age, tenure, charges) | `0` |
| Categorical (gender, contract) | `'Unknown'` |

**PII Anonymization:**
| Field | Action |
|-------|--------|
| `customer_id` | SHA-256 hash → `customer_id_hash` |

---

## Troubleshooting

```bash
# Check container status
docker-compose ps

# View logs
docker-compose logs -f

# Check pipeline stats
docker exec elt_postgres psql -U elt_user -d elt_db -c "SELECT * FROM pipeline.run_stats;"

# Check data counts
docker exec elt_postgres psql -U elt_user -d elt_db -c "SELECT COUNT(*) FROM staging.customer_churn;"
docker exec elt_postgres psql -U elt_user -d elt_db -c "SELECT COUNT(*) FROM reporting.customer_churn;"
```

---

## Cleanup

```bash
# Stop services
docker-compose down

# Stop and remove all data
docker-compose down -v
```

---

## Scaling to Production

| Current | Scale Path |
|---------|------------|
| Ofelia scheduler | Apache Airflow |
| Pandas | Polars / PySpark |
| Single PostgreSQL | Read replicas / Data warehouse |
| Docker Compose | Kubernetes |

---

## License

MIT
