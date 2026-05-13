from odoo import models, fields, api, _
from datetime import date, datetime, timedelta
from collections import defaultdict

class FinanceDashboard(models.Model):
    _name = 'finance.dashboard'
    _description = 'Finance Dashboard'
    _rec_name = 'name'

    name = fields.Char(default="Tableau de Bord Financier", readonly=True)
    
    # Champs pour les graphiques (Many2many)
    monthly_income_ids = fields.Many2many('dashboard.monthly.data', compute='_compute_graph_data', string="Encaissements mensuels")
    payment_method_ids = fields.Many2many('dashboard.payment.method', compute='_compute_graph_data', string="Mode de paiement")
    balance_history_ids = fields.Many2many('dashboard.balance.history', compute='_compute_graph_data', string="Historique solde")
    
    # Indicateurs principaux
    total_encaissement = fields.Float(compute='_compute_kpis', string="Total Encaissements")
    total_decaissement = fields.Float(compute='_compute_kpis', string="Total Décaissements")
    balance = fields.Float(compute='_compute_kpis', string="Trésorerie Nette")
    overdue_count = fields.Integer(compute='_compute_kpis', string="Factures en Retard")
    overdue_amount = fields.Float(compute='_compute_kpis', string="Montant en Retard")
    encaissement_ratio = fields.Float(compute='_compute_kpis', string="Taux de Recouvrement")
    
    payment_health = fields.Selection([
        ('good', 'Bon'),
        ('warning', 'Attention'),
        ('danger', 'Critique'),
    ], compute='_compute_kpis', string="Santé Financière")
    
    # Statistiques factures
    total_invoices = fields.Integer(compute='_compute_kpis', string="Total Factures")
    paid_invoices = fields.Integer(compute='_compute_kpis', string="Factures Payées")
    partial_invoices = fields.Integer(compute='_compute_kpis', string="Factures Partielles")
    unpaid_invoices = fields.Integer(compute='_compute_kpis', string="Factures Impayées")
    
    # Statistiques paiements
    total_payments = fields.Integer(compute='_compute_kpis', string="Total Paiements")
    cash_payments = fields.Float(compute='_compute_kpis', string="Paiements Espèces")
    check_payments = fields.Float(compute='_compute_kpis', string="Paiements Chèque")
    bank_payments = fields.Float(compute='_compute_kpis', string="Paiements Virement")

    @api.depends()
    def _compute_kpis(self):
        for rec in self:
            # Paiements de l'année en cours
            current_year = date.today().year
            enc_payments = self.env['encaissement.payment'].search([
                ('state', 'in', ['confirmed', 'paid']),
                ('date', '>=', f'{current_year}-01-01')
            ])
            dec_payments = self.env['supplier.payment'].search([
                ('state', 'in', ['confirmed', 'paid']),
                ('date', '>=', f'{current_year}-01-01')
            ])
            
            enc_total = sum(enc_payments.mapped('amount'))
            dec_total = sum(dec_payments.mapped('amount'))
            
            # Factures de l'année en cours
            invoices = self.env['account.move'].search([
                ('move_type', '=', 'out_invoice'),
                ('invoice_date', '>=', f'{current_year}-01-01')
            ])
            
            today = fields.Date.today()
            overdue = invoices.filtered(lambda i: i.invoice_date_due and i.invoice_date_due < today and i.payment_state in ['not_paid', 'partial'])
            
            ratio = (enc_total / (dec_total + 1)) * 100
            
            rec.total_encaissement = enc_total
            rec.total_decaissement = dec_total
            rec.balance = enc_total - dec_total
            rec.overdue_count = len(overdue)
            rec.overdue_amount = sum(overdue.mapped('amount_residual'))
            rec.encaissement_ratio = round(ratio, 1)
            
            if ratio >= 100:
                rec.payment_health = 'good'
            elif ratio >= 80:
                rec.payment_health = 'warning'
            else:
                rec.payment_health = 'danger'
            
            rec.total_invoices = len(invoices)
            rec.paid_invoices = len(invoices.filtered(lambda i: i.payment_state == 'paid'))
            rec.partial_invoices = len(invoices.filtered(lambda i: i.payment_state == 'partial'))
            rec.unpaid_invoices = len(invoices.filtered(lambda i: i.payment_state == 'not_paid'))
            
            rec.total_payments = len(enc_payments)
            rec.cash_payments = sum(enc_payments.filtered(lambda p: p.payment_method == 'cash').mapped('amount'))
            rec.check_payments = sum(enc_payments.filtered(lambda p: p.payment_method == 'check').mapped('amount'))
            rec.bank_payments = sum(enc_payments.filtered(lambda p: p.payment_method == 'bank').mapped('amount'))

    @api.depends()
    def _compute_graph_data(self):
        # Nettoyer les anciennes données
        self.env['dashboard.monthly.data'].search([]).unlink()
        self.env['dashboard.payment.method'].search([]).unlink()
        self.env['dashboard.balance.history'].search([]).unlink()
        
        for rec in self:
            # Graphique 1: Données mensuelles
            monthly_data = defaultdict(float)
            payments = self.env['encaissement.payment'].search([('state', 'in', ['confirmed', 'paid'])])
            
            for p in payments:
                month_key = p.date.strftime('%b %Y')
                monthly_data[month_key] += p.amount
            
            months = sorted(monthly_data.keys())[-12:]
            monthly_records = []
            for month in months:
                monthly_records.append(self.env['dashboard.monthly.data'].create({
                    'name': month,
                    'amount': monthly_data[month],
                }).id)
            rec.monthly_income_ids = [(6, 0, monthly_records)]
            
            # Graphique 2: Données par mode de paiement
            method_data = {'cash': 'Espèces', 'check': 'Chèque', 'bank': 'Virement'}
            method_records = []
            for method, label in method_data.items():
                total = sum(payments.filtered(lambda p: p.payment_method == method).mapped('amount'))
                if total > 0:
                    method_records.append(self.env['dashboard.payment.method'].create({
                        'name': label,
                        'amount': total,
                    }).id)
            rec.payment_method_ids = [(6, 0, method_records)]
            
            # Graphique 3: Historique du solde
            running = 0
            transactions = []
            for enc in payments:
                transactions.append(('income', enc.date, enc.amount))
            for dec in self.env['supplier.payment'].search([('state', 'in', ['confirmed', 'paid'])]):
                transactions.append(('expense', dec.date, dec.amount))
            
            transactions.sort(key=lambda x: x[1])
            balance_records = []
            for trans in transactions[-30:]:
                if trans[0] == 'income':
                    running += trans[2]
                else:
                    running -= trans[2]
                balance_records.append(self.env['dashboard.balance.history'].create({
                    'name': trans[1].strftime('%d/%m'),
                    'balance': running,
                }).id)
            rec.balance_history_ids = [(6, 0, balance_records)]
    
    def action_refresh(self):
        self._compute_kpis()
        self._compute_graph_data()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }


class DashboardMonthlyData(models.Model):
    _name = 'dashboard.monthly.data'
    _description = 'Données mensuelles pour graphique'
    _rec_name = 'name'
    
    name = fields.Char(string='Mois')
    amount = fields.Float(string='Montant')


class DashboardPaymentMethod(models.Model):
    _name = 'dashboard.payment.method'
    _description = 'Données par mode de paiement'
    _rec_name = 'name'
    
    name = fields.Char(string='Mode')
    amount = fields.Float(string='Montant')


class DashboardBalanceHistory(models.Model):
    _name = 'dashboard.balance.history'
    _description = 'Historique du solde'
    _rec_name = 'name'
    
    name = fields.Char(string='Date')
    balance = fields.Float(string='Solde')