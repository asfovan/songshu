# SQLite WAL Audit — Phase Z5

Date: 2026-05-17

## Scope

Command used:

```bash
rg -n "apply_wal_with_fallback|sqlite3\\.connect|connect\\(" \
  hermes_state.py zhenguo_cli/kanban_db.py gateway/platforms/api_server.py \
  plugins/memory/retaindb/__init__.py plugins/memory/holographic/store.py \
  zhenguo_cli/backup.py zhenguo_cli/doctor.py -g '*.py'
```

## Findings

| Path | Use | WAL status |
|---|---|---|
| `hermes_state.py` | `state.db` session store | Uses `apply_wal_with_fallback(..., db_label="state.db")`. |
| `zhenguo_cli/kanban_db.py` | `kanban.db` boards | Uses `apply_wal_with_fallback(..., db_label="kanban.db (...)")`. |
| `gateway/platforms/api_server.py` | `response_store.db` Responses API state | Uses `apply_wal_with_fallback(..., db_label="response_store.db")`. |
| `plugins/memory/holographic/store.py` | `memory_store.db` | Uses `apply_wal_with_fallback(..., db_label="memory_store.db (holographic)")`. |
| `plugins/memory/retaindb/__init__.py` | durable write-behind queue | Updated in Z5 to use `apply_wal_with_fallback(..., db_label="retaindb-write-queue.db")`. |
| `zhenguo_cli/backup.py` | SQLite backup API | No WAL change needed; it opens source read-only and copies to a backup destination. |
| `zhenguo_cli/doctor.py` | diagnostics/checkpoint | No WAL change needed; one connection is read-only inspection, the other explicitly checkpoints an existing WAL. |

## Result

All persistent, write-heavy SQLite connection points found by the audit now use the shared WAL helper with DELETE fallback for WAL-incompatible filesystems. Read-only and maintenance-only connections were left unchanged.

No standalone concurrency microbenchmark was run in this pass; coverage is by shared helper tests plus targeted compile/pytest validation.
