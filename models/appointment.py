from odoo import fields, models


class HmsAppointment(models.Model):
    _inherit = 'hms.appointment'

    systolic_bp = fields.Integer(related='evaluation_id.systolic_bp', string='Systolic BP (Left Arm)')
    diastolic_bp = fields.Integer(related='evaluation_id.diastolic_bp', string='Diastolic BP (Left Arm)')
    systolic_bp_right = fields.Integer(related='evaluation_id.systolic_bp_right', string='Systolic BP (Right Arm)')
    diastolic_bp_right = fields.Integer(related='evaluation_id.diastolic_bp_right', string='Diastolic BP (Right Arm)')
    bp_summary = fields.Char(related='evaluation_id.bp_summary', string='Blood Pressure')
    rbs_reading = fields.Float(related='evaluation_id.rbs_reading', string='RBS', digits=(16, 1))
