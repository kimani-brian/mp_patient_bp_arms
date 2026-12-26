from odoo import SUPERUSER_ID, api

# Report patches used to be XML templates (report/report_templates.xml). They are now created one by
# one from Python (report_patches.py) so one missing line cannot stop the install. Remove the old
# views first: they replace the same cells, so the new patches could not find their targets.
OLD_VIEWS = (
    'report_acs_evaluation_document_bp_arms',
    'report_medical_advice_document_mediearth_bp_arms',
    'acs_report_patient_history_template_bp_arms',
    'report_appointment_evaluation_document_bp_arms',
    'report_evaluation_chart_document_bp_arms',
    'report_acs_evaluation_document_mediearth_bp_arms',
    'report_outpatient_evaluation_document_bp_arms',
)


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    for name in OLD_VIEWS:
        view = env.ref('mp_patient_bp_arms.%s' % name, raise_if_not_found=False)
        if view:
            view.unlink()
