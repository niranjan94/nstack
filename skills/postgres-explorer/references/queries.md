# Catalog and diagnostic queries

Queries for when psql's meta-commands are not enough. All are read-only. Replace `app` and `app.orders` with the real schema and table. Statistics views report activity since the last stats reset, and what they show about other sessions depends on the role: without `pg_monitor` or `pg_read_all_stats`, other users' query text appears as `<insufficient privilege>`.

## Table of contents

- [Schema](#schema)
- [Data profiling](#data-profiling)
- [Activity and locks](#activity-and-locks)
- [Slow queries](#slow-queries)
- [Tables and indexes](#tables-and-indexes)
- [Query plans](#query-plans)

## Schema

Tables by size, with estimated row counts. `est_rows` comes from planner statistics; `-1` means the table has never been analyzed.

```sql
SELECT n.nspname AS schema, c.relname AS table_name,
       c.reltuples::bigint AS est_rows,
       pg_size_pretty(pg_total_relation_size(c.oid)) AS total_size
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind IN ('r', 'p')
  AND n.nspname NOT IN ('pg_catalog', 'information_schema')
  AND n.nspname !~ '^pg_toast'
ORDER BY pg_total_relation_size(c.oid) DESC
LIMIT 50;
```

Foreign keys in a schema. `pg_constraint` handles multi-column keys correctly; joins over `information_schema` duplicate rows for them.

```sql
SELECT conrelid::regclass AS from_table, conname,
       pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE contype = 'f' AND connamespace = 'app'::regnamespace
ORDER BY 1, 2;
```

Everything that references a table, useful before reasoning about deletes or orphans:

```sql
SELECT conrelid::regclass AS referencing_table, conname,
       pg_get_constraintdef(oid) AS definition
FROM pg_constraint
WHERE contype = 'f' AND confrelid = 'app.orders'::regclass;
```

Find columns by name across the database:

```sql
SELECT table_schema, table_name, column_name, data_type
FROM information_schema.columns
WHERE column_name ILIKE '%email%'
  AND table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY 1, 2;
```

## Data profiling

Planner statistics describe a column without scanning the table. `n_distinct` below zero is a fraction of the row count (`-1` means unique). `most_common_vals` contains real values, so treat it like sampled data.

```sql
SELECT attname, null_frac, n_distinct,
       left(most_common_vals::text, 200) AS most_common_vals
FROM pg_stats
WHERE schemaname = 'app' AND tablename = 'orders';
```

For an exact profile of one column, aggregate instead of pulling rows:

```sql
SELECT count(*) AS total_rows, count(user_id) AS non_null,
       count(DISTINCT user_id) AS distinct_values,
       min(user_id), max(user_id)
FROM app.orders;
```

## Activity and locks

What is running now, longest first:

```sql
SELECT pid, usename, application_name, state, wait_event_type, wait_event,
       now() - xact_start AS xact_age, now() - query_start AS query_age,
       left(query, 200) AS query
FROM pg_stat_activity
WHERE state <> 'idle' AND pid <> pg_backend_pid()
ORDER BY xact_start NULLS LAST
LIMIT 20;
```

Sessions in `idle in transaction` with a large `xact_age` hold locks and block vacuum; they are a common root cause.

Who is blocking whom:

```sql
SELECT blocked.pid AS blocked_pid, left(blocked.query, 120) AS blocked_query,
       blocking.pid AS blocking_pid, blocking.state AS blocking_state,
       left(blocking.query, 120) AS blocking_query,
       now() - blocking.xact_start AS blocking_xact_age
FROM pg_stat_activity blocked
JOIN LATERAL unnest(pg_blocking_pids(blocked.pid)) AS b(pid) ON true
JOIN pg_stat_activity blocking ON blocking.pid = b.pid;
```

Report the blocking PID to the user. Cancelling or terminating a backend is a side effect and is theirs to do.

Connections by state:

```sql
SELECT state, count(*) FROM pg_stat_activity GROUP BY 1 ORDER BY 2 DESC;
```

## Slow queries

`pg_stat_statements` is the best source when it is installed. Check first:

```sql
SELECT extversion FROM pg_extension WHERE extname = 'pg_stat_statements';
```

Top statements by total time. On PostgreSQL 12 and earlier the columns are `total_time` and `mean_time`.

```sql
SELECT calls, round(total_exec_time::numeric) AS total_ms,
       round(mean_exec_time::numeric, 2) AS mean_ms, rows,
       left(query, 200) AS query
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 15;
```

Order by `mean_exec_time` to find individually slow statements, or by `calls` to find chatty ones such as N+1 patterns.

## Tables and indexes

Tables read mostly by sequential scan. A large table with a high `seq_tup_read` and few index scans usually lacks an index for a common filter.

```sql
SELECT schemaname, relname, seq_scan, seq_tup_read, idx_scan, n_live_tup
FROM pg_stat_user_tables
ORDER BY seq_tup_read DESC
LIMIT 15;
```

Indexes that have never been scanned, largest first. Unique indexes are excluded because they enforce constraints whether or not they are scanned. On a replica or after a recent stats reset, zero scans proves little.

```sql
SELECT s.schemaname, s.relname AS table_name, s.indexrelname AS index_name,
       pg_size_pretty(pg_relation_size(s.indexrelid)) AS index_size
FROM pg_stat_user_indexes s
JOIN pg_index i ON i.indexrelid = s.indexrelid
WHERE s.idx_scan = 0 AND NOT i.indisunique
ORDER BY pg_relation_size(s.indexrelid) DESC
LIMIT 20;
```

Dead tuples and vacuum history:

```sql
SELECT schemaname, relname, n_live_tup, n_dead_tup,
       last_autovacuum, last_autoanalyze
FROM pg_stat_user_tables
ORDER BY n_dead_tup DESC
LIMIT 15;
```

## Query plans

Start with a plain `EXPLAIN`, which only plans. `EXPLAIN (ANALYZE, BUFFERS)` runs the query for real, so use it on `SELECT` statements only and expect it to cost as much as the query itself.

```sql
EXPLAIN SELECT * FROM app.orders WHERE user_id = 42;
```

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT * FROM app.orders WHERE user_id = 42;
```

What to look for: a `Seq Scan` with a selective filter on a large table, estimated row counts far from actual ones (stale statistics), sorts or hashes that spill to disk, and nested loops with a high loop count.

To see the plan for a write, use plain `EXPLAIN` on it. It plans without executing.
