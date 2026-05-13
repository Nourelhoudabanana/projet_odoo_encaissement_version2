{
    'name': 'Projet Fin Etude - Encaissement',
    'version': '1.0',

    'depends': [
        'base',
        'mail',
        'account',
        'base_setup',
    ],
 


  'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        
        'data/sequence_data.xml',
        
        'views/dashboard_views.xml',
        'views/encaissement_views.xml',
        'views/supplier_payment_views.xml',
        'views/cash_flow_views.xml',
        'views/reconciliation_views.xml',
        'views/payment_alert_views.xml',
        'views/wizard_views.xml',
        'views/transaction_history_views.xml',
        'views/client_balance_views.xml',
        'views/invoice_views.xml',
        'views/menu.xml',
    ],
    'installable': True,
    'application': True,
}