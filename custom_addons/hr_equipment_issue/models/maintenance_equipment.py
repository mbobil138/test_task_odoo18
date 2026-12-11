from odoo import _, api, fields, models


class MaintenanceEquipment(models.Model):
    _inherit = 'maintenance.equipment'

    issue_ids = fields.One2many('hr.equipment.issue', 'equipment_id', string='Issue History')
    issue_count = fields.Integer(string='Issues', compute='_compute_issue_info')
    current_issue_id = fields.Many2one(
        'hr.equipment.issue', string='Current Issue', compute='_compute_issue_info')

    @api.depends('issue_ids.state')
    def _compute_issue_info(self):
        for equipment in self:
            equipment.issue_count = len(equipment.issue_ids)
            equipment.current_issue_id = equipment.issue_ids.filtered(
                lambda issue: issue.state == 'issued')[:1]

    def action_view_issues(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('hr_equipment_issue.action_hr_equipment_issue')
        action['domain'] = [('equipment_id', '=', self.id)]
        action['context'] = {'default_equipment_id': self.id, 'default_company_id': self.company_id.id}
        return action

    def action_new_issue(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Issue Equipment'),
            'res_model': 'hr.equipment.issue',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_equipment_id': self.id,
                'default_company_id': self.company_id.id,
                'dialog_size': 'medium',
            },
        }

    def action_return_current_issue(self):
        self.current_issue_id.action_return()
        return True
