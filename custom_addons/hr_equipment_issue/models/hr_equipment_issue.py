from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import SQL


class HrEquipmentIssue(models.Model):
    """One issue of a piece of equipment (fixed asset) to an employee.

    The equipment itself is the standard ``maintenance.equipment``; this model
    keeps the history of who held it and when, and drives the standard
    employee assignment fields that ``hr_maintenance`` adds to the equipment.
    """
    _name = 'hr.equipment.issue'
    _description = 'Equipment Issue'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_issue desc, id desc'
    _check_company_auto = True

    name = fields.Char(
        string='Reference', required=True, readonly=True, copy=False, default=lambda self: _('New'))
    company_id = fields.Many2one(
        'res.company', string='Company', required=True, default=lambda self: self.env.company)
    equipment_id = fields.Many2one(
        'maintenance.equipment', string='Equipment', required=True, index=True,
        tracking=True, check_company=True)
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, index=True,
        tracking=True, check_company=True)
    # Stored at issue time so the history keeps the department the employee was in.
    department_id = fields.Many2one(
        'hr.department', string='Department', compute='_compute_department_id',
        store=True, readonly=False, precompute=True)
    category_id = fields.Many2one(
        related='equipment_id.category_id', string='Equipment Category', store=True)
    equipment_model = fields.Char(related='equipment_id.model', string='Model')
    serial_no = fields.Char(related='equipment_id.serial_no', string='Serial Number')
    user_id = fields.Many2one(
        'res.users', string='Issued By', default=lambda self: self.env.user, tracking=True)
    date_issue = fields.Date(
        string='Issue Date', required=True, default=fields.Date.context_today, tracking=True)
    date_return = fields.Date(string='Return Date', copy=False, tracking=True)
    days_in_use = fields.Integer(
        string='Days in Use', compute='_compute_days_in_use',
        help='Days from the issue date to the return date, or to today while the equipment is issued.')
    state = fields.Selection(
        [('draft', 'Draft'), ('issued', 'Issued'), ('returned', 'Returned')],
        string='Status', required=True, default='draft', copy=False, tracking=True,
        group_expand=True)
    note = fields.Html(string='Notes')

    _sql_constraints = [
        ('date_return_after_issue',
         'CHECK(date_return IS NULL OR date_return >= date_issue)',
         'The return date cannot be earlier than the issue date.'),
    ]

    def init(self):
        # Hard guarantee (also against concurrent transactions): a piece of
        # equipment can be in the "issued" state only once at a time.
        self.env.cr.execute(SQL(
            """CREATE UNIQUE INDEX IF NOT EXISTS hr_equipment_issue_one_active_per_equipment
               ON hr_equipment_issue (equipment_id) WHERE state = 'issued'"""
        ))

    @api.depends('employee_id')
    def _compute_department_id(self):
        for issue in self:
            issue.department_id = issue.employee_id.department_id

    @api.depends('date_issue', 'date_return', 'state')
    def _compute_days_in_use(self):
        today = fields.Date.context_today(self)
        for issue in self:
            if not issue.date_issue or issue.state == 'draft':
                issue.days_in_use = 0
                continue
            end = issue.date_return or today
            issue.days_in_use = max((end - issue.date_issue).days, 0)

    def _check_equipment_available(self):
        """Friendly check before issuing; the partial unique index is the hard guarantee."""
        # Write pending changes first, so a just-returned issue no longer counts as issued.
        self.env['hr.equipment.issue'].flush_model(['state', 'equipment_id'])
        for issue in self:
            other = self.search([
                ('equipment_id', '=', issue.equipment_id.id),
                ('state', '=', 'issued'),
                ('id', '!=', issue.id),
            ], limit=1)
            if other:
                raise ValidationError(_(
                    '%(equipment)s is already issued to %(employee)s (%(ref)s). '
                    'Return it before issuing it again.',
                    equipment=issue.equipment_id.display_name,
                    employee=other.employee_id.name,
                    ref=other.name,
                ))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('hr.equipment.issue') or _('New')
        return super().create(vals_list)

    @api.ondelete(at_uninstall=False)
    def _unlink_except_issued(self):
        if any(issue.state == 'issued' for issue in self):
            raise UserError(_('You cannot delete an issue while the equipment is still issued. Return it first.'))

    def action_issue(self):
        """Issue the equipment: assign it to the employee on the standard equipment record."""
        for issue in self:
            if issue.state != 'draft':
                raise UserError(_('Only draft issues can be issued (%s).', issue.name))
            issue._check_equipment_available()
            issue.state = 'issued'
            issue.flush_recordset(['state'])
            issue.equipment_id.write({
                'equipment_assign_to': 'employee',
                'employee_id': issue.employee_id.id,
                'assign_date': issue.date_issue,
            })
            issue.equipment_id.message_post(body=_(
                'Issued to %(employee)s (%(ref)s).', employee=issue.employee_id.name, ref=issue.name))
        return True

    def action_return(self):
        """Return the equipment to stock: clear the employee on the equipment record."""
        today = fields.Date.context_today(self)
        for issue in self:
            if issue.state != 'issued':
                raise UserError(_('Only issued equipment can be returned (%s).', issue.name))
            issue.write({
                'state': 'returned',
                'date_return': max(issue.date_return or today, issue.date_issue),
            })
            issue.flush_recordset(['state'])
            if issue.equipment_id.employee_id == issue.employee_id:
                issue.equipment_id.write({'employee_id': False, 'assign_date': False})
            issue.equipment_id.message_post(body=_(
                'Returned by %(employee)s (%(ref)s).', employee=issue.employee_id.name, ref=issue.name))
        return True

    def action_print_act(self):
        return self.env.ref('hr_equipment_issue.action_report_equipment_issue_act').report_action(self)
