# Migrations

Schema is currently managed via `Base.metadata.create_all()`, called from
`core.database.session.init_db()` on dashboard/worker startup — fine for a
single-environment deployment.

If you need real migrations (multiple environments, schema evolution
without data loss), wire up Alembic here:

```
pip install alembic
alembic init core/database/migrations
# point env.py's target_metadata at core.database.models.Base.metadata
```
