from odoo.addons.mp_patient_bp_arms.hooks import post_init_hook
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestBpArms(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.patient = cls.env['hms.patient'].create({'name': 'BP Arms Patient'})

    def _evaluation(self, **vals):
        return self.env['acs.patient.evaluation'].create(dict(patient_id=self.patient.id, **vals))

    def test_field_labels(self):
        fields = self.env['acs.patient.evaluation']._fields
        self.assertEqual(fields['systolic_bp'].string, 'Systolic BP (Left Arm)')
        self.assertEqual(fields['diastolic_bp'].string, 'Diastolic BP (Left Arm)')
        self.assertEqual(fields['systolic_bp_right'].string, 'Systolic BP (Right Arm)')
        self.assertEqual(fields['diastolic_bp_right'].string, 'Diastolic BP (Right Arm)')

    def test_right_arm_is_stored_and_independent(self):
        ev = self._evaluation(systolic_bp=120, diastolic_bp=80, systolic_bp_right=135, diastolic_bp_right=88)
        self.assertEqual((ev.systolic_bp, ev.diastolic_bp), (120, 80))
        self.assertEqual((ev.systolic_bp_right, ev.diastolic_bp_right), (135, 88))

    def test_summary_both_arms(self):
        ev = self._evaluation(systolic_bp=120, diastolic_bp=80, systolic_bp_right=135, diastolic_bp_right=88)
        self.assertEqual(ev.bp_summary, '120/80 (Left Arm), 135/88 (Right Arm)')

    def test_summary_left_arm_only(self):
        ev = self._evaluation(systolic_bp=120, diastolic_bp=80)
        self.assertEqual(ev.bp_summary, '120/80 (Left Arm)')

    def test_summary_right_arm_only(self):
        ev = self._evaluation(systolic_bp_right=135, diastolic_bp_right=88)
        self.assertEqual(ev.bp_summary, '135/88 (Right Arm)')

    def test_summary_nothing_recorded(self):
        self.assertEqual(self._evaluation().bp_summary, '')

    def test_summary_partial_reading(self):
        ev = self._evaluation(systolic_bp_right=135)
        self.assertEqual(ev.bp_summary, '135/- (Right Arm)')

    def test_summary_updates_on_write(self):
        ev = self._evaluation(systolic_bp=120, diastolic_bp=80)
        ev.write({'systolic_bp_right': 130, 'diastolic_bp_right': 85})
        self.assertEqual(ev.bp_summary, '120/80 (Left Arm), 130/85 (Right Arm)')

    def test_timeline_snippet_shows_only_recorded_arms(self):
        both = self._evaluation(systolic_bp=120, diastolic_bp=80, systolic_bp_right=135, diastolic_bp_right=88)
        right = self._evaluation(systolic_bp_right=135, diastolic_bp_right=88)
        none = self._evaluation()

        def bp(ev):
            return [text for icon, text in ev.get_timeline_snippets() if icon == 'fa-tint']
        self.assertEqual(bp(both), ['120/80 (Left Arm), 135/88 (Right Arm) mmHg'])
        self.assertEqual(bp(right), ['135/88 (Right Arm) mmHg'])
        self.assertEqual(bp(none), [])

    def test_patient_shows_last_evaluation_arms(self):
        self._evaluation(systolic_bp_right=135, diastolic_bp_right=88, state='done')
        patient = self.patient
        patient.invalidate_recordset()
        self.assertEqual(patient.systolic_bp_right, 135)
        self.assertEqual(patient.bp_summary, '135/88 (Right Arm)')

    def test_appointment_shows_evaluation_arms(self):
        ev = self._evaluation(systolic_bp=120, diastolic_bp=80, systolic_bp_right=135, diastolic_bp_right=88)
        appointment = self.env['hms.appointment'].new({'patient_id': self.patient.id})
        appointment.evaluation_id = ev
        self.assertEqual(appointment.systolic_bp_right, 135)
        self.assertEqual(appointment.bp_summary, '120/80 (Left Arm), 135/88 (Right Arm)')

    def test_forms_show_both_arms(self):
        for model, ref in (
            ('acs.patient.evaluation', 'acs_hms.view_acs_patient_evaluation_form'),
            ('hms.appointment', 'acs_hms.view_hms_appointment_form'),
            ('hms.patient', 'acs_hms.view_patient_form'),
        ):
            arch = self.env[model].get_view(self.env.ref(ref).id)['arch']
            self.assertIn('systolic_bp_right', arch, model)
            self.assertIn('diastolic_bp_right', arch, model)
            self.assertIn('(Left Arm)', arch, model)
            self.assertIn('(Right Arm)', arch, model)

    def test_evaluation_form_keeps_both_arms_editable(self):
        arch = self.env['acs.patient.evaluation'].get_view(
            self.env.ref('acs_hms.view_acs_patient_evaluation_form').id)['arch']
        # an empty arm is only hidden once the record is read-only (done/cancelled)
        self.assertIn("state in ['cancel','done'] and not systolic_bp_right", arch)

    def _combined(self, xmlid):
        view = self.env.ref(xmlid)
        return view.get_combined_arch() if hasattr(view, 'get_combined_arch') else view._get_combined_arch()

    def test_every_report_patch_is_applied_or_its_target_is_gone(self):
        from lxml import etree
        from odoo.addons.mp_patient_bp_arms.report_patches import MODULE, REPORT_PATCHES
        applied = 0
        for key, parent_xmlid, expr, _replacement in REPORT_PATCHES:
            parent = self.env.ref(parent_xmlid, raise_if_not_found=False)
            if not parent:
                continue    # that module is not installed here
            ours = self.env.ref('%s.%s' % (MODULE, key), raise_if_not_found=False)
            if ours:
                applied += 1
                self.assertTrue(ours.active, key)
                continue
            # not applied: only acceptable when the line it replaces is no longer in the template
            tree = etree.fromstring(self._combined(parent_xmlid).encode())
            self.assertFalse(tree.xpath(expr), "%s was not applied but its target is still there" % key)
        self.assertTrue(applied, 'no report patch was applied at all')

    def test_applied_reports_use_the_summary_and_rbs_reading(self):
        from odoo.addons.mp_patient_bp_arms.report_patches import MODULE, REPORT_PATCHES
        for key, parent_xmlid, _expr, _replacement in REPORT_PATCHES:
            if not self.env.ref('%s.%s' % (MODULE, key), raise_if_not_found=False):
                continue
            arch = self._combined(parent_xmlid)
            self.assertIn('bp_summary' if key.startswith('bp_') else 'rbs_reading', arch, key)

    def test_a_missing_template_or_target_is_skipped_not_fatal(self):
        from odoo.addons.mp_patient_bp_arms.report_patches import apply_report_patches
        parent = self.env['ir.ui.view'].create({
            'name': 'bp test parent', 'key': 'mp_patient_bp_arms.test_parent', 'type': 'qweb',
            'arch_db': '<t t-name="mp_patient_bp_arms.test_parent"><div><b>nothing to patch</b></div></t>'})
        self.env['ir.model.data'].create({
            'module': 'mp_patient_bp_arms', 'name': 'test_parent', 'model': 'ir.ui.view', 'res_id': parent.id})
        patches = [
            ('t_missing_parent', 'mp_patient_bp_arms.does_not_exist', "//li", '<li/>'),
            ('t_missing_target', 'mp_patient_bp_arms.test_parent', "//li[span[@t-field='doc.systolic_bp']]", '<li/>'),
            ('t_good', 'mp_patient_bp_arms.test_parent', "//b", '<b>patched</b>'),
        ]
        applied, skipped = apply_report_patches(self.env, patches)
        self.assertEqual(applied, ['t_good'])
        self.assertEqual(set(skipped), {'t_missing_parent', 't_missing_target'})
        self.assertIn('patched', self._combined('mp_patient_bp_arms.test_parent'))
        # running it again changes nothing
        applied2, skipped2 = apply_report_patches(self.env, patches)
        self.assertEqual((applied2, set(skipped2)), (['t_good'], {'t_missing_parent', 't_missing_target'}))

    def test_report_patches_survive_a_module_upgrade(self):
        from odoo.addons.mp_patient_bp_arms.report_patches import MODULE, REPORT_PATCHES
        before = {k for k, *_rest in REPORT_PATCHES if self.env.ref('%s.%s' % (MODULE, k), raise_if_not_found=False)}
        self.assertTrue(before)
        self.env['ir.model.data']._process_end([MODULE])    # what Odoo runs at the end of -u
        after = {k for k in before if self.env.ref('%s.%s' % (MODULE, k), raise_if_not_found=False)}
        self.assertEqual(before, after)

    def test_a_skipped_patch_leaves_the_transaction_usable(self):
        from odoo.addons.mp_patient_bp_arms.report_patches import apply_report_patches
        apply_report_patches(self.env, [('t_bad', 'acs_hms.report_acs_evaluation_document', "//nope", '<x/>')])
        self.assertTrue(self.env['hms.patient'].search_count([]) >= 0)

    # ---- RBS unit -------------------------------------------------------

    def _set_rbs_unit(self, value):
        self.env['ir.config_parameter'].sudo().set_param('acs_hms.acs_patient_rbs_uom', value or '')

    def _rbs_unit(self):
        return self.env['ir.config_parameter'].sudo().get_param('acs_hms.acs_patient_rbs_uom')

    def test_rbs_unit_defaults_to_mmol_when_nothing_is_configured(self):
        self.env['ir.config_parameter'].sudo().search([('key', '=', 'acs_hms.acs_patient_rbs_uom')]).unlink()
        self.assertEqual(self.env['acs.patient.evaluation'].acs_get_uom_defaults()['acs_rbs_name'], 'mmol/L')
        self.assertEqual(self._evaluation().acs_rbs_name, 'mmol/L')

    def test_installed_unit_is_mmol(self):
        post_init_hook(self.env)
        self.assertEqual(self._evaluation().acs_rbs_name, 'mmol/L')

    def test_hook_converts_the_old_default(self):
        for old in ('mg/dl', 'mg/dL', ' MG/DL ', ''):
            self._set_rbs_unit(old)
            post_init_hook(self.env)
            self.assertEqual(self._rbs_unit(), 'mmol/L', old)

    def test_hook_keeps_a_custom_unit(self):
        for custom in ('g/L', 'mmol/l', 'mg/100ml'):
            self._set_rbs_unit(custom)
            post_init_hook(self.env)
            self.assertEqual(self._rbs_unit(), custom)

    def test_configured_unit_still_wins_over_default(self):
        self._set_rbs_unit('g/L')
        self.assertEqual(self._evaluation().acs_rbs_name, 'g/L')

    def test_rbs_keeps_decimals(self):
        ev = self._evaluation(rbs_reading=5.6)
        ev.invalidate_recordset()
        self.assertEqual(ev.rbs_reading, 5.6)
        self.assertEqual(self.env['acs.patient.evaluation']._fields['rbs_reading'].type, 'float')

    def test_base_rbs_field_is_left_untouched(self):
        # changing its type would be rounded back on every acs_hms upgrade
        self.assertEqual(self.env['acs.patient.evaluation']._fields['rbs'].type, 'integer')

    def test_rbs_decimals_reach_patient_and_appointment(self):
        ev = self._evaluation(rbs_reading=7.8, state='done')
        self.patient.invalidate_recordset()
        self.assertEqual(self.patient.rbs_reading, 7.8)
        appointment = self.env['hms.appointment'].new({'patient_id': self.patient.id})
        appointment.evaluation_id = ev
        self.assertEqual(appointment.rbs_reading, 7.8)
        self.assertEqual(appointment.acs_rbs_name, ev.acs_rbs_name)

    def test_rbs_shows_in_timeline(self):
        with_vitals = self._evaluation(rbs_reading=6.1, hr=80)
        only_rbs = self._evaluation(rbs_reading=6.1)
        heartbeat = [text for icon, text in with_vitals.get_timeline_snippets() if icon == 'fa-heartbeat']
        self.assertEqual(len(heartbeat), 1)
        self.assertIn('HR 80', heartbeat[0])
        self.assertIn('RBS 6.1', heartbeat[0])
        self.assertEqual(
            [text for icon, text in only_rbs.get_timeline_snippets() if icon == 'fa-heartbeat'], ['RBS 6.1'])

    def test_forms_use_the_decimal_rbs_field(self):
        for model, ref in (
            ('acs.patient.evaluation', 'acs_hms.view_acs_patient_evaluation_form'),
            ('hms.appointment', 'acs_hms.view_hms_appointment_form'),
            ('hms.patient', 'acs_hms.view_patient_form'),
        ):
            arch = self.env[model].get_view(self.env.ref(ref).id)['arch']
            self.assertIn('name="rbs_reading"', arch, model)
            self.assertNotIn('name="rbs"', arch, model)
