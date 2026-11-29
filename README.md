# inscriptions

Gestion des inscriptions aux activités (et événements) de l'association

## Development

Requirements: [uv](https://docs.astral.sh/uv/) (Python 3.14 is installed by `uv` if needed).

```bash
make bootstrap  # create .env (with a generated SECRET_KEY), install dependencies, migrate the database and create an `admin@example.com` / `admin` superuser
make run
```

Run `make help` to list available commands (`make test`, `make lint`, …).

## Deployment (alwaysdata)

See the [alwaysdata documentation](https://help.alwaysdata.com/en/).

1. Create a PostgreSQL database (_Databases > PostgreSQL_).
2. Clone the repository over SSH and install dependencies in a virtualenv:

   ```bash
   uv sync --no-dev
   ```

3. Add a site (_Web > Sites_) with the **Python WSGI** type:
   - application path: `[repository]/src/config/wsgi.py`
   - working directory: `[repository]`
   - virtualenv directory: `[repository]/.venv`
   - Python version: 3.14
   - environment variables: `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`,
     `CSRF_TRUSTED_ORIGINS`, `STATIC_ROOT` (see `.env.example`)
4. Add a site with the **Static files** type on the `[domain]/static/` address,
   with `STATIC_ROOT` as root directory.
5. Apply migrations and collect static files, then restart the site:

   ```bash
   .venv/bin/python manage.py migrate
   .venv/bin/python manage.py collectstatic --noinput
   ```

Errors are logged in `~/admin/logs/uwsgi/[id].log`.
