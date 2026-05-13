from odoo import models, fields, api, _
from odoo.exceptions import UserError
from datetime import date, timedelta
import logging

_logger = logging.getLogger(__name__)

class EncaissementAutomation(models.Model):
    _inherit = 'encaissement.payment'
    _description = 'Encaissement Automation'

    is_overdue = fields.Boolean(compute="_compute_overdue", string="En Retard")
    overdue_days = fields.Integer(compute="_compute_overdue_days", string="Jours de Retard")

    @api.depends('date', 'state')
    def _compute_overdue(self):
        for rec in self:
            rec.is_overdue = rec.state != 'paid' and rec.date and rec.date < date.today()
    
    @api.depends('date', 'state')
    def _compute_overdue_days(self):
        for rec in self:
            if rec.state != 'paid' and rec.date and rec.date < date.today():
                rec.overdue_days = (date.today() - rec.date).days
            else:
                rec.overdue_days = 0


class OverdueChecker(models.Model):
    _name = 'overdue.checker'
    _description = 'Vérificateur automatique des retards'

    @api.model
    def check_overdue_invoices(self):
        """Vérifie les factures en retard et crée des alertes"""
        _logger.info("Vérification des factures en retard...")
        
        overdue_invoices = self.env['account.move'].search([
            ('move_type', '=', 'out_invoice'),
            ('payment_state', 'in', ['not_paid', 'partial']),
            ('invoice_date_due', '<', fields.Date.today())
        ])
        
        alerts_created = 0
        for invoice in overdue_invoices:
            existing_alert = self.env['payment.alert'].search([
                ('invoice_id', '=', invoice.id),
                ('alert_type', '=', 'overdue'),
                ('state', 'in', ['new', 'read'])
            ], limit=1)
            
            if not existing_alert:
                self.env['payment.alert'].create({
                    'title': f'Facture en retard - {invoice.name}',
                    'description': f'La facture {invoice.name} du client {invoice.partner_id.name} est en retard de paiement. Montant dû : {invoice.amount_residual}',
                    'invoice_id': invoice.id,
                    'partner_id': invoice.partner_id.id,
                    'amount_due': invoice.amount_residual,
                    'alert_type': 'overdue',
                })
                alerts_created += 1
        
        _logger.info(f"Création de {alerts_created} alertes pour factures en retard")
        return alerts_created
    
    @api.model
    def send_reminders(self):
        """Envoie des rappels automatiques"""
        _logger.info("Envoi des rappels de paiement...")
        
        soon_due_invoices = self.env['account.move'].search([
            ('move_type', '=', 'out_invoice'),
            ('payment_state', 'in', ['not_paid', 'partial']),
            ('invoice_date_due', '=', fields.Date.today() + timedelta(days=7))
        ])
        
        reminders_sent = 0
        for invoice in soon_due_invoices:
            self.env['payment.alert'].create({
                'title': f'Rappel - Échéance proche - {invoice.name}',
                'description': f'La facture {invoice.name} arrive à échéance le {invoice.invoice_date_due}. Montant restant : {invoice.amount_residual}',
                'invoice_id': invoice.id,
                'partner_id': invoice.partner_id.id,
                'amount_due': invoice.amount_residual,
                'alert_type': 'reminder',
            })
            reminders_sent += 1
        
        return reminders_sent