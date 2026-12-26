from odoo import SUPERUSER_ID, api

from odoo.addons.mp_patient_bp_arms.report_patches import apply_report_patches


def migrate(cr, version):
    apply_report_patches(api.Environment(cr, SUPERUSER_ID, {}))
