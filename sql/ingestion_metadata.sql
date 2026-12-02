
-- =========================================================
-- ONLINE RETAIL DATA PLATFORM
-- INGESTION METADATA TABLES
-- =========================================================

-- 1. Track pipeline execution history
CREATE TABLE IF NOT EXISTS staging.pipeline_runs (
    run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pipeline_name TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'running',
    rows_extracted BIGINT NOT NULL DEFAULT 0,
    rows_loaded BIGINT NOT NULL DEFAULT 0,
    error_message TEXT
);


-- 2. Track incremental loading watermarks
CREATE TABLE IF NOT EXISTS staging.etl_watermarks (
    table_name TEXT PRIMARY KEY,
    last_successful_updated_at TIMESTAMPTZ,
    last_successful_run_at TIMESTAMPTZ
);


-- 3. Verify metadata tables
SELECT
    table_schema,
    table_name
FROM information_schema.tables
WHERE table_schema = 'staging'
  AND table_name IN (
      'pipeline_runs',
      'etl_watermarks'
  )
ORDER BY table_name;
