# Odoo 18 test task: equipment issuance

Module **[`custom_addons/hr_equipment_issue`](custom_addons/hr_equipment_issue/README.md)**: fixed assets
issued to employees, with issue history, Issue/Return buttons, a grouped kanban and the
"Equipment Issue Act" (Акт видачі ОЗ) report. It is built on the standard Maintenance
equipment and `hr_maintenance`.

Install it from **Apps** (search "Fixed Assets"). It pulls in Maintenance and Employees.
A database with demo data gets sample issues. After installing, open the **Fixed Assets**
(Основні засоби) app from the home screen. *Maintenance → Equipment Issues* opens the same history.

## Screenshots

Issue history kanban, grouped by employee. Each card shows the status, the days in use and the Issue / Return buttons:

![Issue history kanban](docs/screenshots/issues_kanban.png)

Issue form with the Return and Print Act buttons, the status bar and the days in use:

![Issue form](docs/screenshots/issue_form.png)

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

PDF printing needs [wkhtmltopdf](https://github.com/wkhtmltopdf/packaging/releases) 0.12.6
(the Docker image already has it). Without it Odoo shows the report as HTML.
The macOS build of wkhtmltopdf often draws blank text with Odoo's report fonts. Use Docker
(Linux) to print PDFs, or open the act as HTML:
`/report/html/hr_equipment_issue.report_equipment_issue_act/<issue id>`.

## Tests

```bash
python .odoo/odoo-bin -c odoo.conf -d test_db -i hr_equipment_issue \
    --test-enable --test-tags /hr_equipment_issue --stop-after-init
```
