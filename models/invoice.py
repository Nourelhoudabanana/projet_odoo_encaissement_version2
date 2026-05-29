from odoo import models, fields, api, _
from datetime import date, timedelta

class AccountMove(models.Model):
    _inherit = 'account.move'

    paid_amount = fields.Float(
        string="Montant Payé",
        default=0.0,
        tracking=True,
        compute="_compute_paid_amount",
        store=True
    )
    
    remaining_amount = fields.Float(
        string="Reste à payer",
        compute="_compute_remaining_amount",
        store=True
    )
    
    due_date = fields.Date(
        string="Date d'Échéance",
        tracking=True
    )
    
    is_late = fields.Boolean(
        string="En Retard",
        compute="_compute_is_late",
        store=True
    )
    
    late_days = fields.Integer(
        string="Jours de Retard",
        compute="_compute_late_days",
        store=True
    )
    
    payment_percentage = fields.Float(
        string="Pourcentage payé",
        compute="_compute_remaining_amount",
        store=True
    )
    
    payment_state_display = fields.Selection([
        ('not_paid', 'Impayée'),
        ('partial', 'Partiellement payée'),
        ('paid', 'Payée'),
    ], string="État Paiement", compute="_compute_remaining_amount", store=True)
    
    payment_ids = fields.Many2many('encaissement.payment', string='Paiements liés')
    
    @api.depends('amount_total', 'payment_ids.amount', 'payment_ids.state')
    def _compute_paid_amount(self):
        for rec in self:
            total_paid = sum(rec.payment_ids.filtered(lambda p: p.state == 'paid').mapped('amount'))
            rec.paid_amount = min(total_paid, rec.amount_total)
    
    @api.depends('amount_total', 'paid_amount')
    def _compute_remaining_amount(self):
        for rec in self:
            rec.remaining_amount = rec.amount_total - rec.paid_amount
            
            if rec.remaining_amount <= 0:
                rec.payment_state_display = 'paid'
                rec.payment_percentage = 100
            elif rec.paid_amount > 0 and rec.remaining_amount > 0:
                rec.payment_state_display = 'partial'
                rec.payment_percentage = (rec.paid_amount / rec.amount_total) * 100 if rec.amount_total > 0 else 0
            else:
                rec.payment_state_display = 'not_paid'
                rec.payment_percentage = 0
    
    @api.depends('invoice_date_due', 'remaining_amount')
    def _compute_is_late(self):
        today = fields.Date.today()
        for rec in self:
            rec.is_late = rec.invoice_date_due and rec.invoice_date_due < today and rec.remaining_amount > 0
    
    @api.depends('invoice_date_due', 'remaining_amount')
    def _compute_late_days(self):
        today = fields.Date.today()
        for rec in self:
            if rec.invoice_date_due and rec.invoice_date_due < today and rec.remaining_amount > 0:
                rec.late_days = (today - rec.invoice_date_due).days
            else:
                rec.late_days = 0
    
    def action_update_payment_state(self):
        for rec in self:
            rec._compute_paid_amount()
            rec._compute_remaining_amount()
            rec._compute_is_late()
            rec._compute_late_days()
        return True
    
    def action_view_payments(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Paiements liés',
            'res_model': 'encaissement.payment',
            'view_mode': 'list,form',
            'domain': [('invoice_ids', 'in', self.id)],
            'target': 'current',
        }
    
    def action_register_payment_wizard(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Enregistrer un paiement',
            'res_model': 'payment.register.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_invoice_ids': [(6, 0, self.ids)],
                'default_amount': self.remaining_amount,
            }
        }
    
    def action_send_reminder_email(self):
        """Envoyer un rappel de paiement par email"""
        template = self.env.ref('projet_fin_etude.email_reminder_template', False)
        if template:
            template.send_mail(self.id, force_send=True)
        return True