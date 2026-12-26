from odoo import api, fields, models

RBS_DEFAULT_UNIT = 'mmol/L'


def bp_summary(left_sys, left_dia, right_sys, right_dia):
    """'120/80 (Left Arm), 118/76 (Right Arm)'; an arm with no reading is left out."""
    parts = []
    for sys_bp, dia_bp, arm in ((left_sys, left_dia, 'Left Arm'), (right_sys, right_dia, 'Right Arm')):
        if sys_bp or dia_bp:
            parts.append('%s/%s (%s)' % (sys_bp or '-', dia_bp or '-', arm))
    return ', '.join(parts)


class PatientEvaluation(models.Model):
    _inherit = 'acs.patient.evaluation'

    systolic_bp = fields.Integer(string='Systolic BP (Left Arm)')
    diastolic_bp = fields.Integer(string='Diastolic BP (Left Arm)')
    systolic_bp_right = fields.Integer(string='Systolic BP (Right Arm)')
    diastolic_bp_right = fields.Integer(string='Diastolic BP (Right Arm)')
    bp_summary = fields.Char(string='Blood Pressure', compute='_compute_bp_summary')
    # The base `rbs` is an Integer, which cannot hold mmol/L readings (e.g. 5.6). Changing
    # its type here would be rounded back whenever acs_hms is upgraded, so RBS is recorded
    # in this separate decimal field and `rbs` is left untouched.
    rbs_reading = fields.Float(
        string='RBS', digits=(16, 1),
        help='Random blood sugar measures blood glucose regardless of when you last ate.')

    @api.model
    def acs_get_uom_defaults(self):
        defaults = super().acs_get_uom_defaults()
        if not self.env['ir.config_parameter'].sudo().get_param('acs_hms.acs_patient_rbs_uom'):
            defaults['acs_rbs_name'] = RBS_DEFAULT_UNIT
        return defaults

    @api.depends('systolic_bp', 'diastolic_bp', 'systolic_bp_right', 'diastolic_bp_right')
    def _compute_bp_summary(self):
        for rec in self:
            rec.bp_summary = bp_summary(
                rec.systolic_bp, rec.diastolic_bp, rec.systolic_bp_right, rec.diastolic_bp_right)

    def get_timeline_snippets(self):
        snippets = super().get_timeline_snippets()
        snippets = [s for s in snippets if s[0] != 'fa-tint']
        if self.bp_summary:
            snippets.insert(0, ('fa-tint', '%s mmHg' % self.bp_summary))
        if self.rbs_reading:
            rbs = 'RBS %.1f' % self.rbs_reading
            for i, (icon, text) in enumerate(snippets):
                if icon == 'fa-heartbeat':
                    snippets[i] = (icon, '  ·  '.join([text, rbs]))
                    break
            else:
                snippets.append(('fa-heartbeat', rbs))
        return snippets
