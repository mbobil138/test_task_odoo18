from odoo import api, fields, models


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    equipment_issue_ids = fields.One2many(
        'hr.equipment.issue', 'employee_id', string='Equipment Issues', groups='hr.group_hr_user')
    equipment_issue_count = fields.Integer(
        string='Equipment Issue Count', compute='_compute_equipment_issue_count', groups='hr.group_hr_user')

    @api.depends('equipment_issue_ids')
    def _compute_equipment_issue_count(self):
        for employee in self:
            employee.equipment_issue_count = len(employee.equipment_issue_ids)
