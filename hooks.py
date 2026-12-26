from .models.evaluation import RBS_DEFAULT_UNIT
from .report_patches import apply_report_patches

OLD_DEFAULT_UNITS = ('', 'mg/dl')


def post_init_hook(env):
    """Patch the reports, and switch the RBS unit to mmol/L unless a custom unit was chosen."""
    apply_report_patches(env)
    param = env['ir.config_parameter'].sudo()
    current = (param.get_param('acs_hms.acs_patient_rbs_uom') or '').strip().lower()
    if current in OLD_DEFAULT_UNITS:
        param.set_param('acs_hms.acs_patient_rbs_uom', RBS_DEFAULT_UNIT)
