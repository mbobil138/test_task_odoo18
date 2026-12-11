{
    'name': 'Fixed Assets: Equipment Issuance',
    'version': '18.0.1.0.0',
    'category': 'Human Resources/Employees',
    'summary': 'Issue fixed assets (equipment) to employees and track the issue history',
    'depends': ['hr_maintenance'],
    'data': [
        'security/ir.model.access.csv',
        'security/security.xml',
        'data/ir_sequence_data.xml',
        'report/equipment_issue_report.xml',
        'report/equipment_issue_templates.xml',
        'views/hr_equipment_issue_views.xml',
        'views/maintenance_equipment_views.xml',
        'views/hr_employee_views.xml',
    ],
    'demo': [
        'data/hr_equipment_issue_demo.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
