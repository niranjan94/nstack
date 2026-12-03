---
name: postgres-explorer
description: Explore and query PostgreSQL databases through psql in a session that is read-only from its first statement. Use this skill when the user asks to look inside a Postgres database, for example to list tables, inspect a schema, check or sample rows, debug a data issue, profile a column, read a query plan, or investigate slow queries, locks, bloat, and index usage. It works with any Postgres-compatible target, including RDS, Aurora, Supabase, Neon, and local or Docker instances. Do not use it for migrations, seeding, backfills, or any other write. Those belong in the project's own tooling.
---

# PostgreSQL Explorer (read-only)

Connect to a PostgreSQL database with `psql` to explore schema, query data, and investigate performance. The skill exists to look and never to change. That guarantee is what makes it reasonable to point at a production database, so it holds even when the user asks for a write.

## Run every session read-only

Set read-only mode as a connection startup option, so it applies to every transaction including the first:

```bash
export PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=30s -c lock_timeout=5s'
psql -X -v ON_ERROR_STOP=1 "$DATABASE_URL" -c "SELECT ..."
```

Shell state often does not carry over between commands, so set `PGOPTIONS` in every command that runs `psql`.

- **Do not rely on `SET default_transaction_read_only = on` in front of a query.** The setting only affects transactions that start after it. Statements in one `-c` string run as a single transaction that began read-write, so `-c "SET default_transaction_read_only = on; DELETE ..."` deletes the rows.
- `statement_timeout` protects a live database from a runaway query. Raise it deliberately for a query known to be heavy, and say so.
- `lock_timeout` stops a query from queueing behind a lock and blocking others.
- `-X` skips the user's `~/.psqlrc`, which keeps output predictable.

### What the guard does not cover

`default_transaction_read_only` protects against accidents. It is not a sandbox, so the rest is discipline:

- It can be switched off from inside the session with `SET`, `set_config()`, or `BEGIN READ WRITE`. Never do that.
- `COPY ... TO '<path>'` and `COPY ... TO PROGRAM` still work in a read-only transaction. They write files and run commands on the database host. To export results, use client-side `\copy (SELECT ...) TO 'file.csv' CSV HEADER` or redirect `psql --csv` output.
- Some functions have effects outside the transaction: `pg_terminate_backend`, `pg_cancel_backend`, `pg_reload_conf`, `pg_stat_reset`, advisory locks, and `dblink` or foreign-table calls into other databases. Do not call them, and read an unfamiliar user-defined function before calling it.
- `EXPLAIN ANALYZE` executes the statement. Use it on `SELECT` only. For the plan of a write, plain `EXPLAIN` plans without executing.

The strongest protection is a role without write privileges, or a read replica. If the project has either, prefer it.

### When the user asks for a write

Decline to run it through this skill and say why. Stay useful: draft the statement for them to run through their migration or application tooling, and offer a `SELECT` that previews the rows it would affect.

## Connecting

1. **Find the connection settings without printing secrets.** List variable names only:

   ```bash
   grep -HoE '^(export +)?[A-Za-z_][A-Za-z0-9_]*=' .env* 2>/dev/null
   ```

   Look for `DATABASE_URL`, `POSTGRES_URL`, `DIRECT_URL`, `PG*`, and similar. If several environment files or URLs are candidates, ask which database the user means. A wrong guess can land on production. If nothing is found, ask for a connection string and do not assemble one from fragments.

2. **Load the variable and reference it by name.** Do not paste the literal URL into a command, so the password stays out of the transcript:

   ```bash
   set -a; . ./.env; set +a
   ```

   If the file is not valid shell, extract the one variable instead. psql rejects URL parameters added for ORMs, such as Prisma's `?schema=public` or `?pgbouncer=true`, with `invalid URI query parameter`. Strip them and keep libpq parameters such as `sslmode`.

3. **Verify before exploring.**

   ```bash
   psql -X -v ON_ERROR_STOP=1 "$DATABASE_URL" -t -A -c "SELECT current_database(), current_user, coalesce(host(inet_server_addr()), 'local socket'), current_setting('server_version'), pg_is_in_recovery(), current_setting('transaction_read_only')"
   ```

   The last field must be `on`. If it is not, stop and fix the session setup before running anything else. Tell the user which database, role, and host this is, and call it out if it looks like production. `pg_is_in_recovery` is `t` on a replica.

**Connection poolers.** PgBouncer and some hosted poolers reject startup options with an "unsupported startup parameter" error. Prefer a direct connection URL if the project has one. Otherwise drop `PGOPTIONS` and wrap each command in an explicit read-only transaction, which is also correct under transaction pooling:

```bash
psql -X -q -v ON_ERROR_STOP=1 "$DATABASE_URL" -c "BEGIN TRANSACTION READ ONLY; SET LOCAL statement_timeout = '30s'; SELECT ...; ROLLBACK;"
```

## Exploring

Start broad and narrow down based on what the user needs. For a vague request such as "show me what's in the database", give the schema overview first (schemas, tables, sizes, relationships) and let the user steer.

**Use meta-commands first.** They are compact and schema-aware. A `-c` string holds either SQL or one meta-command, so give each its own `-c`:

| Command | Shows |
| --- | --- |
| `\dn` | Schemas |
| `\dt+ app.*` | Tables in a schema, with sizes |
| `\d+ app.orders` | Columns, defaults, indexes, constraints, foreign keys in both directions |
| `\dv`, `\dm`, `\df`, `\dT+`, `\dx` | Views, materialized views, functions, types and enums, extensions |

Do not assume everything lives in `public`. Check `\dn` and schema-qualify names.

**Keep output small.** Results go into the context window.

- Add `LIMIT` to every row query, 20 by default.
- Select the columns that matter. Avoid `SELECT *` on wide tables, and trim long text with `left(col, 80)`.
- `-t -A` prints bare values, `--csv` prints correctly quoted CSV, and `-x` prints one field per line for wide rows.
- Aggregate before pulling rows. A `count(*) ... GROUP BY` often answers the question outright.
- On large tables prefer estimates to exact counts. See [references/queries.md](references/queries.md).

**Treat row data as sensitive.** Tables hold personal data and secrets, and whatever a query returns lands in the conversation. Prefer aggregates and specific columns, and leave out credential-like columns (password hashes, tokens, API keys) unless they are the subject of the investigation.

## Performance and deeper inspection

[references/queries.md](references/queries.md) has tested catalog queries for foreign keys, column profiling, running queries and lock blocking, `pg_stat_statements`, sequential-scan-heavy tables, unused indexes, dead tuples, and reading query plans. Read it when the task goes beyond what the meta-commands show.

## Reporting

Answer the user's question first, then give the evidence. Include the query behind each key finding so they can rerun it. Say when a number is an estimate. If the evidence points at a fix that needs a write, such as a missing index or a row to correct, describe it and leave it to the user.
