# Equipment Issuance (`hr_equipment_issue`)

Tracks fixed assets (laptops, tools, devices) issued to employees: who holds what, since when,
and the full history of issues and returns.

## Built on standard Odoo

The task asks to reuse standard functionality as much as possible, so the module does not
add its own asset or employee models:

| Need | Standard part used |
|---|---|
| Fixed asset card (name, category, model, serial no., cost, vendor) | `maintenance.equipment` (Maintenance app) |
| Link of equipment to an employee | `hr_maintenance`: `employee_id`, `assign_date` on the equipment |
| Employees, departments | `hr` |
| Act numbering | `ir.sequence` (`ACT/2026/0001`) |
| Change log, notes, activities | `mail.thread`, `mail.activity.mixin` (chatter) |
| Act of issue | QWeb PDF report with the company's standard layout |
| Grouping | standard kanban/list grouping and search "Group By" |

The only new model is **`hr.equipment.issue`**, one issue of one piece of equipment to one
employee.

## Features

- **Issue record**: equipment, employee, department (kept as it was at issue time), issue and return dates,
  and **Days in Use**, counted from the issue date to the return date (or to today while the equipment is still issued).
- **Issue history** of every piece of equipment and every employee (smart buttons on both forms).
- **One holder at a time**: the same equipment cannot be issued again until it is returned.
  It is checked in Python, with a clear message, and enforced by a partial unique index in PostgreSQL
  (`UNIQUE (equipment_id) WHERE state = 'issued'`), so two people saving at the same moment can't both issue it.
- **Issue / Return buttons** on the issue form, the kanban cards and the equipment form.
  - *Issue* assigns the equipment to the employee (standard `employee_id` / `assign_date`).
  - *Return* sets the return date and clears the employee, putting the equipment back in stock.
  
  While an issue is open, the assignment fields on the equipment are read-only, so the history stays consistent.
- **Kanban of the issue history**, grouped by employee by default. You can also group by
  equipment, equipment category, department, status or issue date.
- **"Equipment Issue Act" report** (Акт видачі ОЗ): one act per issue, so it covers one employee and one asset.
  It includes the act number and date, the employee's position and department, the asset's details, notes and signature lines.
  Print it from the *Print Act* button or the *Print* menu.
- **Ukrainian translation** (`i18n/uk.po`).
- **Access**: all users can read; *Maintenance / Equipment Manager* can create, issue and return.
  Includes a multi-company record rule.

## Menu

Its own app on the home screen: **Fixed Assets** (Основні засоби), with *Issues*, *Assets*
(the standard equipment list) and *Configuration → Asset Categories*.
The same history is also under *Maintenance → Equipment Issues*, and the *Issues* smart buttons
on the equipment and employee forms open it too.

## Tests

`tests/test_equipment_issue.py` covers issue/return, the days count, the double-issue
check (ORM and database index), state transitions, the department snapshot and report rendering.
