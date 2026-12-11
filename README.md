# Odoo 18 test task

Custom Odoo 18 modules live in `addons/`.

## Run with Docker

```bash
docker compose up -d
```

Open http://localhost:8069, create a database, then install the module from **Apps**
(enable developer mode and click *Update Apps List* first).

Upgrade a module after code changes:

```bash
docker compose exec odoo odoo -d <db> -u <module> --stop-after-init
docker compose restart odoo
```

## Run locally (no Docker)

Needs Python 3.12 and PostgreSQL.

```bash
git clone --depth 1 --branch 18.0 https://github.com/odoo/odoo.git .odoo
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -r .odoo/requirements.txt
# macOS: if psycopg2 can't load libpq, use the binary wheel instead:
#   uv pip uninstall psycopg2 && uv pip install psycopg2-binary
cp odoo.conf.example odoo.conf   # set db_user / db_password
python .odoo/odoo-bin -c odoo.conf --dev=reload,xml
```

## Tests

```bash
python .odoo/odoo-bin -c odoo.conf -d test_db -i <module> --test-enable --stop-after-init
```
# test_task_odoo18
