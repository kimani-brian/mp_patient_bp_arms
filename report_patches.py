import logging
from xml.sax.saxutils import quoteattr

_logger = logging.getLogger(__name__)

MODULE = 'mp_patient_bp_arms'

APP = 'mp_hms_appointment_enhancements'
DOCS = 'mp_hms_documents_enhancements'
EVAL = 'mp_hms_patient_evaluation_enhancements'

TD_CELL = 'padding:0 1px;border:1px solid #d9d9d9;line-height:1;'
TD_PAD = 'padding: 1px 2px; border: 1px solid #d9d9d9;'

# (key, parent template, xpath of the cell to replace, replacement)
# Each cell is replaced as a whole so no stray "/" is left behind. Every patch is applied on its own
# and skipped when its parent template or target is not in this database: other modules (for example
# mp_hms_patient_evaluation_enhancements) rewrite these reports, and one missing line must never stop
# the module from installing.
REPORT_PATCHES = [
    ('bp_acs_evaluation', 'acs_hms.report_acs_evaluation_document',
     "//li[span[@t-field='doc.systolic_bp']]",
     '<li>BP: <span t-field="doc.bp_summary"/></li>'),
    ('bp_medical_advice', f'{APP}.report_medical_advice_document_mediearth',
     "//div[span[@t-field='doc.systolic_bp']]",
     '<div style="width:33%;display:inline-block;vertical-align:top;">'
     '<b>BP:</b> <span t-field="doc.bp_summary"/></div>'),
    ('bp_patient_history', 'acs_hms.acs_report_patient_history_template',
     "//td[span[@t-field='line.systolic_bp']]",
     '<td><span t-field="line.bp_summary"/></td>'),
    ('rbs_patient_history', 'acs_hms.acs_report_patient_history_template',
     "//td[span[@t-field='line.rbs']]",
     '<td><span t-field="line.rbs_reading"/><span t-field="line.acs_rbs_name"/></td>'),
    ('bp_appointment_evaluation', f'{APP}.report_appointment_evaluation_document',
     "//td[span[@t-field='evaluation.systolic_bp']]",
     '<td style="padding:0 1px;border:1px solid #d9d9d9;width:15%;line-height:1;">'
     '<span t-field="evaluation.bp_summary"/></td>'),
    ('rbs_appointment_evaluation', f'{APP}.report_appointment_evaluation_document',
     "//td[span[@t-field='evaluation.rbs']]",
     f'<td style="{TD_CELL}"><span t-field="evaluation.rbs_reading"/> <span t-field="evaluation.acs_rbs_name"/></td>'),
    ('bp_evaluation_chart', f'{APP}.report_evaluation_chart_document',
     "//td[span[@t-field='evaluation.systolic_bp']]",
     f'<td style="{TD_PAD}"><span t-field="evaluation.bp_summary"/> mmHg</td>'),
    ('rbs_evaluation_chart', f'{APP}.report_evaluation_chart_document',
     "//td[span[@t-field='evaluation.rbs']]",
     f'<td style="{TD_PAD}"><span t-field="evaluation.rbs_reading"/> <span t-field="evaluation.acs_rbs_name"/></td>'),
    ('bp_documents_evaluation', f'{DOCS}.report_acs_evaluation_document_mediearth',
     "//td[span[@t-field='evaluation.systolic_bp']]",
     f'<td style="{TD_CELL}"><span t-field="evaluation.bp_summary"/> mmHg</td>'),
    ('bp_outpatient_evaluation', 'mp_outpatient_evaluation.report_outpatient_evaluation_document',
     "//td[span[@t-esc=\"doc.systolic_bp or ''\"]]",
     '<td><span t-esc="doc.bp_summary or \'\'"/></td>'),
    # the evaluation page printed when mp_hms_patient_evaluation_enhancements is installed
    ('bp_evaluation_details', f'{EVAL}.report_acs_evaluation_document_mediearth_details',
     "//td[span[@t-field='evaluation.systolic_bp']]",
     f'<td style="padding: 1px 2px;"><span t-field="evaluation.bp_summary"/> mmHg</td>'),
    ('rbs_evaluation_details', f'{EVAL}.report_acs_evaluation_document_mediearth_details',
     "//td[span[@t-field='evaluation.rbs']]",
     '<td style="padding: 1px 2px;"><span t-field="evaluation.rbs_reading"/> <span t-field="evaluation.acs_rbs_name"/></td>'),
]


def _arch(expr, replacement):
    return '<data><xpath expr=%s position="replace">%s</xpath></data>' % (quoteattr(expr), replacement)


def apply_report_patches(env, patches=None):
    """Create one extension view per patch; returns (applied keys, skipped {key: reason})."""
    View = env['ir.ui.view']
    applied, skipped = [], {}
    for key, parent_xmlid, expr, replacement in (patches if patches is not None else REPORT_PATCHES):
        if env.ref(f'{MODULE}.{key}', raise_if_not_found=False):
            applied.append(key)
            continue
        parent = env.ref(parent_xmlid, raise_if_not_found=False)
        if not parent:
            skipped[key] = 'parent template %s not installed' % parent_xmlid
            continue
        try:
            with env.cr.savepoint():
                view = View.create({
                    'name': f'{MODULE}.{key}',
                    'key': f'{MODULE}.{key}',
                    'type': 'qweb',
                    'inherit_id': parent.id,
                    'mode': 'extension',
                    'arch_db': _arch(expr, replacement),
                })
                env['ir.model.data'].create({
                    'module': MODULE, 'name': key, 'model': 'ir.ui.view',
                    # noupdate: Odoo deletes module records it did not load from XML at the end of
                    # every upgrade; without it a plain -u would silently remove these patches.
                    'res_id': view.id, 'noupdate': True,
                })
        except Exception as error:  # noqa: BLE001 - one report must never stop the install
            skipped[key] = 'target not found in %s (%s)' % (parent_xmlid, str(error).splitlines()[0][:90])
            continue
        applied.append(key)
    for key, reason in skipped.items():
        _logger.warning("%s: report patch %s skipped: %s", MODULE, key, reason)
    return applied, skipped
