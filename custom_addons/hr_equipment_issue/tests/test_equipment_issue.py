from datetime import timedelta

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged
from odoo.tools import mute_logger


@tagged('post_install', '-at_install')
class TestEquipmentIssue(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.today = fields.Date.context_today(cls.env['hr.equipment.issue'])
        cls.employee_a = cls.env['hr.employee'].create({'name': 'Employee A'})
        cls.employee_b = cls.env['hr.employee'].create({'name': 'Employee B'})
        cls.laptop = cls.env['maintenance.equipment'].create({
            'name': 'Test Laptop',
            'serial_no': 'TEST-SN-0001',
            'equipment_assign_to': 'employee',
        })

    def _issue(self, employee, days_ago=0):
        return self.env['hr.equipment.issue'].create({
            'equipment_id': self.laptop.id,
            'employee_id': employee.id,
            'date_issue': self.today - timedelta(days=days_ago),
        })

    def test_sequence_and_draft(self):
        issue = self._issue(self.employee_a)
        self.assertTrue(issue.name.startswith('ACT/'))
        self.assertEqual(issue.state, 'draft')
        self.assertEqual(issue.days_in_use, 0)

    def test_issue_assigns_equipment(self):
        issue = self._issue(self.employee_a, days_ago=10)
        issue.action_issue()
        self.assertEqual(issue.state, 'issued')
        self.assertEqual(self.laptop.employee_id, self.employee_a)
        self.assertEqual(self.laptop.assign_date, issue.date_issue)
        self.assertEqual(self.laptop.current_issue_id, issue)
        self.assertEqual(issue.days_in_use, 10)

    def test_return_unassigns_equipment(self):
        issue = self._issue(self.employee_a, days_ago=7)
        issue.action_issue()
        issue.action_return()
        self.assertEqual(issue.state, 'returned')
        self.assertEqual(issue.date_return, self.today)
        self.assertFalse(self.laptop.employee_id)
        self.assertFalse(self.laptop.current_issue_id)
        self.assertEqual(issue.days_in_use, 7)

    def test_cannot_issue_twice_at_once(self):
        self._issue(self.employee_a).action_issue()
        second = self._issue(self.employee_b)
        with self.assertRaises(ValidationError):
            second.action_issue()

    def test_db_index_blocks_double_issue(self):
        """Even bypassing the ORM constraint, the partial unique index holds."""
        self._issue(self.employee_a).action_issue()
        second = self._issue(self.employee_b)
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.env.cr.savepoint():
            self.env.cr.execute(
                "UPDATE hr_equipment_issue SET state = 'issued' WHERE id = %s", [second.id])

    def test_reissue_after_return(self):
        first = self._issue(self.employee_a, days_ago=30)
        first.action_issue()
        first.action_return()
        second = self._issue(self.employee_b)
        second.action_issue()
        self.assertEqual(self.laptop.employee_id, self.employee_b)
        self.assertEqual(self.laptop.issue_count, 2)

    def test_wrong_state_transitions(self):
        issue = self._issue(self.employee_a)
        with self.assertRaises(UserError):
            issue.action_return()
        issue.action_issue()
        with self.assertRaises(UserError):
            issue.action_issue()
        with self.assertRaises(UserError):
            issue.unlink()

    def test_return_date_not_before_issue(self):
        issue = self._issue(self.employee_a)
        with mute_logger('odoo.sql_db'), self.assertRaises(IntegrityError), self.env.cr.savepoint():
            issue.write({'date_return': issue.date_issue - timedelta(days=1)})
            issue.flush_recordset()

    def test_department_kept_from_issue_time(self):
        dep_old = self.env['hr.department'].create({'name': 'Old Dep'})
        dep_new = self.env['hr.department'].create({'name': 'New Dep'})
        self.employee_a.department_id = dep_old
        issue = self._issue(self.employee_a)
        self.employee_a.department_id = dep_new
        self.assertEqual(issue.department_id, dep_old)

    def test_report_renders(self):
        issue = self._issue(self.employee_a)
        issue.action_issue()
        html, _fmt = self.env['ir.actions.report']._render_qweb_html(
            'hr_equipment_issue.action_report_equipment_issue_act', issue.ids)
        html = html.decode()
        self.assertIn(issue.name, html)
        self.assertIn('Employee A', html)
        self.assertIn('TEST-SN-0001', html)
