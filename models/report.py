from odoo import models, fields, api, _
import base64
import io
from datetime import date, datetime

class PaymentReportWizard(models.TransientModel):
    _name = 'payment.report.wizard'
    _description = 'Wizard de génération de rapports'

    date_from = fields.Date(string='Date début', required=True, default=lambda self: date.today().replace(day=1))
    date_to = fields.Date(string='Date fin', required=True, default=fields.Date.today)
    report_type = fields.Selection([
        ('encaissement', 'Rapport Encaissements'),
        ('decaissement', 'Rapport Décaissements'),
        ('clients', 'Rapport Soldes Clients'),
        ('retards', 'Rapport Retards'),
    ], string='Type de rapport', required=True, default='encaissement')
    
    def action_generate_report(self):
        data = {
            'date_from': self.date_from,
            'date_to': self.date_to,
            'report_type': self.report_type,
        }
        return self.env.ref('projet_fin_etude.report_payment_pdf').report_action(self, data=data)

class PaymentReportAbstract(models.AbstractModel):
    _name = 'report.projet_fin_etude.payment_report_template'
    _description = 'Template rapport paiements'

    @api.model
    def _get_report_values(self, docids, data=None):
        date_from = data.get('date_from') if data else None
        date_to = data.get('date_to') if data else None
        report_type = data.get('report_type') if data else 'encaissement'
        
        if report_type == 'encaissement':
            docs = self.env['encaissement.payment'].search([
                ('date', '>=', date_from),
                ('date', '<=', date_to),
                ('state', '=', 'paid')
            ])
            total = sum(docs.mapped('amount'))
            title = f"Rapport des Encaissements du {date_from} au {date_to}"
            
        elif report_type == 'decaissement':
            docs = self.env['supplier.payment'].search([
                ('date', '>=', date_from),
                ('date', '<=', date_to),
                ('state', '=', 'paid')
            ])
            total = sum(docs.mapped('amount'))
            title = f"Rapport des Décaissements du {date_from} au {date_to}"
            
        elif report_type == 'clients':
            docs = self.env['client.balance'].search([])
            total = sum(docs.mapped('balance'))
            title = "Rapport des Soldes Clients"
            
        else:  # retards
            docs = self.env['account.move'].search([
                ('move_type', '=', 'out_invoice'),
                ('is_late', '=', True),
                ('remaining_amount', '>', 0)
            ])
            total = sum(docs.mapped('remaining_amount'))
            title = f"Rapport des Factures en Retard au {fields.Date.today()}"
        
        return {
            'doc_ids': docs.ids,
            'doc_model': docs,
            'data': data,
            'docs': docs,
            'total': total,
            'title': title,
            'date_from': date_from,
            'date_to': date_to,
            'report_type': report_type,
        }