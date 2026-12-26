from odoo import fields, models


class HmsPatient(models.Model):
    _inherit = 'hms.patient'

    systolic_bp = fields.Integer(related='last_evaluation_id.systolic_bp', string='Systolic BP (Left Arm)')
    diastolic_bp = fields.Integer(related='last_evaluation_id.diastolic_bp', string='Diastolic BP (Left Arm)')
    systolic_bp_right = fields.Integer(related='last_evaluation_id.systolic_bp_right', string='Systolic BP (Right Arm)')
    diastolic_bp_right = fields.Integer(related='last_evaluation_id.diastolic_bp_right', string='Diastolic BP (Right Arm)')
    bp_summary = fields.Char(related='last_evaluation_id.bp_summary', string='Blood Pressure')
    rbs_reading = fields.Float(related='last_evaluation_id.rbs_reading', string='RBS', digits=(16, 1))
