{
    'name': 'MP Patient BP Arms & RBS Unit',
    'version': '19.0.1.1.0',
    'category': 'Medical',
    'summary': 'Left/right arm blood pressure and mmol/L random blood sugar on patient evaluations',
    'description': """
Patient BP Arms
===============
Blood pressure on a patient evaluation can be taken from either arm. This
module relabels the existing Systolic/Diastolic BP as "(Left Arm)" and adds a
second pair, "(Right Arm)", with the same behaviour.

The right arm appears everywhere the left one did: the evaluation form, the
appointment and patient forms, the timeline summary, the evolution charts and
the PDF reports. Wherever a value is only displayed, an arm that was not
recorded is left out, so a reading taken on one arm only shows that arm.

Random Blood Sugar (RBS)
------------------------
The default RBS unit changes from mg/dl to mmol/L. RBS becomes a one-decimal
number so readings such as 5.6 are kept. On install the stored unit is switched
to mmol/L only if it is still the old default; a unit chosen in Settings is
left alone. Existing readings are not converted.
""",
    'author': 'MobiPine Limited',
    'website': 'https://mobipine.com',
    'depends': [
        'acs_hms',
        'mp_outpatient_evaluation',
        'mp_hms_appointment_enhancements',
        'mp_hms_documents_enhancements',
    ],
    'data': [
        'views/evaluation_views.xml',
        'views/appointment_views.xml',
        'views/patient_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'mp_patient_bp_arms/static/src/js/*.js',
            'mp_patient_bp_arms/static/src/xml/*.xml',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
