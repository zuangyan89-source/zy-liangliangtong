# Database migrations

Run from the `backend/` directory:

```bash
pip install -r requirements.txt
alembic upgrade head
```

Set `DATABASE_URL` before running migrations. For local development the default is SQLite; deployments should provide a managed PostgreSQL URL through the hosting platform's secret/environment settings.

To create a new migration after changing SQLAlchemy models:

```bash
alembic revision --autogenerate -m "describe schema change"
```

Review generated migrations before applying them. Never commit production database credentials.
